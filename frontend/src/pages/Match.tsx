import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useApi } from "../auth";
import { Card, ErrorNote, Loading, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";

export function MatchPage() {
  const api = useApi();
  const nav = useNavigate();
  const roles = useLoad("roles", () => api.roles());
  const skills = useLoad("skills", () => api.profileSkills());
  const [mode, setMode] = useState<"role" | "job">("role");
  const [jd, setJd] = useState("");
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const confirmed = (skills.data ?? []).filter((s) => s.status === "confirmed").length;

  async function go(fn: () => Promise<{ id: number }>) {
    setBusy(true); setError(null);
    try { nav(`/match/${(await fn()).id}`); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not check the match."); }
    finally { setBusy(false); }
  }
  const submitJob = (e: FormEvent) => { e.preventDefault(); void go(() => api.matchJob(jd, title.trim() || "Job post")); };

  return (
    <>
      <h1>Check your match</h1>
      {!skills.loading && confirmed === 0 && (
        <div className="note warn" role="status">
          You have no confirmed skills yet, so your score will be 0. <Link to="/skills">Confirm your skills first</Link>.
        </div>
      )}
      <ErrorNote message={error} />
      <div className="segmented" role="tablist">
        <button role="tab" aria-selected={mode === "role"} className={mode === "role" ? "on" : ""} onClick={() => setMode("role")}>Pick a role</button>
        <button role="tab" aria-selected={mode === "job"} className={mode === "job" ? "on" : ""} onClick={() => setMode("job")}>Paste a job post</button>
      </div>
      {mode === "role" ? (
        <>
          <StaleNote since={roles.staleSince} />
          {roles.loading ? <Loading /> : roles.error ? <ErrorNote message={roles.error} onRetry={roles.reload} /> : (
            <>
              <p className="muted">{roles.data?.[0]?.note}</p>
              {(roles.data ?? []).map((r) => (
                <Card key={r.id}>
                  <h3>{r.name}</h3>
                  <p className="muted">{r.description}</p>
                  <p><small><strong>Must have:</strong> {r.required.join(", ")}</small></p>
                  <button className="primary" disabled={busy} onClick={() => go(() => api.matchRole(r.id))}>Check my match</button>
                </Card>
              ))}
            </>
          )}
        </>
      ) : (
        <form onSubmit={submitJob} className="card">
          <label>Job title (optional)<input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={100} placeholder="Data Analyst Intern" /></label>
          <label>Job post
            <textarea rows={10} value={jd} onChange={(e) => setJd(e.target.value)} placeholder="Paste the full job description here" />
          </label>
          <small className="muted">We look for known skills and sort them into required and nice to have.</small>
          <button className="primary" disabled={busy || jd.trim().length < 40}>{busy ? "Checking..." : "Check my match"}</button>
        </form>
      )}
    </>
  );
}
