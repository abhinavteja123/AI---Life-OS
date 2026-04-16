type Props = {
  risk_level: string;
  risk_score: number;
  factors: string[];
  recommendation: string;
};

const COLORS: Record<string, { border: string; bg: string; text: string; icon: string }> = {
  low:      { border: "#22c55e", bg: "#22c55e10", text: "#22c55e", icon: "✅" },
  moderate: { border: "#f59e0b", bg: "#f59e0b10", text: "#f59e0b", icon: "🟡" },
  high:     { border: "#ef4444", bg: "#ef444410", text: "#ef4444", icon: "⚠️" },
};

export function BurnoutAlert({ risk_level, risk_score, factors, recommendation }: Props) {
  const style = COLORS[risk_level] || COLORS.low;

  return (
    <div
      className="rounded-lg border overflow-hidden"
      style={{ borderColor: style.border + "44", background: style.bg }}
    >
      <div className="px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-lg">{style.icon}</span>
          <div>
            <h3 className="text-sm font-medium" style={{ color: style.text }}>
              Burnout Risk: {risk_level.charAt(0).toUpperCase() + risk_level.slice(1)}
            </h3>
            <p className="text-[10px] text-[var(--text-muted)]">
              Score: {(risk_score * 100).toFixed(0)}% — Based on workload analysis
            </p>
          </div>
        </div>
      </div>

      {/* Risk bar */}
      <div className="px-4 pb-2">
        <div className="h-1 w-full rounded-full bg-[var(--bg-elevated)] overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-700"
            style={{ width: `${risk_score * 100}%`, background: style.border }}
          />
        </div>
      </div>

      {/* Factors */}
      {factors.length > 0 && (
        <div className="px-4 pb-2">
          {factors.map((f, i) => (
            <p key={i} className="text-[10px] text-[var(--text-muted)] py-0.5">
              • {f}
            </p>
          ))}
        </div>
      )}

      {/* Recommendation */}
      <div className="px-4 py-2.5 border-t" style={{ borderColor: style.border + "22" }}>
        <p className="text-xs text-[var(--text-secondary)] whitespace-pre-line leading-relaxed">
          {recommendation}
        </p>
      </div>
    </div>
  );
}
