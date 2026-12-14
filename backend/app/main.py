import io
import time

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pypdf import PdfReader

from . import llm
from .db import conn
from .retrieval import Mode, ingest, search

app = FastAPI(title="RAG API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_UPLOAD_BYTES = 20 * 1024 * 1024


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    k: int = Field(5, ge=1, le=20)
    mode: Mode = "hybrid"
    collection: str = "default"


def _hit_json(h):
    return {"chunk_id": h.chunk_id, "title": h.title, "chunk_index": h.chunk_index, "content": h.content, "score": h.score}


def _extract_text(name: str, data: bytes) -> str:
    if name.lower().endswith(".pdf"):
        return "\n\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    if name.lower().endswith((".txt", ".md", ".markdown")):
        return data.decode("utf-8", errors="replace")
    raise HTTPException(415, f"unsupported file type: {name} (use .pdf, .txt or .md)")


@app.get("/health")
def health():
    with conn() as c:
        c.execute("SELECT 1")
    return {"ok": True, "llm_provider": llm.LLM_PROVIDER}


@app.post("/documents")
async def upload(files: list[UploadFile], collection: str = "default"):
    results = []
    for f in files:
        data = await f.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"{f.filename} is larger than 20 MB")
        text = _extract_text(f.filename or "upload.txt", data)
        try:
            results.append(ingest(f.filename or "untitled", text, collection))
        except ValueError as e:
            raise HTTPException(422, f"{f.filename}: {e}")
    return {"documents": results}


@app.get("/documents")
def list_documents(collection: str = "default"):
    with conn() as c:
        rows = c.execute(
            "SELECT id, title, n_chunks, created_at FROM documents WHERE collection = %s ORDER BY id DESC",
            (collection,),
        ).fetchall()
    return {"documents": rows}


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: int):
    with conn() as c:
        if c.execute("DELETE FROM documents WHERE id = %s", (doc_id,)).rowcount == 0:
            raise HTTPException(404, "document not found")
    return {"deleted": doc_id}


@app.post("/search")
def search_endpoint(req: SearchRequest):
    t0 = time.perf_counter()
    hits = search(req.query, req.k, req.mode, req.collection)
    return {"hits": [_hit_json(h) for h in hits], "ms": round((time.perf_counter() - t0) * 1000)}


@app.post("/ask")
def ask(req: SearchRequest):
    t0 = time.perf_counter()
    hits = search(req.query, req.k, req.mode, req.collection)
    t1 = time.perf_counter()
    result = llm.answer(req.query, hits)
    t2 = time.perf_counter()
    return {
        **result,
        "sources": [_hit_json(h) for h in hits],
        "timing_ms": {"retrieval": round((t1 - t0) * 1000), "generation": round((t2 - t1) * 1000)},
    }
