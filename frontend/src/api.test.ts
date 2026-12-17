import { describe, expect, it, vi } from "vitest";
import { ApiError, createApi } from "./api";

function mk(res: () => Response | Promise<Response>, token: string | null = "tok") {
  const fetchImpl = vi.fn(async () => res());
  const onUnauthorized = vi.fn();
  const api = createApi({ baseUrl: "http://x", getToken: () => token, onUnauthorized, fetchImpl: fetchImpl as unknown as typeof fetch });
  return { api, fetchImpl, onUnauthorized };
}
const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...headers } });

describe("api client", () => {
  it("sends the login token and JSON body", async () => {
    const { api, fetchImpl } = mk(() => json([]));
    await api.setSkillStatus(7, "confirmed");
    const [url, init] = fetchImpl.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("http://x/profile/skills/7");
    expect(init.method).toBe("PATCH");
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer tok");
    expect(init.body).toBe(JSON.stringify({ status: "confirmed" }));
  });
  it("does not send a token when signed out", async () => {
    const { api, fetchImpl } = mk(() => json({}), null);
    await api.devLogin("a@b.co", "A");
    const init = (fetchImpl.mock.calls as unknown as [string, RequestInit][])[0][1];
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined();
  });
  it("turns server errors into readable messages", async () => {
    await expect(mk(() => json({ detail: "Resume not found" }, 404)).api.resumes()).rejects.toMatchObject({ status: 404, message: "Resume not found" });
    await expect(mk(() => json({ detail: [{ msg: "Too short" }, { msg: "Bad" }] }, 422)).api.resumes()).rejects.toMatchObject({ message: "Too short. Bad" });
    await expect(mk(() => json({}, 500)).api.resumes()).rejects.toMatchObject({ message: expect.stringContaining("our side") });
  });
  it("signs the user out on 401 only when a token was sent", async () => {
    const a = mk(() => json({ detail: "Not authenticated" }, 401));
    await expect(a.api.me()).rejects.toBeInstanceOf(ApiError);
    expect(a.onUnauthorized).toHaveBeenCalledTimes(1);
    const b = mk(() => json({ detail: "Invalid Google token" }, 401), null);
    await expect(b.api.googleLogin("x".repeat(20))).rejects.toThrow("Invalid Google token");
    expect(b.onUnauthorized).not.toHaveBeenCalled();
  });
  it("reports a network failure as offline", async () => {
    const { api } = mk(() => { throw new TypeError("Failed to fetch"); });
    const err = await api.me().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.offline).toBe(true);
  });
  it("passes the wait time of a 429 along", async () => {
    const { api } = mk(() => json({ detail: "Try later" }, 429, { "Retry-After": "3600" }));
    await expect(api.startVerification("Python")).rejects.toMatchObject({ status: 429, retryAfter: 3600 });
  });
  it("handles an empty 204 reply and uploads files as form data", async () => {
    const del = mk(() => new Response(null, { status: 204 }));
    await expect(del.api.deleteAccount()).resolves.toBeUndefined();
    const up = mk(() => json({ id: 1 }, 201));
    await up.api.uploadResume(new File(["hello"], "cv.txt"));
    const init = (up.fetchImpl.mock.calls as unknown as [string, RequestInit][])[0][1];
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.headers as Record<string, string>)["Content-Type"]).toBeUndefined();   // the browser adds the boundary
  });
});
