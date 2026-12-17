export function formatSeconds(total: number): string {
  const s = Math.max(0, Math.floor(total));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
export type Tone = "low" | "mid" | "high";
export function scoreTone(score: number): Tone {
  return score >= 70 ? "high" : score >= 40 ? "mid" : "low";
}
export function evidenceLabel(e: string | null): string {
  return e === "verified" ? "Verified" : e === "project_backed" ? "Used in a project" : e === "listed" ? "Listed only" : "Missing";
}
/** The server sends UTC. Some databases drop the "Z", which would make browsers read it as local time. */
export function parseServerDate(iso: string): Date {
  return new Date(/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`);
}
export function humanDate(iso: string): string {
  const d = parseServerDate(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}
export function timeAgo(ms: number, now = Date.now()): string {
  const m = Math.floor((now - ms) / 60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  return h < 24 ? `${h} h ago` : `${Math.round(h / 24)} days ago`;
}
export function waitText(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.ceil((seconds % 3600) / 60);
  return h > 0 ? `${h} h ${m} min` : `${Math.max(1, m)} min`;
}
export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}
