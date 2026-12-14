import { useEffect, useRef, useState } from "react";

type Mode = "hybrid" | "vector" | "keyword";
type Doc = { id: number; title: string; n_chunks: number };
type Source = { chunk_id: number; title: string; chunk_index: number; content: string; score: number };
type Citation = { n: number; chunk_id: number; title: string; content: string };
type Turn = {
  question: string;
  answer?: string;
  citations?: Citation[];
  sources?: Source[];
  timing?: { retrieval: number; generation: number };
  error?: string;
};

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${path}`, init);
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    throw new Error(body.detail ?? `${r.status} ${r.statusText}`);
  }
  return r.json();
}

/** Render [n] markers as clickable chips that highlight the matching source. */
function AnswerText({ text, onCite }: { text: string; onCite: (n: number) => void }) {
  const parts = text.split(/(\[\d+\])/g);
  return (
    <p className="answer">
      {parts.map((p, i) => {
        const m = p.match(/^\[(\d+)\]$/);
        return m ? (
          <button key={i} className="cite" onClick={() => onCite(Number(m[1]))}>
            {m[1]}
          </button>
        ) : (
          <span key={i}>{p}</span>
        );
      })}
    </p>
  );
}

function TurnView({ turn }: { turn: Turn }) {
  const [open, setOpen] = useState<number | null>(null);
  return (
    <article className="turn">
      <h3 className="question">{turn.question}</h3>
      {turn.error && <p className="error">{turn.error}</p>}
      {!turn.answer && !turn.error && <p className="muted">Searching and writing an answer…</p>}
      {turn.answer && <AnswerText text={turn.answer} onCite={(n) => setOpen(open === n ? null : n)} />}
      {turn.sources && turn.sources.length > 0 && (
        <ol className="sources">
          {turn.sources.map((s, i) => {
            const n = i + 1;
            const cited = turn.citations?.some((c) => c.n === n);
            return (
              <li key={s.chunk_id} className={cited ? "cited" : ""}>
                <button className="source-head" onClick={() => setOpen(open === n ? null : n)}>
                  <span className="num">{n}</span> {s.title} <span className="muted">· chunk {s.chunk_index}</span>
                </button>
                {open === n && <pre className="chunk">{s.content}</pre>}
              </li>
            );
          })}
        </ol>
      )}
      {turn.timing && (
        <p className="muted small">
          retrieval {turn.timing.retrieval} ms · generation {(turn.timing.generation / 1000).toFixed(1)} s
        </p>
      )}
    </article>
  );
}

export default function App() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<Mode>("hybrid");
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const loadDocs = () =>
    api<{ documents: Doc[] }>("/documents")
      .then((r) => setDocs(r.documents))
      .catch((e) => setStatus(`Backend not reachable: ${e.message}`));

  useEffect(() => {
    loadDocs();
  }, []);

  async function upload(files: FileList | null) {
    if (!files?.length) return;
    const form = new FormData();
    Array.from(files).forEach((f) => form.append("files", f));
    setUploading(true);
    setStatus("");
    try {
      const r = await api<{ documents: Doc[] }>("/documents", { method: "POST", body: form });
      setStatus(`Added ${r.documents.map((d) => `${d.title} (${d.n_chunks} chunks)`).join(", ")}`);
      await loadDocs();
    } catch (e) {
      setStatus(`Upload failed: ${(e as Error).message}`);
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function remove(id: number) {
    await api(`/documents/${id}`, { method: "DELETE" });
    loadDocs();
  }

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (!q || busy) return;
    setQuestion("");
    setBusy(true);
    setTurns((t) => [{ question: q }, ...t]);
    const update = (patch: Partial<Turn>) => setTurns((t) => [{ ...t[0], ...patch }, ...t.slice(1)]);
    try {
      const r = await api<{ answer: string; citations: Citation[]; sources: Source[]; timing_ms: Turn["timing"] }>(
        "/ask",
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ query: q, mode, k: 5 }) },
      );
      update({ answer: r.answer, citations: r.citations, sources: r.sources, timing: r.timing_ms });
    } catch (err) {
      update({ error: (err as Error).message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>Ask your documents</h1>
        <p className="muted small">Upload PDF, Markdown or text files, then ask questions. Answers cite the passages they use.</p>
        <label className={`upload ${uploading ? "disabled" : ""}`}>
          {uploading ? "Embedding…" : "Upload files"}
          <input ref={fileRef} type="file" multiple accept=".pdf,.md,.txt" disabled={uploading} onChange={(e) => upload(e.target.files)} hidden />
        </label>
        {status && <p className="small status">{status}</p>}
        <h2>Documents ({docs.length})</h2>
        <ul className="docs">
          {docs.map((d) => (
            <li key={d.id}>
              <span title={d.title}>{d.title}</span>
              <span className="muted small">{d.n_chunks}</span>
              <button className="icon" aria-label={`Delete ${d.title}`} onClick={() => remove(d.id)}>
                ×
              </button>
            </li>
          ))}
          {docs.length === 0 && <li className="muted small">No documents yet.</li>}
        </ul>
      </aside>

      <main className="main">
        <form className="ask" onSubmit={ask}>
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your documents"
            disabled={busy}
            autoFocus
          />
          <select value={mode} onChange={(e) => setMode(e.target.value as Mode)} aria-label="Search mode">
            <option value="hybrid">Hybrid</option>
            <option value="vector">Vector</option>
            <option value="keyword">Keyword</option>
          </select>
          <button type="submit" disabled={busy || !question.trim()}>
            Ask
          </button>
        </form>
        {turns.length === 0 && <p className="muted empty">Try: “How long does a battery charge last?”</p>}
        {turns.map((t, i) => (
          <TurnView key={turns.length - i} turn={t} />
        ))}
      </main>
    </div>
  );
}
