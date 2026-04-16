import { useMemo } from "react";

type Suggestion = {
  task: string;
  prerequisites: Array<{
    topic: string;
    label: string;
    is_known: boolean;
    review_time_mins: number;
  }>;
};

type Props = { suggestions: Suggestion[] };

export function KnowledgePrereqs({ suggestions }: Props) {
  const filtered = useMemo(
    () => suggestions.filter(s => s.prerequisites.length > 0),
    [suggestions]
  );

  if (!filtered.length) return null;

  return (
    <div className="rounded-lg border border-[#a78bfa44] bg-[#a78bfa08] overflow-hidden">
      <div className="px-4 py-2.5 border-b border-[#a78bfa22]">
        <h3 className="text-sm font-medium text-[#a78bfa]">🕸️ Prerequisite Suggestions</h3>
        <p className="text-[10px] text-[var(--text-muted)]">Knowledge Graph</p>
      </div>
      <div className="px-4 py-3 space-y-3">
        {filtered.map(s => (
          <div key={s.task}>
            <p className="text-xs text-[var(--text-primary)] font-medium mb-1.5">
              Before studying <span className="text-[#a78bfa]">{s.task}</span>, consider:
            </p>
            <div className="space-y-1">
              {s.prerequisites.map(p => (
                <div
                  key={p.topic}
                  className="flex items-center justify-between rounded border border-[var(--border-default)] px-3 py-1.5"
                >
                  <div className="flex items-center gap-2">
                    <span className={`w-1.5 h-1.5 rounded-full ${p.is_known ? "bg-[#22c55e]" : "bg-[#f59e0b]"}`} />
                    <span className="text-xs text-[var(--text-secondary)]">{p.label}</span>
                  </div>
                  <span className="text-[10px] text-[var(--text-muted)]">
                    {p.is_known ? "Known ✓" : `~${p.review_time_mins}min warmup`}
                  </span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
