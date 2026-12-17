import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./api";
import { fakeApi, renderApp } from "./testUtils";
import type { StartedAttempt } from "./types";

const attempt = (expiresInMs: number, naive = false): StartedAttempt => {
  const iso = new Date(Date.now() + expiresInMs).toISOString();
  return {
    attempt_id: 3, skill: "Python", expires_at: naive ? iso.replace("Z", "") : iso, time_limit_minutes: 10, pass_correct: 4,
    questions: [
      { number: 1, text: "What does this code print?", code: "print(1 + 1)", options: ["2", "3", "4", "5"] },
      { number: 2, text: "What is 10 // 3?", code: null, options: ["3", "4", "1", "0"] },
    ],
  };
};
const RESULT = { attempt_id: 3, skill: "Python", correct: 1, total: 2, passed: false, pass_correct: 4, badge_earned: false,
  retry_after_seconds: 86400, review: [{ number: 2, your_answer: "4", correct_answer: "3", why: "Floor division." }] };

afterEach(() => vi.useRealTimers());

describe("verification quiz", () => {
  it("runs a timed attempt, sends the chosen answers, and shows what to learn from", async () => {
    const submitVerification = vi.fn(async () => RESULT);
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(600_000)), submitVerification }), "/verify/Python");
    expect(await screen.findByText("What does this code print?")).toBeInTheDocument();
    expect(screen.getByText("print(1 + 1)")).toBeInTheDocument();
    expect(screen.getByRole("timer")).toHaveTextContent(/^(9:5\d|10:00)$/);
    await userEvent.click(screen.getByLabelText(/^A2$/));
    await userEvent.click(screen.getByRole("button", { name: "Next" }));
    await userEvent.click(screen.getByLabelText(/^B4$/));
    expect(screen.getByRole("button", { name: "Previous" })).toBeEnabled();
    await userEvent.click(screen.getByRole("button", { name: "Submit answers" }));
    expect(submitVerification).toHaveBeenCalledWith(3, [{ number: 1, choice: 0 }, { number: 2, choice: 1 }]);
    expect(await screen.findByText("Not passed")).toBeInTheDocument();
    expect(screen.getByText("1 of 2 correct")).toBeInTheDocument();
    expect(screen.getByText("Floor division.")).toBeInTheDocument();
    expect(screen.getByText(/try again in about 24 h/)).toBeInTheDocument();
  });
  it("warns about unanswered questions on the last screen", async () => {
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(600_000)) }), "/verify/Python");
    await userEvent.click(await screen.findByRole("button", { name: "Next" }));
    expect(screen.getByText(/2 unanswered/)).toBeInTheDocument();
  });
  it("celebrates a pass without exaggerating", async () => {
    const pass = { ...RESULT, correct: 2, passed: true, badge_earned: true, review: [], retry_after_seconds: null };
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(600_000)), submitVerification: vi.fn(async () => pass) }), "/verify/Python");
    await userEvent.click(await screen.findByRole("button", { name: "Next" }));
    await userEvent.click(screen.getByRole("button", { name: "Submit answers" }));
    expect(await screen.findByText("Passed")).toBeInTheDocument();
    expect(screen.getByText(/earned the Verified badge/)).toBeInTheDocument();
  });
  it("submits by itself, exactly once, when time runs out", async () => {
    const submitVerification = vi.fn(async () => RESULT);
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(-5_000)), submitVerification }), "/verify/Python");
    await waitFor(() => expect(submitVerification).toHaveBeenCalledTimes(1));
    expect(submitVerification).toHaveBeenCalledWith(3, []);
    await screen.findByText("Not passed");
    expect(submitVerification).toHaveBeenCalledTimes(1);
  });
  it("counts down from a server time that has no timezone", async () => {
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(300_000, true)) }), "/verify/Python");
    // read as UTC: about 5 minutes are left, whatever timezone the phone is in
    expect(await screen.findByRole("timer")).toHaveTextContent(/^(4:5\d|5:00)$/);
  });
  it("ticks down every second", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(600_000)) }), "/verify/Python");
    await screen.findByRole("timer");
    const before = screen.getByRole("timer").textContent;
    await act(async () => { vi.advanceTimersByTime(65_000); });
    expect(screen.getByRole("timer").textContent).not.toBe(before);
    expect(screen.getByRole("timer")).toHaveTextContent(/^8:5\d$/);
  });
  it("shows the server's message when a check cannot be started", async () => {
    const start = vi.fn(async () => { throw new ApiError(429, "You can try Python again in about 90 minutes", 5400); });
    renderApp(fakeApi({ startVerification: start }), "/verify/Python");
    expect(await screen.findByRole("alert")).toHaveTextContent("about 90 minutes");
  });
  it("does not send a second copy when time runs out while a submission is already on its way", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const submitVerification = vi.fn(() => new Promise<never>(() => {}));   // never answers
    renderApp(fakeApi({ startVerification: vi.fn(async () => attempt(2_000)), submitVerification }), "/verify/Python");
    fireEvent.click(await screen.findByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("button", { name: "Submit answers" }));
    expect(submitVerification).toHaveBeenCalledTimes(1);
    await act(async () => { vi.advanceTimersByTime(5_000); });
    expect(submitVerification).toHaveBeenCalledTimes(1);
  });
});
