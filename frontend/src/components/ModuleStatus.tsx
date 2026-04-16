const MODULES = [
  { name: "M1 · NLP Engine", key: "M1_nlp" },
  { name: "M2 · Rule Engine", key: "M2_rules" },
  { name: "M3 · Memory Store", key: "M3_memory" },
  { name: "M4 · Search + CSP", key: "M4_astar" },
  { name: "M5 · Planner", key: "M5_planner" },
  { name: "M6 · Learning", key: "M6_learning" },
];

type Props = { trace?: Record<string, unknown> | null };

function detail(key: string, sub: Record<string, unknown> | undefined): string {
  if (!sub) return "–";
  switch (key) {
    case "M1_nlp": return `${sub.intent ?? "–"} / ${sub.sentiment ?? "–"}`;
    case "M2_rules": return `${sub.decision_count ?? 0} rules fired`;
    case "M3_memory": return `${sub.fol_facts_loaded ?? 0} facts`;
    case "M4_astar": return `${sub.log_entries ?? 0} states`;
    case "M5_planner": return `${sub.steps ?? 0} subtasks`;
    case "M6_learning": {
      const t = sub.trained ? "RF active" : "RF pending";
      return sub.rl_action ? `${t} · RL: ${sub.rl_action}` : t;
    }
    default: return "–";
  }
}

export function ModuleStatus({ trace }: Props) {
  return (
    <div
      id="module-status"
      className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] p-4"
    >
      <h3 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider mb-3">
        Pipeline Modules
      </h3>

      <div className="space-y-0.5">
        {MODULES.map((m) => {
          const sub = trace?.[m.key] as Record<string, unknown> | undefined;
          const active = sub != null;
          return (
            <div
              key={m.key}
              className="flex items-center justify-between py-1.5 text-sm"
            >
              <div className="flex items-center gap-2">
                <span
                  className="inline-block h-1.5 w-1.5 rounded-full shrink-0"
                  style={{ backgroundColor: active ? "var(--green)" : "var(--border-hover)" }}
                />
                <span className={active ? "text-[var(--text-primary)]" : "text-[var(--text-muted)]"}>
                  {m.name}
                </span>
              </div>
              <span className="text-xs text-[var(--text-muted)] text-right max-w-[160px] truncate">
                {detail(m.key, sub)}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
