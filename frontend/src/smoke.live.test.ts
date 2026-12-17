/**
 * Runs the real API client against a real running backend (not mocks).
 *   Backend: DEV_LOGIN_ENABLED=true VERIFICATION_ALLOW_UNREVIEWED=true ENVIRONMENT=development uvicorn app.main:app --port 8000
 *   Then:    SMOKE_API_URL=http://localhost:8000 npx vitest run smoke
 * Skipped when SMOKE_API_URL is not set.
 */
import { describe, expect, it } from "vitest";
import { ApiError, createApi } from "./api";
import { parseServerDate } from "./util";

const URL = process.env.SMOKE_API_URL;
const RESUME = ["Meghana A", "SKILLS", "Python, SQL, Excel, Power BI, Git, Docker", "PROJECTS",
  "- Built a sales dashboard with Python and SQL and Power BI.", "EDUCATION", "B.Tech CSE 2027 CGPA 7.5"].join("\n");

describe.skipIf(!URL)("live backend: a full student journey", () => {
  it("works from sign-in to account deletion", async () => {
    let token: string | null = null;
    let signedOut = false;
    const api = createApi({ baseUrl: URL!, getToken: () => token, onUnauthorized: () => { signedOut = true; } });

    const login = await api.devLogin(`smoke${Date.now()}@example.com`, "Smoke Test");
    token = login.access_token;
    expect(login.user.consent_at).toBeNull();
    await expect(api.resumes()).rejects.toMatchObject({ status: 403 });          // consent comes first
    expect((await api.updateMe({ consent: true })).consent_at).not.toBeNull();

    const resume = await api.pasteResume(RESUME, "My resume");
    const analysis = await api.analyze(resume.id);
    expect(analysis.found).toBeGreaterThanOrEqual(5);
    for (const s of (await api.profileSkills()).filter((x) => x.status === "suggested")) await api.setSkillStatus(s.id, "confirmed");
    expect((await api.profileSkills()).every((s) => s.status === "confirmed")).toBe(true);

    const roles = await api.roles();
    expect(roles).toHaveLength(6);
    expect(roles.every((r) => r.is_template)).toBe(true);
    const analyst = roles.find((r) => r.name === "Data Analyst")!;
    const match = await api.matchRole(analyst.id);
    expect(match.score).toBeGreaterThan(0);
    expect(match.explanation.headline).toContain(String(match.score));
    expect((await api.match(match.id)).score).toBe(match.score);
    expect((await api.matches()).map((m) => m.id)).toContain(match.id);

    const plan = await api.createRoadmap(match.id, 8);
    expect(plan.steps.length).toBeGreaterThan(0);
    const after = await api.setStepStatus(plan.steps[0].id, "done");
    expect(after.progress.done).toBe(1);
    expect((await api.match(match.id)).score).toBe(match.score);                    // progress never changes the score

    const skills = await api.verifiableSkills();
    expect(skills.map((s) => s.skill).sort()).toEqual(["JavaScript", "Machine Learning", "Python", "SQL"]);
    const a1 = await api.startVerification("Python");
    const a2 = await api.startVerification("Python");
    expect(a2.attempt_id).toBe(a1.attempt_id);                                      // no re-rolling
    const left = (parseServerDate(a2.expires_at).getTime() - Date.now()) / 1000;
    expect(left).toBeGreaterThan(9 * 60);                                           // timezone handled
    expect(left).toBeLessThanOrEqual(10 * 60 + 5);
    expect(a1.questions).toHaveLength(5);
    expect(Object.keys(a1.questions[0]).sort()).toEqual(["code", "number", "options", "text"]);
    const result = await api.submitVerification(a1.attempt_id, a1.questions.map((q) => ({ number: q.number, choice: 0 })));
    expect(result.total).toBe(5);
    expect(result.correct + result.review.length).toBe(5);
    if (!result.passed) {
      const blocked = await api.startVerification("Python").catch((e) => e);
      expect(blocked).toBeInstanceOf(ApiError);
      expect(blocked.status).toBe(429);
      expect(blocked.retryAfter).toBeGreaterThan(23 * 3600);
    }

    await api.deleteAccount();
    await expect(api.me()).rejects.toMatchObject({ status: 401 });
    expect(signedOut).toBe(true);
  }, 30_000);
});
