export interface User {
  id: number;
  email: string;
  name: string;
  target_role: string | null;
  college_year: number | null;
  consent_at: string | null;
}
export interface TokenResponse { access_token: string; token_type: string; user: User }

export interface ResumeSummary { id: number; filename: string; source: string; size_bytes: number; created_at: string }
export interface ResumeDetail extends ResumeSummary { text: string }

export type SkillStatus = "suggested" | "confirmed" | "rejected";
export type Evidence = "listed" | "project_backed" | "verified";
export interface ProfileSkill {
  id: number; skill: string; category: string; status: SkillStatus; source: string;
  evidence_level: Evidence; confidence: number; match_type: string;
}
export interface AnalyzeResult {
  extractor_version: string; found: number; new: number; updated: number;
  kept_user_choice: number; skills: ProfileSkill[];
}
export interface SkillSearchItem { name: string; category: string }

export interface Role {
  id: number; name: string; description: string; is_template: boolean; note: string;
  required: string[]; preferred: string[];
}
export interface MatchSummary {
  id: number; target_type: string; target_name: string; score: number; formula_version: string; created_at: string;
}
export interface BreakdownSkill {
  skill: string; importance: "required" | "preferred"; weight: number; evidence_level: Evidence | null;
  status: "matched" | "missing"; credit: number; points: number; max_points: number;
}
export interface Gap {
  skill: string; importance: string; gap_type: "missing" | "strengthen"; priority: number; gain_if_verified: number;
}
export interface Breakdown {
  formula_version: string; score: number; earned_points: number; possible_points: number;
  counts: {
    total: number; matched: number; missing: number; required_total: number; required_matched: number;
    preferred_total: number; preferred_matched: number;
  };
  skills: BreakdownSkill[]; gaps: Gap[];
}
export interface MatchDetail extends MatchSummary {
  is_template: boolean; explanation: Record<string, string>; unconfirmed: string[]; breakdown: Breakdown;
}

export type StepStatus = "todo" | "in_progress" | "done";
export interface RoadmapStep {
  id: number; order: number; week: number; skill: string; step_type: "learn" | "project"; title: string;
  url: string | null; est_hours: number; description: string; reviewed: boolean; status: StepStatus;
}
export interface SkillPlan {
  skill: string; gap_type: string; importance: string; gain_if_project_backed: number;
  gain_if_verified: number; covered: boolean;
}
export interface Roadmap {
  id: number; match_id: number; target_name: string; hours_per_week: number; total_hours: number;
  total_weeks: number; progress: { done: number; total: number; percent: number };
  steps: RoadmapStep[]; skills: SkillPlan[]; uncovered: string[]; verify_only: string[]; note: string;
  created_at: string;
}

export interface VerifiableSkill {
  skill: string; total_questions: number; reviewed_questions: number; available: boolean;
  verified: boolean; retry_after_seconds: number | null;
}
export interface QuizQuestion { number: number; text: string; code: string | null; options: string[] }
export interface StartedAttempt {
  attempt_id: number; skill: string; expires_at: string; time_limit_minutes: number;
  pass_correct: number; questions: QuizQuestion[];
}
export interface QuizResult {
  attempt_id: number; skill: string; correct: number; total: number; passed: boolean; pass_correct: number;
  review: { number: number; your_answer: string | null; correct_answer: string; why: string }[];
  badge_earned: boolean; retry_after_seconds: number | null;
}
export interface Badge { skill: string; verified_at: string | null }
