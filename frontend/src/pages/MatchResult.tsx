import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useApi } from "../auth";
import { ScoreRing } from "../components/ScoreRing";
import { Card, ErrorNote, Loading, Pill, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { evidenceLabel } from "../util";

const ORDER = ["coverage", "strengths", "gaps", "next_step", "unconfirmed"];

export function MatchResultPage() {
  const api = useApi();
  const nav = useNavigate();
  const id = Number(useParams().id);
  const m = useLoad(`match-${id}`, () => api.match(id), [id]);
  const [hours, setHours] = useState(6);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (m.loading) return <Loading />;
  if (m.error || !m.data) return <ErrorNote message={m.error ?? "Match not found."} onRetry={m.reload} />;
  const d = m.data, b = d.breakdown;

  async function plan() {
    setBusy(true); setError(null);
    try { nav(`/roadmap/${(await api.createRoadmap(id, hours)).id}`); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not make a plan."); }
    finally { setBusy(false); }
  }
  const matched = b.skills.filter((s) => s.status === "matched");
  const missing = b.skills.filter((s) => s.status === "missing");

  return (
    <>
      <h1>{d.target_name}</h1>
      <StaleNote since={m.staleSince} />
      {d.is_template && <p className="muted">Template based on typical requirements. Not a live job listing.</p>}
      <Card>
        <div className="center"><ScoreRing score={d.score} /></div>
        <p className="lead center">{d.explanation.headline}</p>
        {ORDER.filter((k) => d.explanation[k]).map((k) => <p key={k}>{d.explanation[k]}</p>)}
        {d.unconfirmed.length > 0 && (
          <div className="note warn">
            Not counted yet: {d.unconfirmed.join(", ")}. <Link to="/skills">Confirm them</Link> to raise your score.
          </div>
        )}
      </Card>
      <Card title={`What you have (${matched.length})`}>
        {matched.length === 0 ? <p className="muted">Nothing confirmed for this target yet.</p> : (
          <ul className="list">
            {matched.map((s) => (
              <li key={s.skill} className="row"><span><strong>{s.skill}</strong> <small className="muted">{s.importance === "required" ? "required" : "nice to have"}</small></span>
                <Pill tone={s.evidence_level === "verified" ? "good" : "neutral"}>{evidenceLabel(s.evidence_level)}</Pill></li>
            ))}
          </ul>
        )}
      </Card>
      <Card title={`What is missing (${missing.length})`}>
        {missing.length === 0 ? <p className="muted">Nothing missing.</p> : (
          <ul className="list">
            {missing.map((s) => (
              <li key={s.skill} className="row"><span><strong>{s.skill}</strong></span>
                <Pill tone={s.importance === "required" ? "bad" : "warn"}>{s.importance === "required" ? "required" : "nice to have"}</Pill></li>
            ))}
          </ul>
        )}
      </Card>
      {b.gaps.length > 0 && (
        <Card title="Biggest gaps to close">
          <ul className="list">
            {b.gaps.slice(0, 5).map((g) => (
              <li key={g.skill} className="row"><span><strong>{g.skill}</strong><br />
                <small className="muted">{g.gap_type === "missing" ? "Not on your profile" : "Listed, needs proof"}</small></span>
                <Pill tone="info">up to +{g.gain_if_verified} if verified</Pill></li>
            ))}
          </ul>
          <small className="muted">Gains are estimates.</small>
        </Card>
      )}
      <Card title="Make a study plan">
        <ErrorNote message={error} />
        <label>Hours you can study per week
          <select value={hours} onChange={(e) => setHours(Number(e.target.value))}>
            {[3, 6, 10, 15, 20].map((h) => <option key={h} value={h}>{h} hours</option>)}
          </select>
        </label>
        <button className="primary" onClick={plan} disabled={busy || b.gaps.length === 0}>{busy ? "Planning..." : "Create my plan"}</button>
      </Card>
    </>
  );
}
