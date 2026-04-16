import { Component, ReactNode, useEffect, useMemo, useState } from "react";
import type { User } from "@supabase/supabase-js";
import { supabase } from "./lib/supabase";
import { LandingPage } from "./components/LandingPage";
import { AuthPage } from "./components/AuthPage";
import { InputPanel } from "./components/InputPanel";
import { ScheduleTimeline } from "./components/ScheduleTimeline";
import { AIExplanation } from "./components/AIExplanation";
import { MoodIndicator } from "./components/MoodIndicator";
import { ModuleStatus } from "./components/ModuleStatus";
import { HistoryPanel } from "./components/HistoryPanel";
import { AStarViewer } from "./components/AStarViewer";
import { GAEvolutionChart } from "./components/GAEvolutionChart";
import { FeedbackPanel } from "./components/FeedbackPanel";
import { CircadianChart } from "./components/CircadianChart";
import { BurnoutAlert } from "./components/BurnoutAlert";
import { GamificationPanel } from "./components/GamificationPanel";
import { KnowledgePrereqs } from "./components/KnowledgePrereqs";
import { useSchedule } from "./hooks/useSchedule";
import { LiveClock } from "./components/LiveClock";
import { ScheduleAssistant } from "./components/ScheduleAssistant";
import { OnboardingModal } from "./components/OnboardingModal";
import { PreferencesPanel } from "./components/PreferencesPanel";
import { getPreferences } from "./api/client";
import type { UserPreferences } from "./api/client";

// Register PWA service worker
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}

/* ── Error Boundary ──────────────────────────────────────────────────────── */
class ErrorBoundary extends Component<
  { children: ReactNode },
  { hasError: boolean; message: string }
> {
  state = { hasError: false, message: "" };
  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message };
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="max-w-md mx-auto py-24 px-4 text-center">
          <p className="text-sm font-medium text-[var(--red)] mb-2">Something went wrong</p>
          <p className="text-xs text-[var(--text-muted)] mb-4">{this.state.message}</p>
          <button
            type="button"
            onClick={() => this.setState({ hasError: false })}
            className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm text-white hover:bg-[var(--accent-hover)] transition-colors"
          >
            Try Again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

type AppPage = "landing" | "auth" | "dashboard";
type Tab = "plan" | "history";

/* ── Dashboard ───────────────────────────────────────────────────────────── */
function Dashboard({ user }: { user: User }) {
  const [text, setText] = useState("");
  const [tab, setTab] = useState<Tab>("plan");
  const { data, setData, loading, error, run } = useSchedule(user.id);
  const [showPrefs, setShowPrefs] = useState(false);
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [prefsLoaded, setPrefsLoaded] = useState(false);

  // Check if user needs onboarding
  useEffect(() => {
    getPreferences(user.id)
      .then((p) => {
        if (!p.onboarding_done) setShowOnboarding(true);
        setPrefsLoaded(true);
      })
      .catch(() => setPrefsLoaded(true));
  }, [user.id]);
  const displayName =
    user.user_metadata?.full_name?.split(" ")[0] ||
    user.email?.split("@")[0] ||
    "there";

  const nlp = data?.nlp_analysis as Record<string, unknown> | undefined;
  const intent = String(nlp?.intent ?? "–");
  const sentiment = String(nlp?.sentiment ?? "–");
  const energy = Number(nlp?.energy_level ?? 0.5);

  const schedule = useMemo(() => (Array.isArray(data?.schedule) ? data!.schedule : []), [data]);
  const plan = useMemo(() => (Array.isArray(data?.detailed_plan) ? data!.detailed_plan : []), [data]);
  const explanation = useMemo(() => (Array.isArray(data?.explanation) ? data!.explanation : []), [data]);
  const decisions = useMemo(() => (Array.isArray(data?.decisions) ? data!.decisions : []), [data]);

  const handleSubmit = (startHour?: number | null, endHour?: number | null, inputText?: string) => {
    const t = inputText || text;
    if (t.trim()) {
      if (inputText) setText(inputText);
      run(t, startHour, endHour);
      setTab("plan");
    }
  };

  const handleEditBlock = (index: number, updated: Record<string, unknown>) => {
    if (!data) return;
    const newSchedule = [...data.schedule];
    newSchedule[index] = { ...newSchedule[index], ...updated };
    setData({ ...data, schedule: newSchedule });
  };

  const handleDeleteBlock = (index: number) => {
    if (!data) return;
    const newSchedule = data.schedule.filter((_, i) => i !== index);
    setData({ ...data, schedule: newSchedule });
  };

  const handleSignOut = async () => {
    await supabase.auth.signOut();
  };

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="border-b border-[var(--border-default)] bg-[var(--bg-card)]">
        <div className="mx-auto max-w-5xl px-4 sm:px-6">
          <div className="flex items-center justify-between h-14">
            <div className="flex items-center gap-3">
              <h1 className="text-sm font-semibold text-[var(--text-primary)]">AI Life OS</h1>
              <span className="hidden sm:inline text-[10px] text-[var(--text-muted)] border border-[var(--border-default)] rounded px-1.5 py-px">
                v2.0
              </span>
            </div>

            {/* Live clock — centre of header */}
            <LiveClock />

            <div className="flex items-center gap-1">
              {(["plan", "history"] as Tab[]).map((key) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTab(key)}
                  className={`px-4 py-1.5 text-sm capitalize transition-colors ${
                    tab === key
                      ? "text-[var(--text-primary)] font-medium"
                      : "text-[var(--text-muted)] hover:text-[var(--text-secondary)]"
                  }`}
                >
                  {key}
                </button>
              ))}

              {/* User menu */}
              <div className="ml-3 pl-3 border-l border-[var(--border-default)] flex items-center gap-2">
                <span className="text-xs text-[var(--text-muted)] hidden sm:inline">
                  {displayName}
                </span>
                <button
                  type="button"
                  onClick={handleSignOut}
                  className="rounded border border-[var(--border-default)] px-2.5 py-1 text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
                >
                  Sign out
                </button>
                <button
                  type="button"
                  onClick={() => setShowPrefs(true)}
                  title="Preferences"
                  className="rounded border border-[var(--border-default)] p-1.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
                >
                  <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="3"/>
                    <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Sub-header — pipeline */}
      <div className="border-b border-[var(--border-default)] bg-[var(--bg-card)]">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 py-2">
          <p className="text-xs text-[var(--text-muted)]">
            NLP → Rules → A* + GA + CSP → STRIPS → Circadian + SRS + RL
            <span className="hidden sm:inline"> · No external LLM APIs · Hello, {displayName}</span>
          </p>
        </div>
      </div>

      {/* Main */}
      <main className="mx-auto max-w-5xl px-4 sm:px-6 py-6">
        {tab === "plan" && (
          <div className="fade-in">
            <div className="grid gap-5 lg:grid-cols-[1fr_300px]">
              {/* Left: Input */}
              <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] p-4">
                <InputPanel
                  value={text}
                  onChange={setText}
                  onSubmit={(startHour, endHour) => handleSubmit(startHour, endHour)}
                  loading={loading}
                />
              </div>

              {/* Right: Analysis */}
              <div className="space-y-4">
                {nlp ? (
                  <MoodIndicator intent={intent} sentiment={sentiment} energy={energy} />
                ) : (
                  <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] p-4">
                    <p className="text-xs text-[var(--text-muted)]">
                      NLP analysis will appear here after generating a schedule.
                    </p>
                  </div>
                )}
                <ModuleStatus trace={data?.module_trace as Record<string, unknown> | undefined} />
              </div>
            </div>

            {error && (
              <div className="mt-4 rounded-lg border border-[var(--red)] bg-[var(--red-bg)] px-4 py-3">
                <p className="text-sm text-[var(--red)]">{error}</p>
              </div>
            )}

            {data && (
              <div className="mt-6 space-y-4 fade-in">
                {/* Burnout Alert — top priority if high/moderate risk */}
                {data.burnout && data.burnout.risk_level !== "low" && (
                  <BurnoutAlert
                    risk_level={data.burnout.risk_level}
                    risk_score={data.burnout.risk_score}
                    factors={data.burnout.factors}
                    recommendation={data.burnout.recommendation}
                  />
                )}

                <ScheduleTimeline
                  blocks={schedule as never}
                  plan={plan as never}
                  onEditBlock={handleEditBlock as never}
                  onDeleteBlock={handleDeleteBlock}
                />

                {/* Gamification + Feedback row */}
                <div className="grid gap-4 lg:grid-cols-2">
                  {data.gamification && (
                    <GamificationPanel
                      level={data.gamification.level}
                      totalXp={data.gamification.total_xp}
                      xpGained={data.gamification.xp_gained}
                      streakDays={data.gamification.streak_days}
                      badges={data.gamification.badge_definitions}
                      allBadges={(data.gamification as any).all_badge_definitions ?? data.gamification.badge_definitions}
                      breakdown={data.gamification.breakdown}
                    />
                  )}
                  <FeedbackPanel sessionId={data.session_id} blocks={schedule as never} />
                </div>

                {/* Knowledge prerequisite suggestions */}
                {data.knowledge_suggestions && data.knowledge_suggestions.length > 0 && (
                  <KnowledgePrereqs suggestions={data.knowledge_suggestions} />
                )}

                {/* AI Explanation */}
                <AIExplanation lines={explanation} decisions={decisions} />

                {/* Circadian Focus Windows */}
                {data.circadian_scores && data.circadian_scores.length > 0 && (
                  <CircadianChart scores={data.circadian_scores} />
                )}

                {/* A* Search Trace */}
                <AStarViewer log={data.astar_log as never} />

                {/* GA Evolution */}
                <GAEvolutionChart
                  log={data.ga_log ?? []}
                  summary={data.module_trace?.M4_ga as never}
                />

                {/* SRS Summary */}
                {data.srs_summary && data.srs_summary.total_topics > 0 && (
                  <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] px-4 py-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-medium text-[var(--text-primary)]">📚 Spaced Repetition</h3>
                      <span className="text-xs text-[var(--text-muted)]">SM-2 Algorithm · Wozniak 1987</span>
                    </div>
                    <div className="grid grid-cols-4 gap-3 mt-2">
                      {[
                        { label: "Topics", value: data.srs_summary.total_topics },
                        { label: "Due Now", value: data.srs_summary.due_now },
                        { label: "Upcoming 7d", value: data.srs_summary.upcoming_7d },
                        { label: "Avg EF", value: data.srs_summary.avg_ef.toFixed(2) },
                      ].map(s => (
                        <div key={s.label} className="text-center">
                          <p className="text-sm font-semibold text-[var(--text-primary)]">{s.value}</p>
                          <p className="text-[10px] text-[var(--text-muted)]">{s.label}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <p className="text-center text-[10px] text-[var(--text-muted)] pt-2">
                  Session{" "}
                  <code className="text-[var(--text-muted)]">{data.session_id}</code>
                </p>
              </div>
            )}
          </div>
        )}

        {tab === "history" && (
          <div className="fade-in max-w-2xl mx-auto">
            <HistoryPanel
              userId={user.id}
              latestSessionId={data?.session_id ?? null}
              onReplay={(t) => {
                setText(t);
                handleSubmit(null, null, t);
              }}
            />
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-[var(--border-default)] mt-8">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 py-4 flex flex-wrap justify-center gap-2 text-[10px] text-[var(--text-muted)]">
          <span>sentence-transformers · Experta · python-constraint · NetworkX · scikit-learn · Supabase</span>
        </div>
      </footer>
      {/* Floating Schedule Assistant — available on all tabs */}
      <ScheduleAssistant
        userId={user.id}
        sessionId={data?.session_id ?? null}
      />

      {/* Onboarding modal for new users */}
      {showOnboarding && (
        <OnboardingModal
          userId={user.id}
          onComplete={() => setShowOnboarding(false)}
        />
      )}

      {/* Preferences settings panel */}
      {showPrefs && (
        <PreferencesPanel
          userId={user.id}
          onClose={() => setShowPrefs(false)}
        />
      )}
    </div>
  );
}

/* ── Root App — manages page routing ──────────────────────────────────────── */
function App() {
  const [page, setPage] = useState<AppPage>("landing");
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(true);

  useEffect(() => {
    // Check if user is already logged in (persisted session)
    supabase.auth.getSession().then(({ data }) => {
      const u = data.session?.user ?? null;
      setUser(u);
      setPage(u ? "dashboard" : "landing");
      setAuthLoading(false);
    });

    // Listen for auth state changes (login, logout, session refresh)
    const { data: listener } = supabase.auth.onAuthStateChange((_event, session) => {
      const u = session?.user ?? null;
      setUser(u);
      setPage(u ? "dashboard" : "landing");
    });

    return () => listener.subscription.unsubscribe();
  }, []);

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <span className="spinner" />
      </div>
    );
  }

  if (page === "landing") {
    return <LandingPage onGetStarted={() => setPage("auth")} />;
  }

  if (page === "auth") {
    return (
      <AuthPage
        onAuthSuccess={() => {
          // onAuthStateChange will handle the redirect
        }}
      />
    );
  }

  if (page === "dashboard" && user) {
    return <Dashboard user={user} />;
  }

  return <LandingPage onGetStarted={() => setPage("auth")} />;
}

export default function AppRoot() {
  return (
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  );
}
