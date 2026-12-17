import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useApi } from "../auth";
import { Card, ErrorNote, Loading, Pill, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { evidenceLabel } from "../util";
import type { ProfileSkill, SkillSearchItem } from "../types";

export function SkillsPage() {
  const api = useApi();
  const location = useLocation();
  const notice = (location.state as { notice?: string } | null)?.notice;
  const list = useLoad("skills", () => api.profileSkills());
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<SkillSearchItem[]>([]);

  useEffect(() => {
    if (q.trim().length < 1) { setHits([]); return; }
    const t = setTimeout(() => { api.searchSkills(q.trim()).then(setHits).catch(() => setHits([])); }, 250);
    return () => clearTimeout(t);
  }, [q, api]);

  async function act(id: number, fn: () => Promise<unknown>) {
    setBusyId(id); setError(null);
    try { await fn(); list.reload(); }
    catch (e) { setError(e instanceof Error ? e.message : "Something went wrong."); }
    finally { setBusyId(null); }
  }
  async function add(name: string) {
    setError(null);
    try { await api.addSkill(name); setQ(""); setHits([]); list.reload(); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not add the skill."); }
  }

  const skills = list.data ?? [];
  const by = (s: ProfileSkill["status"]) => skills.filter((x) => x.status === s);

  const row = (s: ProfileSkill, actions: React.ReactNode) => (
    <li key={s.id} className="row">
      <span>
        <strong>{s.skill}</strong>{" "}
        {s.evidence_level === "verified" ? <Pill tone="good">Verified</Pill> : <Pill>{evidenceLabel(s.evidence_level)}</Pill>}
        {s.status === "suggested" && s.match_type === "fuzzy" && <Pill tone="warn">Check spelling in your resume</Pill>}
        <br /><small className="muted">{s.category}{s.status === "suggested" ? ` · ${Math.round(s.confidence * 100)}% sure` : ""}</small>
      </span>
      <span className="actions">{actions}</span>
    </li>
  );

  return (
    <>
      <h1>Your skills</h1>
      {notice && <div className="note info" role="status">{notice}</div>}
      <StaleNote since={list.staleSince} />
      <ErrorNote message={error ?? list.error} onRetry={list.error ? list.reload : undefined} />
      {list.loading ? <Loading /> : (
        <>
          {skills.length === 0 && (
            <Card><p>No skills yet. <Link to="/resume">Add your resume</Link> and we will suggest some.</p></Card>
          )}
          {by("suggested").length > 0 && (
            <Card title={`To confirm (${by("suggested").length})`}>
              <p className="muted">Only confirmed skills count towards your match score.</p>
              <ul className="list">
                {by("suggested").map((s) => row(s, <>
                  <button className="primary" disabled={busyId === s.id} onClick={() => act(s.id, () => api.setSkillStatus(s.id, "confirmed"))}>Confirm</button>
                  <button disabled={busyId === s.id} onClick={() => act(s.id, () => api.setSkillStatus(s.id, "rejected"))}>Not mine</button>
                </>))}
              </ul>
            </Card>
          )}
          {by("confirmed").length > 0 && (
            <Card title={`Confirmed (${by("confirmed").length})`}>
              <ul className="list">
                {by("confirmed").map((s) => row(s, s.evidence_level === "verified" ? null :
                  <button disabled={busyId === s.id} onClick={() => act(s.id, () => api.setSkillStatus(s.id, "rejected"))}>Remove</button>))}
              </ul>
              <Link className="button" to="/verify">Prove a skill</Link>
            </Card>
          )}
          <Card title="Add a skill yourself">
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Type a skill, for example SQL" aria-label="Search skills" />
            {hits.length > 0 && (
              <ul className="list">
                {hits.map((h) => (
                  <li key={h.name} className="row"><span>{h.name} <small className="muted">{h.category}</small></span>
                    <button onClick={() => add(h.name)}>Add</button></li>
                ))}
              </ul>
            )}
            {q.trim().length > 0 && hits.length === 0 && <small className="muted">No match. Only skills from our list can be added.</small>}
          </Card>
          {by("rejected").length > 0 && (
            <Card title={`Removed (${by("rejected").length})`}>
              <ul className="list">
                {by("rejected").map((s) => row(s, <button disabled={busyId === s.id} onClick={() => act(s.id, () => api.addSkill(s.skill))}>Add back</button>))}
              </ul>
            </Card>
          )}
        </>
      )}
    </>
  );
}
