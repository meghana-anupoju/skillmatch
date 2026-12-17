import { Link } from "react-router-dom";
import { useApi, useAuth } from "../auth";
import { Card, ErrorNote, Loading, Pill, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { humanDate, scoreTone } from "../util";

export function Home() {
  const api = useApi();
  const { user } = useAuth();
  const resumes = useLoad("resumes", () => api.resumes());
  const skills = useLoad("skills", () => api.profileSkills());
  const matches = useLoad("matches", () => api.matches());
  const roadmaps = useLoad("roadmaps", () => api.roadmaps());

  if ([resumes, skills, matches, roadmaps].some((l) => l.loading)) return <Loading />;
  const error = [resumes, skills, matches, roadmaps].map((l) => l.error).find(Boolean) ?? null;
  const stale = Math.min(...[resumes, skills, matches, roadmaps].map((l) => l.staleSince ?? Infinity));

  const rs = resumes.data ?? [], sk = skills.data ?? [], ms = matches.data ?? [], rm = roadmaps.data ?? [];
  const suggested = sk.filter((s) => s.status === "suggested").length;
  const confirmed = sk.filter((s) => s.status === "confirmed").length;
  const planned = new Set(rm.map((r) => r.match_id));
  const unplanned = ms.find((m) => !planned.has(m.id));

  let next: { title: string; text: string; to: string; cta: string };
  if (rs.length === 0) next = { title: "Add your resume", text: "Upload a PDF or Word file, or paste the text.", to: "/resume", cta: "Add resume" };
  else if (sk.length === 0) next = { title: "Find your skills", text: "Let SkillMatch read your resume and suggest your skills.", to: "/resume", cta: "Analyze resume" };
  else if (suggested > 0) next = { title: `Confirm your skills (${suggested} waiting)`, text: "Only skills you confirm count towards your score.", to: "/skills", cta: "Review skills" };
  else if (confirmed > 0 && ms.length === 0) next = { title: "See how you match a role", text: "Pick a role, or paste a job post.", to: "/match", cta: "Check my match" };
  else if (unplanned) next = { title: "Make a study plan", text: `Turn your gaps for ${unplanned.target_name} into weekly steps.`, to: `/match/${unplanned.id}`, cta: "Open match" };
  else next = { title: "Prove a skill", text: "Pass a short check to earn a verified badge and raise your score.", to: "/verify", cta: "Verify a skill" };

  return (
    <>
      <h1>Hi{user?.name ? `, ${user.name.split(" ")[0]}` : ""}</h1>
      <StaleNote since={Number.isFinite(stale) ? stale : null} />
      <ErrorNote message={error} />
      <Card title="Your next step">
        <h3>{next.title}</h3>
        <p className="muted">{next.text}</p>
        <Link className="button primary" to={next.to}>{next.cta}</Link>
      </Card>
      {ms.length > 0 && (
        <Card title="Your matches">
          <ul className="list">
            {ms.slice(0, 5).map((m) => (
              <li key={m.id}>
                <Link to={`/match/${m.id}`} className="row">
                  <span><strong>{m.target_name}</strong><br /><small className="muted">{humanDate(m.created_at)}</small></span>
                  <Pill tone={scoreTone(m.score) === "high" ? "good" : scoreTone(m.score) === "mid" ? "warn" : "bad"}>{m.score}/100</Pill>
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {rm.length > 0 && (
        <Card title="Study plans">
          <ul className="list">
            {rm.slice(0, 3).map((r) => (
              <li key={r.id}>
                <Link to={`/roadmap/${r.id}`} className="row">
                  <span><strong>{r.target_name}</strong><br /><small className="muted">{r.total_weeks} weeks · {r.total_hours} h</small></span>
                  <Pill tone="info">{r.progress.percent}% done</Pill>
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}
