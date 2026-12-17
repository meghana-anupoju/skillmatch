import { useEffect, useRef, useState, type FormEvent } from "react";
import { Navigate } from "react-router-dom";
import { useApi, useAuth } from "../auth";
import { ErrorNote } from "../components/ui";
import { env } from "../env";

/* eslint-disable @typescript-eslint/no-explicit-any */
export function Login() {
  const api = useApi();
  const { user, signIn } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [email, setEmail] = useState("student@example.com");
  const [name, setName] = useState("Test Student");
  const buttonRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!env.googleClientId) return;
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client";
    s.async = true;
    s.onload = () => {
      const g = (window as any).google?.accounts?.id;
      if (!g || !buttonRef.current) return;
      g.initialize({
        client_id: env.googleClientId,
        callback: async (resp: { credential: string }) => {
          setBusy(true); setError(null);
          try { signIn(await api.googleLogin(resp.credential)); }
          catch (e) { setError(e instanceof Error ? e.message : "Sign-in failed."); }
          finally { setBusy(false); }
        },
      });
      g.renderButton(buttonRef.current, { theme: "outline", size: "large", width: 280, text: "continue_with" });
    };
    document.head.appendChild(s);
    return () => { s.remove(); };
  }, [api, signIn]);

  if (user) return <Navigate to="/" replace />;

  async function devSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try { signIn(await api.devLogin(email, name)); }
    catch (err) { setError(err instanceof Error ? err.message : "Sign-in failed."); }
    finally { setBusy(false); }
  }

  return (
    <div className="auth">
      <h1>SkillMatch</h1>
      <p className="lead">See why you are not getting shortlisted, and the fastest way to fix it.</p>
      <ErrorNote message={error} />
      {env.googleClientId ? (
        <div ref={buttonRef} className="google-btn" aria-label="Sign in with Google" />
      ) : (
        <p className="note info">Google sign-in is not set up yet.</p>
      )}
      {env.devLogin && (
        <form onSubmit={devSubmit} className="card dev">
          <h2>Test login <span className="pill warn">development only</span></h2>
          <label>Email<input value={email} onChange={(e) => setEmail(e.target.value)} type="email" required /></label>
          <label>Name<input value={name} onChange={(e) => setName(e.target.value)} required /></label>
          <button className="primary" disabled={busy}>{busy ? "Signing in..." : "Continue with test login"}</button>
        </form>
      )}
    </div>
  );
}
