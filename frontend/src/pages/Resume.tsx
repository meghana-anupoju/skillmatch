import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useApi } from "../auth";
import { Card, ErrorNote, Loading, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { humanDate } from "../util";

export function ResumePage() {
  const api = useApi();
  const nav = useNavigate();
  const list = useLoad("resumes", () => api.resumes());
  const [text, setText] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  async function run<T>(label: string, fn: () => Promise<T>): Promise<T | undefined> {
    setBusy(label); setError(null);
    try { return await fn(); }
    catch (e) { setError(e instanceof Error ? e.message : "Something went wrong."); }
    finally { setBusy(null); }
  }
  const analyze = async (id: number) => {
    const res = await run("analyze", () => api.analyze(id));
    if (res) nav("/skills", { state: { notice: `Found ${res.found} skills. Confirm the ones that are really yours.` } });
  };
  async function upload(file: File | undefined) {
    if (!file) return;
    const r = await run("upload", () => api.uploadResume(file));
    if (fileRef.current) fileRef.current.value = "";
    if (r) { list.reload(); await analyze(r.id); }
  }
  async function paste() {
    const r = await run("paste", () => api.pasteResume(text, "Pasted resume"));
    if (r) { setText(""); list.reload(); await analyze(r.id); }
  }
  async function remove(id: number) {
    if (confirmDelete !== id) { setConfirmDelete(id); return; }
    await run("delete", () => api.deleteResume(id));
    setConfirmDelete(null);
    list.reload();
  }

  return (
    <>
      <h1>Your resume</h1>
      <ErrorNote message={error} />
      <Card title="Upload a file">
        <p className="muted">PDF, Word (.docx) or text. Up to 5 MB. Scanned images are not supported yet.</p>
        <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" aria-label="Choose resume file"
               onChange={(e) => upload(e.target.files?.[0])} disabled={busy !== null} />
        {busy === "upload" && <p className="muted" role="status">Reading your resume...</p>}
      </Card>
      <Card title="Or paste the text">
        <textarea rows={6} value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste your resume text here" />
        <button className="primary" onClick={paste} disabled={busy !== null || text.trim().length < 50}>Use this text</button>
        {text.trim().length > 0 && text.trim().length < 50 && <small className="muted">At least 50 characters.</small>}
      </Card>
      <Card title="Saved resumes">
        <StaleNote since={list.staleSince} />
        {list.loading ? <Loading /> : list.error ? <ErrorNote message={list.error} onRetry={list.reload} /> :
          (list.data ?? []).length === 0 ? <p className="muted">Nothing saved yet.</p> : (
            <ul className="list">
              {(list.data ?? []).map((r) => (
                <li key={r.id} className="row">
                  <span><strong>{r.filename}</strong><br /><small className="muted">{humanDate(r.created_at)} · {r.source === "paste" ? "pasted" : "uploaded"}</small></span>
                  <span className="actions">
                    <button onClick={() => analyze(r.id)} disabled={busy !== null}>Analyze</button>
                    <button className={confirmDelete === r.id ? "danger" : ""} onClick={() => remove(r.id)} disabled={busy !== null}>
                      {confirmDelete === r.id ? "Tap again to delete" : "Delete"}
                    </button>
                  </span>
                </li>
              ))}
            </ul>
          )}
      </Card>
    </>
  );
}
