import type {
  AnalyzeResult, Badge, MatchDetail, MatchSummary, ProfileSkill, QuizResult, ResumeDetail, ResumeSummary,
  Roadmap, Role, SkillSearchItem, StartedAttempt, StepStatus, TokenResponse, User, VerifiableSkill,
} from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string, public retryAfter?: number) {
    super(message);
    this.name = "ApiError";
  }
  get offline() { return this.status === 0; }
}

export interface ApiOptions {
  baseUrl: string;
  getToken: () => string | null;
  onUnauthorized: () => void;
  fetchImpl?: typeof fetch;
}

function messageFrom(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail.map((d) => (d as { msg?: string }).msg ?? "Invalid input").join(". ");
  }
  if (status === 401) return "Please sign in again.";
  if (status >= 500) return "Something went wrong on our side. Please try again.";
  return "Something went wrong.";
}

export function createApi(opts: ApiOptions) {
  const doFetch = opts.fetchImpl ?? ((...a: Parameters<typeof fetch>) => fetch(...a));

  async function request<T>(method: string, path: string, body?: unknown, form?: FormData): Promise<T> {
    const headers: Record<string, string> = {};
    const token = opts.getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    let res: Response;
    try {
      res = await doFetch(`${opts.baseUrl}${path}`, {
        method, headers, body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
      });
    } catch {
      throw new ApiError(0, "You seem to be offline. Check your connection and try again.");
    }
    if (res.status === 204) return undefined as T;
    let data: unknown = null;
    try { data = await res.json(); } catch { /* not JSON */ }
    if (!res.ok) {
      if (res.status === 401 && token) opts.onUnauthorized();
      const retry = Number(res.headers.get("Retry-After")) || undefined;
      throw new ApiError(res.status, messageFrom(data, res.status), retry);
    }
    return data as T;
  }
  const get = <T>(p: string) => request<T>("GET", p);
  const post = <T>(p: string, b?: unknown) => request<T>("POST", p, b ?? {});
  const patch = <T>(p: string, b: unknown) => request<T>("PATCH", p, b);

  return {
    googleLogin: (id_token: string) => post<TokenResponse>("/auth/google", { id_token }),
    devLogin: (email: string, name: string) => post<TokenResponse>("/auth/dev-login", { email, name }),
    me: () => get<User>("/auth/me"),
    updateMe: (b: { target_role?: string | null; college_year?: number | null; consent?: boolean }) =>
      patch<User>("/auth/me", b),
    deleteAccount: () => request<void>("DELETE", "/account"),

    resumes: () => get<ResumeSummary[]>("/resumes"),
    uploadResume: (file: File) => {
      const f = new FormData();
      f.append("file", file);
      return request<ResumeDetail>("POST", "/resumes", undefined, f);
    },
    pasteResume: (text: string, title: string) => post<ResumeDetail>("/resumes/text", { text, title }),
    deleteResume: (id: number) => request<void>("DELETE", `/resumes/${id}`),
    analyze: (id: number) => post<AnalyzeResult>(`/resumes/${id}/analyze`),

    profileSkills: () => get<ProfileSkill[]>("/profile/skills"),
    setSkillStatus: (id: number, status: "confirmed" | "rejected") =>
      patch<ProfileSkill>(`/profile/skills/${id}`, { status }),
    addSkill: (skill: string) => post<ProfileSkill>("/profile/skills", { skill }),
    searchSkills: (q: string) => get<SkillSearchItem[]>(`/skills/search?q=${encodeURIComponent(q)}&limit=6`),

    roles: () => get<Role[]>("/roles"),
    matchRole: (role_id: number) => post<MatchDetail>("/matches", { role_id }),
    matchJob: (job_description: string, title: string) => post<MatchDetail>("/matches", { job_description, title }),
    matches: () => get<MatchSummary[]>("/matches"),
    match: (id: number) => get<MatchDetail>(`/matches/${id}`),

    createRoadmap: (matchId: number, hours_per_week: number) =>
      post<Roadmap>(`/matches/${matchId}/roadmap`, { hours_per_week }),
    roadmaps: () => get<Roadmap[]>("/roadmaps"),
    roadmap: (id: number) => get<Roadmap>(`/roadmaps/${id}`),
    setStepStatus: (id: number, status: StepStatus) => patch<Roadmap>(`/roadmap-steps/${id}`, { status }),

    verifiableSkills: () => get<VerifiableSkill[]>("/verification/skills"),
    startVerification: (skill: string) => post<StartedAttempt>("/verification/start", { skill }),
    submitVerification: (attemptId: number, answers: { number: number; choice: number }[]) =>
      post<QuizResult>(`/verification/${attemptId}/submit`, { answers }),
    badges: () => get<Badge[]>("/verification/badges"),
  };
}
export type Api = ReturnType<typeof createApi>;
