import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { AppRoutes } from "./App";
import type { Api } from "./api";
import { AuthProvider } from "./auth";
import { TOKEN_KEY } from "./storage";
import type { MatchDetail, ProfileSkill, Roadmap, Role, User } from "./types";

export const USER: User = { id: 1, email: "meghana@example.com", name: "Meghana A", target_role: null, college_year: null, consent_at: "2026-12-07T00:00:00Z" };

export const skill = (over: Partial<ProfileSkill> = {}): ProfileSkill => ({
  id: 1, skill: "Python", category: "languages", status: "suggested", source: "resume",
  evidence_level: "listed", confidence: 0.95, match_type: "exact", ...over,
});
export const ROLE: Role = {
  id: 1, name: "Data Analyst", description: "Turns data into answers.", is_template: true,
  note: "Template based on typical requirements. This is not a live job listing.",
  required: ["SQL", "Python"], preferred: ["Tableau"],
};
export const MATCH: MatchDetail = {
  id: 5, target_type: "role", target_name: "Data Analyst", score: 23, formula_version: "1.0.0",
  created_at: "2026-12-07T10:00:00Z", is_template: true, unconfirmed: ["Python"],
  explanation: { headline: "Your match for Data Analyst is 23 out of 100.", coverage: "You have 1 of 3 skills for this target, including 1 of 2 required skills.", gaps: "Biggest gaps: SQL." },
  breakdown: {
    formula_version: "1.0.0", score: 23, earned_points: 1.8, possible_points: 7,
    counts: { total: 3, matched: 1, missing: 2, required_total: 2, required_matched: 1, preferred_total: 1, preferred_matched: 0 },
    skills: [
      { skill: "SQL", importance: "required", weight: 3, evidence_level: "listed", status: "matched", credit: 0.6, points: 1.8, max_points: 3 },
      { skill: "Python", importance: "required", weight: 3, evidence_level: null, status: "missing", credit: 0, points: 0, max_points: 3 },
      { skill: "Tableau", importance: "preferred", weight: 1, evidence_level: null, status: "missing", credit: 0, points: 0, max_points: 1 },
    ],
    gaps: [{ skill: "Python", importance: "required", gap_type: "missing", priority: 3, gain_if_verified: 43 }],
  },
};
export const ROADMAP: Roadmap = {
  id: 9, match_id: 5, target_name: "Data Analyst", hours_per_week: 6, total_hours: 18, total_weeks: 3,
  progress: { done: 0, total: 2, percent: 0 }, uncovered: ["Tableau"], verify_only: [], note: "Gains are estimates.",
  created_at: "2026-12-07T10:00:00Z",
  skills: [{ skill: "Python", gap_type: "missing", importance: "required", gain_if_project_backed: 34, gain_if_verified: 43, covered: true }],
  steps: [
    { id: 11, order: 1, week: 2, skill: "Python", step_type: "learn", title: "The Python Tutorial", url: "https://docs.python.org/3/tutorial/", est_hours: 12, description: "Official tutorial.", reviewed: false, status: "todo" },
    { id: 12, order: 2, week: 3, skill: "Python", step_type: "project", title: "Expense tracker", url: null, est_hours: 8, description: "Build a CLI. Done when: tests pass.", reviewed: false, status: "todo" },
  ],
};

/** An API where every call succeeds with empty data. Override only what a test cares about. */
export function fakeApi(over: Record<string, unknown> = {}): Api {
  const names = ["googleLogin", "devLogin", "me", "updateMe", "deleteAccount", "resumes", "uploadResume", "pasteResume",
    "deleteResume", "analyze", "profileSkills", "setSkillStatus", "addSkill", "searchSkills", "roles", "matchRole",
    "matchJob", "matches", "match", "createRoadmap", "roadmaps", "roadmap", "setStepStatus", "verifiableSkills",
    "startVerification", "submitVerification", "badges"];
  const lists = new Set(["resumes", "profileSkills", "searchSkills", "roles", "matches", "roadmaps", "verifiableSkills", "badges"]);
  const api: Record<string, unknown> = {};
  for (const n of names) api[n] = vi.fn(async () => (lists.has(n) ? [] : n === "me" || n === "updateMe" ? USER : undefined));
  return { ...api, ...over } as unknown as Api;
}

export function renderApp(api: Api, route = "/", signedIn = true) {
  if (signedIn) localStorage.setItem(TOKEN_KEY, "test-token");
  return render(
    <AuthProvider api={api}>
      <MemoryRouter initialEntries={[route]}><AppRoutes /></MemoryRouter>
    </AuthProvider>,
  );
}
