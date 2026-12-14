"""Retrieval eval: recall@k and MRR across chunk sizes and search modes.

    uv run python -m eval.eval_retrieval

A question counts as answered at rank r if the chunk at rank r comes from the expected
document AND contains the evidence string (so a chunk from the right file that misses
the fact does not count). Results are printed and written to eval/results.md.
"""

import json
import pathlib
import time

from app.db import conn
from app.retrieval import ingest, search

HERE = pathlib.Path(__file__).parent
CORPUS = HERE.parents[1] / "data" / "sample"
CHUNK_SIZES = [300, 800, 1500]
MODES = ["vector", "keyword", "hybrid"]
KS = [1, 3, 5]
MRR_DEPTH = 10


def load_questions():
    return [json.loads(line) for line in (HERE / "questions.jsonl").read_text().splitlines() if line.strip()]


def build_collection(size: int) -> str:
    name = f"eval_c{size}"
    with conn() as c:
        c.execute("DELETE FROM documents WHERE collection = %s", (name,))
    n_chunks = 0
    for path in sorted(CORPUS.glob("*.md")):
        n_chunks += ingest(path.name, path.read_text(encoding="utf-8"), name, size, min(150, size // 4))["n_chunks"]
    print(f"  {name}: {n_chunks} chunks")
    return name


def first_relevant_rank(hits, q) -> int | None:
    for rank, h in enumerate(hits, 1):
        if h.title == q["doc"] and q["evidence"].lower() in h.content.lower():
            return rank
    return None


def evaluate(collection: str, mode: str, questions) -> dict:
    ranks, misses = [], []
    t0 = time.perf_counter()
    for q in questions:
        r = first_relevant_rank(search(q["q"], MRR_DEPTH, mode, collection), q)
        ranks.append(r)
        if r is None or r > 5:
            misses.append(q["q"])
    ms = (time.perf_counter() - t0) * 1000 / len(questions)
    n = len(questions)
    row = {f"recall@{k}": sum(1 for r in ranks if r and r <= k) / n for k in KS}
    row["mrr@10"] = sum(1 / r for r in ranks if r) / n
    row["ms/query"] = ms
    row["misses"] = misses
    return row


def main():
    questions = load_questions()
    print(f"{len(questions)} questions, corpus: {CORPUS}")
    results = []
    for size in CHUNK_SIZES:
        col = build_collection(size)
        for mode in MODES:
            row = evaluate(col, mode, questions)
            results.append({"chunk_size": size, "mode": mode, **row})
            print(f"  size={size:<5} mode={mode:<8} " + "  ".join(f"{k}={row[k]:.3f}" for k in [*[f'recall@{k}' for k in KS], "mrr@10"]))

    header = "| chunk size | mode | recall@1 | recall@3 | recall@5 | MRR@10 | ms/query |\n|---|---|---|---|---|---|---|\n"
    best = max(results, key=lambda r: (r["recall@5"], r["mrr@10"]))
    lines = [
        f"| {r['chunk_size']} | {r['mode'] + (' (best)' if r is best else '')} | {r['recall@1']:.2f} | {r['recall@3']:.2f} | {r['recall@5']:.2f} | {r['mrr@10']:.3f} | {r['ms/query']:.0f} |"
        for r in results
    ]
    misses = "\n".join(f"- {q}" for q in best["misses"]) or "- none"
    md = (
        f"# Retrieval eval\n\n{len(questions)} questions over the sample corpus in `data/sample`. "
        "A hit needs the right document and the evidence text in the same chunk.\n\n"
        + header + "\n".join(lines)
        + f"\n\nQuestions the best configuration ({best['chunk_size']} chars, {best['mode']}) missed in the top 5:\n\n{misses}\n"
    )
    (HERE / "results.md").write_text(md, encoding="utf-8")
    print("\nwrote eval/results.md")


if __name__ == "__main__":
    main()
