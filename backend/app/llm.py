"""Grounded answer generation with numbered citations. Ollama by default, Claude optional."""

import re

import httpx

from .config import CLAUDE_MODEL, LLM_PROVIDER, OLLAMA_CHAT_MODEL, OLLAMA_URL
from .retrieval import Hit

SYSTEM_PROMPT = """You answer questions using only the numbered context passages you are given.

Cite every claim with the passage number in square brackets, like [2] or [1][3], placed right after the claim.
If the passages do not contain the answer, say "I couldn't find that in the documents." and nothing else.
Do not use outside knowledge. Keep answers short and direct."""


def build_prompt(question: str, hits: list[Hit]) -> str:
    blocks = [f"[{i}] (from \"{h.title}\")\n{h.content}" for i, h in enumerate(hits, 1)]
    return "Context passages:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}"


def _ollama(prompt: str) -> str:
    r = httpx.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": OLLAMA_CHAT_MODEL,
            "stream": False,
            "options": {"temperature": 0.1},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        },
        timeout=300,
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


def _claude(prompt: str) -> str:
    import anthropic

    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low"},  # short grounded Q&A doesn't need deep reasoning
        # If a safety classifier declines, the API retries on a fallback model in the same call.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason == "refusal":
        return "The model declined to answer this question."
    return "".join(b.text for b in response.content if b.type == "text")


_WORD = re.compile(r"[a-z0-9][a-z0-9\-,.]*[a-z0-9]|[a-z0-9]", re.I)
_STOP = set("the a an and or of to in on for is are was were be by it its this that with as at from what how when".split())


def _terms(s: str) -> set[str]:
    return {w.lower() for w in _WORD.findall(s)} - _STOP


def _infer_citations(text: str, hits: list[Hit]) -> str:
    """Small local models often ignore the citation format. Attach each sentence to the passage
    it overlaps most (if the overlap is meaningful), so answers stay traceable."""
    passages = [_terms(h.content) for h in hits]
    out = []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        words = _terms(sentence)
        scores = [len(words & p) / max(len(words), 1) for p in passages]
        best = max(range(len(hits)), key=scores.__getitem__)
        out.append(f"{sentence} [{best + 1}]" if words and scores[best] >= 0.5 else sentence)
    return " ".join(out)


NOT_FOUND = "couldn't find that in the documents"


def answer(question: str, hits: list[Hit]) -> dict:
    if not hits:
        return {"answer": "I couldn't find that in the documents.", "citations": [], "provider": LLM_PROVIDER}
    prompt = build_prompt(question, hits)
    text = _claude(prompt) if LLM_PROVIDER == "claude" else _ollama(prompt)
    text = text.replace("’", "'").strip()
    citation_method = "model"
    if not re.search(r"\[\d+\]", text) and NOT_FOUND not in text.lower():
        text = _infer_citations(text, hits)
        citation_method = "inferred"
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", text) if 1 <= int(n) <= len(hits)})
    return {
        "citation_method": citation_method,
        "answer": text.strip(),
        "citations": [
            {"n": n, "chunk_id": hits[n - 1].chunk_id, "title": hits[n - 1].title, "content": hits[n - 1].content}
            for n in cited
        ],
        "provider": LLM_PROVIDER,
    }
