import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useApi, useAuth } from "../auth";
import { ErrorNote } from "../components/ui";

export function Consent() {
  const api = useApi();
  const { user, refreshUser } = useAuth();
  const nav = useNavigate();
  const [agree, setAgree] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (user?.consent_at) return <Navigate to="/" replace />;

  async function accept() {
    setBusy(true); setError(null);
    try { await api.updateMe({ consent: true }); await refreshUser(); nav("/", { replace: true }); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not save."); }
    finally { setBusy(false); }
  }
  return (
    <div className="auth">
      <h1>Before you start</h1>
      <p>Your resume is personal data. Here is how we handle it:</p>
      <ul className="plain">
        <li>We store your resume text, the skills found in it, and your results so the app can work for you.</li>
        <li>Only you can see them. Nobody else can open your resume or results.</li>
        <li>You can delete any resume, or your whole account with everything in it, at any time in Me.</li>
        <li>SkillMatch checks are practice checks. They are not official certificates.</li>
      </ul>
      <ErrorNote message={error} />
      <label className="check">
        <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
        <span>I understand and agree.</span>
      </label>
      <button className="primary" disabled={!agree || busy} onClick={accept}>{busy ? "Saving..." : "Continue"}</button>
    </div>
  );
}
