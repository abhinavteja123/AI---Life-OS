type Props = {
  intent: string;
  sentiment: string;
  energy: number;
};

function energyLabel(e: number): string {
  if (e < 0.3) return "Low";
  if (e < 0.6) return "Moderate";
  return "High";
}

function energyColor(e: number): string {
  if (e < 0.3) return "var(--red)";
  if (e < 0.6) return "var(--amber)";
  return "var(--green)";
}

export function MoodIndicator({ intent, sentiment, energy }: Props) {
  const pct = Math.round(Math.min(1, Math.max(0, energy)) * 100);

  return (
    <div
      id="mood-indicator"
      className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] p-4"
    >
      <h3 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider mb-3">
        NLP Analysis
      </h3>

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-sm text-[var(--text-secondary)]">Mood</span>
          <span className="text-sm font-medium text-[var(--text-primary)] capitalize">
            {sentiment}
          </span>
        </div>

        <div className="flex items-center justify-between">
          <span className="text-sm text-[var(--text-secondary)]">Intent</span>
          <span className="text-sm font-medium text-[var(--text-primary)] capitalize">
            {intent}
          </span>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-sm text-[var(--text-secondary)]">Energy</span>
            <span className="text-xs font-medium" style={{ color: energyColor(energy) }}>
              {energyLabel(energy)} · {pct}%
            </span>
          </div>
          <div className="h-1.5 rounded-full bg-[var(--bg-elevated)] overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-700"
              style={{ width: `${pct}%`, backgroundColor: energyColor(energy) }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
