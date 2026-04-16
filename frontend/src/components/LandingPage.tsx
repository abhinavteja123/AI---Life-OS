type Props = { onGetStarted: () => void };

const FEATURES = [
  {
    title: "Natural Language Input",
    desc: "Describe your day in plain English. The NLP engine extracts tasks, deadlines, and your current mood automatically.",
  },
  {
    title: "A* Informed Search",
    desc: "All your tasks are optimally ordered using A* search with a priority × urgency heuristic. Dynamic — scales with task count.",
  },
  {
    title: "Rule-Based Decisions",
    desc: "Experta rules fire based on your energy, deadline pressure, and workload to adjust your plan intelligently.",
  },
  {
    title: "STRIPS Planning",
    desc: "Every task is decomposed into subtasks with preconditions and goals using a STRIPS-style planner with a DAG.",
  },
  {
    title: "Reinforcement Learning",
    desc: "A Q-learning agent in M6 learns your scheduling preferences over time and improves with each session.",
  },
  {
    title: "CSP Scheduling",
    desc: "Non-overlapping time slots are assigned using constraint satisfaction, respecting energy levels and task durations.",
  },
];

export function LandingPage({ onGetStarted }: Props) {
  return (
    <div className="min-h-screen flex flex-col">
      {/* Nav */}
      <header className="border-b border-[var(--border-default)] bg-[var(--bg-card)]">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 flex items-center justify-between h-14">
          <span className="text-sm font-semibold text-[var(--text-primary)]">AI Life OS</span>
          <button
            type="button"
            onClick={onGetStarted}
            className="rounded-lg border border-[var(--border-default)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
          >
            Sign in
          </button>
        </div>
      </header>

      {/* Hero */}
      <section className="flex-1 flex items-center justify-center px-4 py-20">
        <div className="text-center max-w-2xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-[var(--border-default)] bg-[var(--bg-card)] px-3 py-1 text-[10px] text-[var(--text-muted)] mb-6">
            <span className="inline-block h-1.5 w-1.5 rounded-full bg-[var(--green)]" />
            Classical AI · No LLM APIs · Production Ready
          </div>

          <h1 className="text-3xl sm:text-4xl font-bold text-[var(--text-primary)] leading-tight mb-4">
            Plan your day with<br />
            <span className="text-[var(--accent)]">intelligent AI</span>
          </h1>

          <p className="text-sm text-[var(--text-secondary)] leading-relaxed mb-8 max-w-lg mx-auto">
            Describe your tasks and mood in plain English. AI Life OS uses NLP, rule-based
            reasoning, A* search, STRIPS planning and reinforcement learning to build your
            optimal daily schedule.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
            <button
              type="button"
              id="get-started-btn"
              onClick={onGetStarted}
              className="rounded-lg bg-[var(--accent)] px-5 py-2.5 text-sm font-medium text-white hover:bg-[var(--accent-hover)] transition-colors"
            >
              Get started free
            </button>
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-[var(--border-default)] px-5 py-2.5 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
            >
              API documentation →
            </a>
          </div>
        </div>
      </section>

      {/* Pipeline banner */}
      <section className="border-y border-[var(--border-default)] bg-[var(--bg-card)] py-4">
        <div className="mx-auto max-w-5xl px-4 sm:px-6">
          <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-xs text-[var(--text-muted)]">
            {["M1 · NLP Engine", "→", "M2 · Rule Engine", "→", "M4 · A* + CSP", "→", "M5 · STRIPS Planner", "→", "M6 · RL Learning"].map((s, i) => (
              <span key={i} className={s === "→" ? "text-[var(--border-hover)]" : ""}>{s}</span>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-16 px-4">
        <div className="mx-auto max-w-5xl">
          <p className="text-center text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider mb-8">
            How it works
          </p>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <div
                key={f.title}
                className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] p-4"
              >
                <h3 className="text-sm font-medium text-[var(--text-primary)] mb-1.5">{f.title}</h3>
                <p className="text-xs text-[var(--text-secondary)] leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[var(--border-default)] py-4">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 flex flex-wrap justify-center gap-2 text-[10px] text-[var(--text-muted)]">
          <span>sentence-transformers · Experta · python-constraint · NetworkX · scikit-learn · Supabase</span>
        </div>
      </footer>
    </div>
  );
}
