# Ask your documents — hybrid-search RAG on Postgres + pgvector

Upload PDFs, Markdown or text files and ask questions about them. Answers are written only from retrieved passages and cite them with `[n]` markers you can click to see the source chunk.

**Stack:** FastAPI · PostgreSQL + pgvector (HNSW) · Postgres full-text search · Ollama (local embeddings and LLM) or the Claude API · React + TypeScript (Vite) · Docker Compose

## How it works

```
upload ─► extract text (pypdf) ─► paragraph-aware chunking with sentence overlap
       ─► embed (nomic-embed-text, 768-d) ─► Postgres: vector(768) + generated tsvector

question ─► vector search (cosine, HNSW) ─┐
         └► keyword search (ts_rank_cd) ──┴► reciprocal rank fusion ─► top-k chunks
         ─► LLM prompt with numbered passages ─► answer with [n] citations
```

- **Hybrid retrieval.** Vector search finds paraphrases, keyword search finds exact identifiers (error codes, part numbers). The two lists are merged with reciprocal rank fusion (k = 60). You can switch between `vector`, `keyword` and `hybrid` per request.
- **Grounded answers.** The prompt allows only the given passages and makes the model say it couldn't find the answer otherwise. If a small local model leaves out citation markers, the API matches each sentence to the passage it overlaps most and returns `citation_method: "inferred"`.
- **Two LLM backends.** `LLM_PROVIDER=ollama` (default, free, local) or `LLM_PROVIDER=claude` (Anthropic API, `claude-opus-5-5`, with server-side refusal fallback enabled).

## Retrieval eval

`backend/eval/` has 38 hand-labelled questions over the sample corpus in `data/sample` (a fictional robotics company handbook). A question counts as a hit only if the chunk is from the right document **and** contains the evidence text. The eval rebuilds the index at three chunk sizes and scores each search mode:

| chunk size | mode | recall@1 | recall@3 | recall@5 | MRR@10 |
|---|---|---|---|---|---|
| 300 | vector | 0.97 | 1.00 | 1.00 | **0.987** |
| 300 | hybrid | 0.87 | 1.00 | 1.00 | 0.934 |
| 800 | vector | 0.89 | 0.95 | 1.00 | 0.934 |
| 800 | hybrid | 0.92 | 0.97 | 1.00 | 0.954 |
| 1500 | vector | 0.66 | 0.92 | 0.95 | 0.787 |
| 1500 | hybrid | 0.76 | 0.97 | 1.00 | 0.871 |

Full table with keyword-only results and latency: [backend/eval/results.md](backend/eval/results.md).

What it shows: on large chunks, vector search alone degrades (recall@1 falls from 0.97 to 0.66) because one embedding has to summarise several topics, and adding keyword search recovers part of that. On small chunks, pure vector search was best on this set.

**Caveat:** the sample corpus is small (6 documents, 12–52 chunks), so recall@5 is close to 1.0 everywhere. Run the same eval on a larger real corpus before quoting numbers.

## Run it locally

Requirements: [uv](https://docs.astral.sh/uv/), Node 20+, [Ollama](https://ollama.com).

```powershell
ollama pull nomic-embed-text
ollama pull gemma3:1b
```

**1. Database.** With Docker:

```powershell
docker compose up -d db
```

(`DATABASE_URL` defaults to `postgresql://rag:rag@localhost:5433/rag`.)

Without Docker, `pgserver` runs Postgres with pgvector from a pip package. It prints the `DATABASE_URL` to use:

```powershell
cd backend; uv run python scripts/local_db.py
```

**2. API** (in a second terminal; set `DATABASE_URL` first if you used `local_db.py`):

```powershell
cd backend; uv run uvicorn app.main:app --port 8000
```

API docs at http://localhost:8000/docs.

**3. Frontend:**

```powershell
cd frontend; npm install; npm run dev
```

Open http://localhost:5173 and upload the files from `data/sample` to try it.

**4. Eval:**

```powershell
cd backend; uv run python -m eval.eval_retrieval
```

### Configuration

| variable | default | |
|---|---|---|
| `DATABASE_URL` | `postgresql://rag:rag@localhost:5433/rag` | |
| `OLLAMA_URL` | `http://localhost:11434` | |
| `OLLAMA_CHAT_MODEL` | `gemma3:1b` | use `gemma3` (4B) or larger for better answers |
| `LLM_PROVIDER` | `ollama` | `claude` to use the Anthropic API |
| `CLAUDE_MODEL` | `claude-opus-5-5` | |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `150` | characters |

To use Claude, sign in with `ant auth login` or set `ANTHROPIC_API_KEY`, then start the API with `LLM_PROVIDER=claude`.

## API

| method | path | |
|---|---|---|
| `POST` | `/documents` | multipart upload, one or more files |
| `GET` | `/documents` | list documents |
| `DELETE` | `/documents/{id}` | delete a document and its chunks |
| `POST` | `/search` | `{query, k, mode}` → ranked chunks |
| `POST` | `/ask` | `{query, k, mode}` → answer, citations, sources, timing |

## Project layout

```
backend/app/        FastAPI app: chunking, embeddings, retrieval, llm, routes
backend/eval/       labelled questions + eval script + results
backend/schema.sql  tables, HNSW and GIN indexes
frontend/src/       React UI
data/sample/        sample corpus (fictional)
```
