import { useState } from "react";
import { useParams } from "react-router-dom";
import { useApi } from "../auth";
import { Card, ErrorNote, Loading, Pill, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { titleCase } from "../util";
import type { Roadmap, StepStatus } from "../types";

export function RoadmapPage() {
  const api = useApi();
  const id = Number(useParams().id);
  const r = useLoad(`roadmap-${id}`, () => api.roadmap(id), [id]);
  const [local, setLocal] = useState<Roadmap | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (r.loading) return <Loading />;
  const rm = local ?? r.data;
  if (r.error || !rm) return <ErrorNote message={r.error ?? "Plan not found."} onRetry={r.reload} />;

  async function setStatus(stepId: number, status: StepStatus) {
    setError(null);
    try { setLocal(await api.setStepStatus(stepId, status)); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not save."); }
  }
  const weeks = [...new Set(rm.steps.map((s) => s.week))];

  return (
    <>
      <h1>Study plan</h1>
      <p className="muted">{rm.target_name} · {rm.total_hours} hours over about {rm.total_weeks} weeks at {rm.hours_per_week} h a week</p>
      <StaleNote since={r.staleSince} />
      <ErrorNote message={error} />
      <Card>
        <div className="progress" role="progressbar" aria-valuenow={rm.progress.percent} aria-valuemin={0} aria-valuemax={100}>
          <div style={{ width: `${rm.progress.percent}%` }} />
        </div>
        <p>{rm.progress.done} of {rm.progress.total} steps done</p>
        <p className="muted"><small>{rm.note}</small></p>
      </Card>
      {rm.skills.length > 0 && (
        <Card title="What each skill could add">
          <ul className="list">
            {rm.skills.map((s) => (
              <li key={s.skill} className="row"><span><strong>{s.skill}</strong></span>
                <span><Pill tone="info">+{s.gain_if_project_backed} with a project</Pill> <Pill tone="good">+{s.gain_if_verified} verified</Pill></span></li>
            ))}
          </ul>
          <small className="muted">Estimates. Your score rises when a project is in your resume (add it, analyze again, confirm) or when you verify the skill.</small>
        </Card>
      )}
      {weeks.map((w) => (
        <Card key={w} title={`Week ${w}`}>
          <ul className="list">
            {rm.steps.filter((s) => s.week === w).map((s) => (
              <li key={s.id} className={`step ${s.status}`}>
                <div className="row">
                  <span><Pill tone={s.step_type === "project" ? "warn" : "neutral"}>{s.step_type === "project" ? "Project" : "Learn"}</Pill> <strong>{s.skill}</strong></span>
                  <small className="muted">~{s.est_hours} h</small>
                </div>
                <p><strong>{s.title}</strong></p>
                <p className="muted">{s.description}</p>
                {s.url && <p><a href={s.url} target="_blank" rel="noopener noreferrer">Open the resource</a></p>}
                {!s.reviewed && <small className="muted">Suggested resource, not reviewed yet.</small>}
                <label className="inline">Status
                  <select value={s.status} onChange={(e) => setStatus(s.id, e.target.value as StepStatus)}>
                    {(["todo", "in_progress", "done"] as StepStatus[]).map((v) => <option key={v} value={v}>{titleCase(v)}</option>)}
                  </select>
                </label>
              </li>
            ))}
          </ul>
        </Card>
      ))}
      {(rm.uncovered.length > 0 || rm.verify_only.length > 0) && (
        <Card title="Not in this plan">
          {rm.uncovered.length > 0 && <p>No study resources yet for: {rm.uncovered.join(", ")}.</p>}
          {rm.verify_only.length > 0 && <p>Already backed by a project, so only a skill check can raise it: {rm.verify_only.join(", ")}.</p>}
        </Card>
      )}
    </>
  );
}
