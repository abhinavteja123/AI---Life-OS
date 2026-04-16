import { supabase } from "../lib/supabase";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

/** Get the current Supabase session token (or null). */
async function getToken(): Promise<string | null> {
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? null;
}

/** Build headers with optional Auth bearer token. */
async function authHeaders(): Promise<HeadersInit> {
  const token = await getToken();
  const headers: HeadersInit = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  return headers;
}

export type SchedulePayload = {
  schedule: Array<Record<string, unknown>>;
  detailed_plan: Array<Record<string, unknown>>;
  dag_edges: Array<[string, string]>;
  decisions: Array<Record<string, unknown>>;
  nlp_analysis: Record<string, unknown>;
  explanation: string[];
  session_id: string;
  module_trace?: Record<string, unknown>;
  astar_log?: Array<Record<string, unknown>>;
  ga_log?: Array<{ generation: number; best: number; avg: number; best_order?: string[] }>;
  // Feature extensions
  gamification?: {
    xp_gained: number;
    total_xp: number;
    level: number;
    streak_days: number;
    breakdown: Array<{ reason: string; xp: number }>;
    new_badges: string[];
    all_badges: string[];
    badge_definitions: Array<{ id: string; name: string; desc: string }>;
  };
  burnout?: {
    risk_level: string;
    risk_score: number;
    factors: string[];
    recommendation: string;
  };
  circadian_scores?: Array<{
    time_label: string;
    focus_score: number;
    recommendation: string;
    hour: number;
  }>;
  knowledge_suggestions?: Array<{
    task: string;
    prerequisites: Array<{
      topic: string;
      label: string;
      is_known: boolean;
      review_time_mins: number;
    }>;
  }>;
  srs_summary?: {
    total_topics: number;
    due_now: number;
    upcoming_7d: number;
    avg_ef: number;
  };
};

export async function createSchedule(
  text: string,
  userId: string,
  startHour?: number | null,
  endHour?: number | null,
): Promise<SchedulePayload> {
  const body: Record<string, unknown> = { text, user_id: userId };
  if (startHour != null) body.start_hour = startHour;
  if (endHour != null) body.end_hour = endHour;
  const res = await fetch(`${API_BASE}/api/schedule`, {
    method: "POST",
    headers: await authHeaders(),
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || "Schedule creation failed");
  }
  return res.json();
}

export async function submitFeedback(
  sessionId: string,
  taskName: string,
  outcome: "completed" | "skipped" | "rescheduled"
): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/api/feedback`, {
    method: "POST",
    headers: await authHeaders(),
    body: JSON.stringify({ session_id: sessionId, task_name: taskName, outcome }),
  });
  if (!res.ok) throw new Error("Feedback submission failed");
  return res.json();
}

export async function getHistory(
  userId: string
): Promise<{ schedules: Array<Record<string, unknown>> }> {
  const headers = await authHeaders();
  const res = await fetch(`${API_BASE}/api/history/${userId}`, { headers });
  if (!res.ok) throw new Error("History fetch failed");
  return res.json();
}

export async function healthCheck(): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error("Health check failed");
  return res.json();
}

export type UserPreferences = {
  wake_hour: number;
  sleep_hour: number;
  study_duration: number;
  exercise_duration: number;
  break_duration: number;
  break_frequency: number;
  peak_energy: "morning" | "afternoon" | "evening" | "night";
  lunch_hour: number;
  study_strategy: "deep" | "pomodoro";
  pomodoro_work: number;
  pomodoro_break: number;
  hard_tasks_first: boolean;
  max_tasks_per_day: number;
  weekend_relaxed: boolean;
  onboarding_done: boolean;
};

export async function getPreferences(userId: string): Promise<UserPreferences> {
  const headers = await authHeaders();
  const res = await fetch(`${API_BASE}/api/preferences/${userId}`, { headers });
  if (!res.ok) throw new Error("Preferences fetch failed");
  return res.json();
}

export async function savePreferences(
  userId: string,
  prefs: Partial<UserPreferences>,
): Promise<{ ok: boolean; preferences: UserPreferences }> {
  const res = await fetch(`${API_BASE}/api/preferences/${userId}`, {
    method: "PUT",
    headers: await authHeaders(),
    body: JSON.stringify(prefs),
  });
  if (!res.ok) throw new Error("Preferences save failed");
  return res.json();
}
