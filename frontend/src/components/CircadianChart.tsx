type Score = { time_label: string; focus_score: number; recommendation: string; hour: number };

type Props = { scores: Score[] };

const REC_COLORS: Record<string, string> = {
  deep_work: "#22c55e",
  moderate_work: "#f59e0b",
  light_work: "#64748b",
  rest_or_break: "#ef4444",
};

const REC_LABELS: Record<string, string> = {
  deep_work: "Deep Work",
  moderate_work: "Moderate",
  light_work: "Light",
  rest_or_break: "Rest",
};

export function CircadianChart({ scores }: Props) {
  if (!scores?.length) return null;

  // Show all slots returned by the API — no hardcoded hour filter
  // Filter only genuinely invalid data (negative hours)
  const visible = scores.filter(s => s.hour >= 0);
  if (!visible.length) return null;

  const W = 480;
  const H = 100;
  const PAD = { left: 36, right: 12, top: 8, bottom: 24 };
  const cW = W - PAD.left - PAD.right;
  const cH = H - PAD.top - PAD.bottom;
  const barW = Math.max(2, (cW / visible.length) - 1);

  return (
    <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] overflow-hidden">
      <div className="px-4 py-2.5 border-b border-[var(--border-default)] flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium text-[var(--text-primary)]">Focus Window</h3>
          <p className="text-[10px] text-[var(--text-muted)]">Circadian rhythm — Folkard & Monk model</p>
        </div>
        <div className="flex gap-2 text-[9px]">
          {Object.entries(REC_LABELS).map(([key, label]) => (
            <span key={key} className="flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full" style={{ background: REC_COLORS[key] }} />
              <span className="text-[var(--text-muted)]">{label}</span>
            </span>
          ))}
        </div>
      </div>
      <div className="p-3 overflow-x-auto">
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ display: "block", margin: "0 auto" }}>
          {visible.map((s, i) => {
            const x = PAD.left + i * (barW + 1);
            const barH = s.focus_score * cH;
            const y = PAD.top + cH - barH;
            const color = REC_COLORS[s.recommendation] || "#475569";
            return (
              <g key={i}>
                <rect x={x} y={y} width={barW} height={barH} rx={1} fill={color} fillOpacity={0.7} />
                {i % 4 === 0 && (
                  <text x={x + barW / 2} y={H - PAD.bottom + 12} textAnchor="middle" fontSize="8" fill="#475569">
                    {s.time_label}
                  </text>
                )}
              </g>
            );
          })}
          {/* Y axis */}
          <line x1={PAD.left - 4} y1={PAD.top} x2={PAD.left - 4} y2={PAD.top + cH} stroke="#1e293b" strokeWidth={1} />
          <text x={PAD.left - 8} y={PAD.top + 6} textAnchor="end" fontSize="7" fill="#475569">1.0</text>
          <text x={PAD.left - 8} y={PAD.top + cH} textAnchor="end" fontSize="7" fill="#475569">0.0</text>
        </svg>
      </div>
    </div>
  );
}
