import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "./api";
import { saveCache } from "./storage";
import { fakeApi, MATCH, renderApp, ROADMAP, ROLE, skill, USER } from "./testUtils";

describe("signing in and consent", () => {
  it("sends a signed-out visitor to the login page and hides the test login by default", async () => {
    renderApp(fakeApi(), "/", false);
    expect(await screen.findByText(/Google sign-in is not set up yet/)).toBeInTheDocument();
    expect(screen.queryByText(/Test login/)).not.toBeInTheDocument();
  });
  it("shows the test login only when the development flag is on, and uses it", async () => {
    vi.stubEnv("VITE_ENABLE_DEV_LOGIN", "true");
    const devLogin = vi.fn(async () => ({ access_token: "t", token_type: "bearer", user: { ...USER, consent_at: null } }));
    renderApp(fakeApi({ devLogin }), "/", false);
    await userEvent.click(await screen.findByRole("button", { name: /Continue with test login/ }));
    expect(devLogin).toHaveBeenCalledWith("student@example.com", "Test Student");
    expect(await screen.findByText("Before you start")).toBeInTheDocument();
    vi.unstubAllEnvs();
  });
  it("makes a user without consent accept it before anything else", async () => {
    const me = vi.fn().mockResolvedValueOnce({ ...USER, consent_at: null }).mockResolvedValue(USER);
    const updateMe = vi.fn(async () => USER);
    renderApp(fakeApi({ me, updateMe }), "/skills");
    expect(await screen.findByText("Before you start")).toBeInTheDocument();
    const go = screen.getByRole("button", { name: "Continue" });
    expect(go).toBeDisabled();
    await userEvent.click(screen.getByRole("checkbox"));
    await userEvent.click(go);
    expect(updateMe).toHaveBeenCalledWith({ consent: true });
    expect(await screen.findByText(/Hi, Meghana/)).toBeInTheDocument();
  });
  it("signs out when the token is rejected", async () => {
    const me = vi.fn(async () => { throw new ApiError(401, "Not authenticated"); });
    renderApp(fakeApi({ me }));
    expect(await screen.findByText(/Google sign-in is not set up yet/)).toBeInTheDocument();
    expect(localStorage.getItem("sm:token")).toBeNull();
  });
});

describe("home: the next step", () => {
  it("asks a new user for a resume", async () => {
    renderApp(fakeApi());
    expect(await screen.findByRole("link", { name: "Add resume" })).toHaveAttribute("href", "/resume");
  });
  it("asks to confirm suggested skills before anything else", async () => {
    renderApp(fakeApi({ resumes: vi.fn(async () => [{ id: 1, filename: "cv", source: "paste", size_bytes: 1, created_at: "2026-12-07T00:00:00Z" }]),
      profileSkills: vi.fn(async () => [skill(), skill({ id: 2, skill: "SQL" })]) }));
    expect(await screen.findByText(/Confirm your skills \(2 waiting\)/)).toBeInTheDocument();
  });
  it("offers a study plan for a match that has none", async () => {
    renderApp(fakeApi({ resumes: vi.fn(async () => [{ id: 1 }]), profileSkills: vi.fn(async () => [skill({ status: "confirmed" })]),
      matches: vi.fn(async () => [MATCH]) }));
    expect(await screen.findByText("Make a study plan")).toBeInTheDocument();
    expect(screen.getByText("23/100")).toBeInTheDocument();
  });
  it("shows an error instead of a blank page when loading fails", async () => {
    renderApp(fakeApi({ resumes: vi.fn(async () => { throw new ApiError(500, "Something went wrong on our side. Please try again."); }) }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/our side/);
  });
  it("shows saved data with a notice when the phone is offline", async () => {
    saveCache(USER.id, "resumes", [{ id: 1 }]);
    saveCache(USER.id, "skills", [skill({ status: "confirmed" })]);
    saveCache(USER.id, "matches", [MATCH]);
    saveCache(USER.id, "roadmaps", []);
    const off = vi.fn(async () => { throw new ApiError(0, "offline"); });
    renderApp(fakeApi({ resumes: off, profileSkills: off, matches: off, roadmaps: off }));
    expect(await screen.findByText(/You are offline\. Showing data saved/)).toBeInTheDocument();
    expect(screen.getByText("Data Analyst")).toBeInTheDocument();
  });
});

describe("skills", () => {
  it("confirms and removes suggested skills through the API", async () => {
    const setSkillStatus = vi.fn(async () => skill());
    renderApp(fakeApi({ profileSkills: vi.fn(async () => [skill({ id: 4, match_type: "fuzzy", confidence: 0.6 }), skill({ id: 5, skill: "SQL", status: "confirmed" })]), setSkillStatus }), "/skills");
    expect(await screen.findByText("Check spelling in your resume")).toBeInTheDocument();
    expect(screen.getByText(/60% sure/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Confirm" }));
    expect(setSkillStatus).toHaveBeenCalledWith(4, "confirmed");
    await userEvent.click(screen.getByRole("button", { name: "Remove" }));
    expect(setSkillStatus).toHaveBeenCalledWith(5, "rejected");
  });
  it("adds a skill found by search", async () => {
    const addSkill = vi.fn(async () => skill());
    renderApp(fakeApi({ searchSkills: vi.fn(async () => [{ name: "PostgreSQL", category: "databases" }]), addSkill }), "/skills");
    await userEvent.type(await screen.findByLabelText("Search skills"), "post");
    await userEvent.click(await screen.findByRole("button", { name: "Add" }));
    expect(addSkill).toHaveBeenCalledWith("PostgreSQL");
  });
});

describe("match, study plan and settings", () => {
  it("warns that unconfirmed skills score zero and runs a role match", async () => {
    const matchRole = vi.fn(async () => MATCH);
    renderApp(fakeApi({ roles: vi.fn(async () => [ROLE]), matchRole, match: vi.fn(async () => MATCH) }), "/match");
    expect(await screen.findByText(/no confirmed skills yet/)).toBeInTheDocument();
    await userEvent.click(await screen.findByRole("button", { name: "Check my match" }));
    expect(matchRole).toHaveBeenCalledWith(1);
    expect(await screen.findByText("Your match for Data Analyst is 23 out of 100.")).toBeInTheDocument();
    expect(screen.getByLabelText("Match score 23 out of 100")).toBeInTheDocument();
  });
  it("explains what is not counted yet and creates a plan with the chosen hours", async () => {
    const createRoadmap = vi.fn(async () => ROADMAP);
    renderApp(fakeApi({ match: vi.fn(async () => MATCH), createRoadmap, roadmap: vi.fn(async () => ROADMAP) }), "/match/5");
    expect(await screen.findByText(/Not counted yet: Python/)).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText(/Hours you can study/), "10");
    await userEvent.click(screen.getByRole("button", { name: "Create my plan" }));
    expect(createRoadmap).toHaveBeenCalledWith(5, 10);
    expect(await screen.findByText("Study plan")).toBeInTheDocument();
  });
  it("updates progress from the server's answer when a step status changes", async () => {
    const done = { ...ROADMAP, progress: { done: 1, total: 2, percent: 50 }, steps: ROADMAP.steps.map((s) => (s.id === 11 ? { ...s, status: "done" as const } : s)) };
    const setStepStatus = vi.fn(async () => done);
    renderApp(fakeApi({ roadmap: vi.fn(async () => ROADMAP), setStepStatus }), "/roadmap/9");
    expect(await screen.findByText("0 of 2 steps done")).toBeInTheDocument();
    expect(screen.getAllByText("Suggested resource, not reviewed yet.").length).toBe(2);
    expect(screen.getByText(/No study resources yet for: Tableau/)).toBeInTheDocument();
    const link = screen.getByRole("link", { name: "Open the resource" });
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    await userEvent.selectOptions(screen.getAllByLabelText("Status")[0], "done");
    expect(setStepStatus).toHaveBeenCalledWith(11, "done");
    expect(await screen.findByText("1 of 2 steps done")).toBeInTheDocument();
  });
  it("needs two taps to delete the account", async () => {
    const deleteAccount = vi.fn(async () => undefined);
    renderApp(fakeApi({ deleteAccount }), "/settings");
    await userEvent.click(await screen.findByRole("button", { name: "Delete my account" }));
    expect(deleteAccount).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: /Tap again to delete everything/ }));
    expect(deleteAccount).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(screen.getByText(/Google sign-in is not set up yet/)).toBeInTheDocument());
    expect(localStorage.getItem("sm:token")).toBeNull();
  });
  it("forgets saved data when the user signs out", async () => {
    saveCache(USER.id, "resumes", [{ id: 1 }]);
    renderApp(fakeApi(), "/settings");
    await userEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(Object.keys(localStorage).filter((k) => k.startsWith("sm:"))).toEqual([]);
  });
});
