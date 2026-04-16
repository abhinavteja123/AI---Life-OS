type BadgeDef = { id: string; name: string; desc: string };

type Props = {
  level: number;
  totalXp: number;
  xpGained: number;
  streakDays: number;
  badges: BadgeDef[];
  allBadges: BadgeDef[];
  breakdown: Array<{ reason: string; xp: number }>;
};

export function GamificationPanel({
  level,
  totalXp,
  xpGained,
  streakDays,
  badges,
  allBadges,
  breakdown,
}: Props) {
  const xpToNext = 100 - (totalXp % 100);
  const progress = ((totalXp % 100) / 100) * 100;

  return (
    <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-[var(--border-default)] flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium text-[var(--text-primary)]">🏆 Progress</h3>
          <p className="text-[10px] text-[var(--text-muted)]">Gamification · XP & Achievements</p>
        </div>
        {streakDays > 0 && (
          <span className="text-xs font-medium text-[#f59e0b]">
            🔥 {streakDays} day streak
          </span>
        )}
      </div>

      {/* Level + XP bar */}
      <div className="px-4 py-3">
        <div className="flex items-center justify-between mb-1.5">
          <span className="text-xs font-semibold text-[var(--text-primary)]">
            Level {level}
          </span>
          <span className="text-[10px] text-[var(--text-muted)]">
            {totalXp} XP · {xpToNext} to next level
          </span>
        </div>
        <div className="h-2 w-full rounded-full bg-[var(--bg-elevated)] overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-700 ease-out"
            style={{
              width: `${progress}%`,
              background: "linear-gradient(90deg, #4f6ef7, #a78bfa)",
            }}
          />
        </div>
        {xpGained > 0 && (
          <p className="text-[10px] text-[var(--accent)] mt-1">+{xpGained} XP this session</p>
        )}
      </div>

      {/* XP Breakdown */}
      {breakdown.length > 0 && (
        <div className="px-4 pb-3">
          <p className="text-[10px] text-[var(--text-muted)] mb-1.5">Session rewards:</p>
          <div className="space-y-0.5">
            {breakdown.slice(0, 6).map((b, i) => (
              <div key={i} className="flex items-center justify-between text-[10px]">
                <span className="text-[var(--text-secondary)]">{b.reason}</span>
                <span className="text-[var(--accent)] font-medium">+{b.xp}</span>
              </div>
            ))}
            {breakdown.length > 6 && (
              <p className="text-[9px] text-[var(--text-muted)]">+{breakdown.length - 6} more</p>
            )}
          </div>
        </div>
      )}

      {/* Badges */}
      <div className="px-4 pb-3 border-t border-[var(--border-default)] pt-3">
        <p className="text-[10px] text-[var(--text-muted)] mb-2">
          Badges ({badges.length}/{allBadges.length})
        </p>
        <div className="flex flex-wrap gap-1.5">
          {allBadges.map(badge => {
            const earned = badges.some(b => b.id === badge.id);
            return (
              <div
                key={badge.id}
                title={`${badge.name}: ${badge.desc}`}
                className={`
                  flex items-center gap-1 rounded-lg border px-2 py-1 text-[10px] transition-all
                  ${earned
                    ? "border-[var(--accent)]/30 bg-[var(--accent)]/10 text-[var(--text-primary)]"
                    : "border-[var(--border-default)] bg-[var(--bg-elevated)] text-[var(--text-muted)] opacity-40"
                  }
                `}
              >
                <span>{badge.name}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
