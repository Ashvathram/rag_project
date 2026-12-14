import httpx
import numpy as np

from .config import EMBED_MODEL, OLLAMA_URL

# nomic-embed-text is trained with task prefixes; using them measurably improves retrieval.
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "

_client = httpx.Client(base_url=OLLAMA_URL, timeout=120)


def _embed(texts: list[str]) -> list[np.ndarray]:
    out: list[np.ndarray] = []
    for i in range(0, len(texts), 32):
        r = _client.post("/api/embed", json={"model": EMBED_MODEL, "input": texts[i : i + 32]})
        r.raise_for_status()
        out.extend(np.asarray(v, dtype=np.float32) for v in r.json()["embeddings"])
    return out


def embed_documents(texts: list[str]) -> list[np.ndarray]:
    return _embed([DOC_PREFIX + t for t in texts])


def embed_query(text: str) -> np.ndarray:
    return _embed([QUERY_PREFIX + text])[0]
