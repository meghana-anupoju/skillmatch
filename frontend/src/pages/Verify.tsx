import { Link } from "react-router-dom";
import { useApi } from "../auth";
import { Card, ErrorNote, Loading, Pill, StaleNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { waitText } from "../util";

export function VerifyPage() {
  const api = useApi();
  const list = useLoad("verify-skills", () => api.verifiableSkills());
  return (
    <>
      <h1>Prove a skill</h1>
      <p className="muted">5 questions, 10 minutes, 4 right to pass. A pass adds a Verified badge and raises your score.
        This is a practice check, not an official certificate.</p>
      <StaleNote since={list.staleSince} />
      {list.loading ? <Loading /> : list.error ? <ErrorNote message={list.error} onRetry={list.reload} /> :
        (list.data ?? []).map((s) => (
          <Card key={s.skill}>
            <div className="row">
              <h3>{s.skill}</h3>
              {s.verified && <Pill tone="good">Verified</Pill>}
            </div>
            {s.verified ? <p className="muted">You already hold this badge.</p>
              : !s.available ? <p className="muted">Not available yet. Its questions are still being reviewed.</p>
              : s.retry_after_seconds ? <p className="muted">You can try again in about {waitText(s.retry_after_seconds)}.</p>
              : <Link className="button primary" to={`/verify/${encodeURIComponent(s.skill)}`}>Start the check</Link>}
          </Card>
        ))}
    </>
  );
}
