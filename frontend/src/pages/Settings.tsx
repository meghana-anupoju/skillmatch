import { useEffect, useState } from "react";
import { useApi, useAuth } from "../auth";
import { Card, ErrorNote } from "../components/ui";
import { useLoad } from "../useLoad";
import { humanDate } from "../util";

/* eslint-disable @typescript-eslint/no-explicit-any */
export function SettingsPage() {
  const api = useApi();
  const { user, refreshUser, signOut } = useAuth();
  const roles = useLoad("roles", () => api.roles());
  const badges = useLoad("badges", () => api.badges());
  const [role, setRole] = useState(user?.target_role ?? "");
  const [year, setYear] = useState(String(user?.college_year ?? ""));
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [canInstall, setCanInstall] = useState(!!(window as any).__installPrompt);

  useEffect(() => {
    const h = () => setCanInstall(true);
    window.addEventListener("sm-install-ready", h);
    return () => window.removeEventListener("sm-install-ready", h);
  }, []);

  async function save() {
    setError(null); setMsg(null);
    try {
      await api.updateMe({ target_role: role || null, college_year: year ? Number(year) : null });
      await refreshUser();
      setMsg("Saved.");
    } catch (e) { setError(e instanceof Error ? e.message : "Could not save."); }
  }
  async function install() {
    const p = (window as any).__installPrompt;
    if (!p) return;
    p.prompt();
    await p.userChoice;
    (window as any).__installPrompt = null;
    setCanInstall(false);
  }
  async function remove() {
    if (!confirmDelete) { setConfirmDelete(true); return; }
    try { await api.deleteAccount(); signOut(); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not delete."); }
  }

  return (
    <>
      <h1>Me</h1>
      <p className="muted">{user?.name} · {user?.email}</p>
      <ErrorNote message={error} />
      {msg && <div className="note info" role="status">{msg}</div>}
      <Card title="About you">
        <label>Role you are aiming for
          <select value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="">Not decided</option>
            {(roles.data ?? []).map((r) => <option key={r.id} value={r.name}>{r.name}</option>)}
          </select>
        </label>
        <label>Year of study
          <select value={year} onChange={(e) => setYear(e.target.value)}>
            <option value="">Not set</option>
            {[1, 2, 3, 4].map((y) => <option key={y} value={y}>Year {y}</option>)}
          </select>
        </label>
        <button className="primary" onClick={save}>Save</button>
      </Card>
      <Card title="Your badges">
        {(badges.data ?? []).length === 0 ? <p className="muted">No verified skills yet.</p> : (
          <ul className="list">{(badges.data ?? []).map((b) => (
            <li key={b.skill} className="row"><strong>{b.skill}</strong><small className="muted">{b.verified_at ? humanDate(b.verified_at) : ""}</small></li>))}</ul>
        )}
      </Card>
      {canInstall && <Card title="Install the app"><button onClick={install}>Add SkillMatch to my phone</button></Card>}
      <Card title="Your data">
        <p className="muted">Your resume and results are private to you. Deleting your account removes all of them for good.</p>
        <button className="danger" onClick={remove}>{confirmDelete ? "Tap again to delete everything" : "Delete my account"}</button>
        {confirmDelete && <button onClick={() => setConfirmDelete(false)}>Cancel</button>}
      </Card>
      <button onClick={signOut}>Sign out</button>
    </>
  );
}
