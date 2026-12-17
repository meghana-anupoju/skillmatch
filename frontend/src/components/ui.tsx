import type { ReactNode } from "react";
import { timeAgo } from "../util";

export function Loading({ label = "Loading..." }: { label?: string }) {
  return <p className="muted center" role="status">{label}</p>;
}
export function ErrorNote({ message, onRetry }: { message: string | null; onRetry?: () => void }) {
  if (!message) return null;
  return (
    <div className="note error" role="alert">
      <span>{message}</span>
      {onRetry && <button className="link" onClick={onRetry}>Try again</button>}
    </div>
  );
}
export function StaleNote({ since }: { since: number | null }) {
  if (!since) return null;
  return <div className="note info" role="status">You are offline. Showing data saved {timeAgo(since)}.</div>;
}
export function Pill({ tone = "neutral", children }: { tone?: "neutral" | "good" | "warn" | "bad" | "info"; children: ReactNode }) {
  return <span className={`pill ${tone}`}>{children}</span>;
}
export function Card({ title, children, actions }: { title?: string; children: ReactNode; actions?: ReactNode }) {
  return (
    <section className="card">
      {(title || actions) && <div className="card-head">{title && <h2>{title}</h2>}{actions}</div>}
      {children}
    </section>
  );
}
