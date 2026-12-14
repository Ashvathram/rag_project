"""Ingestion and retrieval: vector, keyword (Postgres full-text) and hybrid (reciprocal rank fusion)."""

from dataclasses import dataclass
from typing import Literal

from .chunking import chunk_text
from .config import CHUNK_OVERLAP, CHUNK_SIZE
from .db import conn
from .embeddings import embed_documents, embed_query

Mode = Literal["vector", "keyword", "hybrid"]
RRF_K = 60  # standard constant from Cormack et al. (2009)


@dataclass
class Hit:
    chunk_id: int
    document_id: int
    title: str
    chunk_index: int
    content: str
    score: float


def ingest(
    title: str,
    text: str,
    collection: str = "default",
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> dict:
    pieces = chunk_text(text, size, overlap)
    if not pieces:
        raise ValueError("document has no extractable text")
    vectors = embed_documents(pieces)
    with conn() as c, c.transaction():
        doc_id = c.execute(
            "INSERT INTO documents (collection, title, n_chunks) VALUES (%s, %s, %s) RETURNING id",
            (collection, title, len(pieces)),
        ).fetchone()["id"]
        with c.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (document_id, collection, chunk_index, content, embedding) "
                "VALUES (%s, %s, %s, %s, %s)",
                [(doc_id, collection, i, p, v) for i, (p, v) in enumerate(zip(pieces, vectors))],
            )
    return {"id": doc_id, "title": title, "n_chunks": len(pieces)}


_SELECT = """
    SELECT c.id AS chunk_id, c.document_id, d.title, c.chunk_index, c.content, {score} AS score
    FROM chunks c JOIN documents d ON d.id = c.document_id
"""


def vector_search(query: str, k: int, collection: str) -> list[Hit]:
    qv = embed_query(query)
    sql = (
        _SELECT.format(score="1 - (c.embedding <=> %(qv)s)")
        + " WHERE c.collection = %(col)s ORDER BY c.embedding <=> %(qv)s LIMIT %(k)s"
    )
    with conn() as c:
        rows = c.execute(sql, {"qv": qv, "col": collection, "k": k}).fetchall()
    return [Hit(**r) for r in rows]


def keyword_search(query: str, k: int, collection: str) -> list[Hit]:
    # plainto_tsquery ANDs every term, which almost never matches a natural-language question;
    # OR the stemmed terms instead and let ts_rank_cd reward chunks that match more of them.
    tsq = "replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery"
    sql = (
        _SELECT.format(score=f"ts_rank_cd(c.tsv, {tsq})")
        + f" WHERE c.collection = %(col)s AND c.tsv @@ {tsq} ORDER BY score DESC LIMIT %(k)s"
    )
    with conn() as c:
        if not c.execute("SELECT plainto_tsquery('english', %s)::text <> '' AS ok", (query,)).fetchone()["ok"]:
            return []  # query was all stop words
        rows = c.execute(sql, {"q": query, "col": collection, "k": k}).fetchall()
    return [Hit(**r) for r in rows]


def hybrid_search(query: str, k: int, collection: str) -> list[Hit]:
    pool = max(k * 4, 20)
    ranked_lists = [vector_search(query, pool, collection), keyword_search(query, pool, collection)]
    fused: dict[int, float] = {}
    hits: dict[int, Hit] = {}
    for ranked in ranked_lists:
        for rank, h in enumerate(ranked):
            fused[h.chunk_id] = fused.get(h.chunk_id, 0.0) + 1.0 / (RRF_K + rank + 1)
            hits.setdefault(h.chunk_id, h)
    top = sorted(fused, key=fused.get, reverse=True)[:k]
    return [Hit(**{**hits[i].__dict__, "score": fused[i]}) for i in top]


def search(query: str, k: int = 5, mode: Mode = "hybrid", collection: str = "default") -> list[Hit]:
    fn = {"vector": vector_search, "keyword": keyword_search, "hybrid": hybrid_search}[mode]
    return fn(query, k, collection)
