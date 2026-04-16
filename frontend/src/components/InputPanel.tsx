import { useState } from "react";
import { VoiceInput } from "./VoiceInput";

type Props = {
  value: string;
  onChange: (v: string) => void;
  onSubmit: (startHour?: number | null, endHour?: number | null) => void;
  loading: boolean;
};

const EXAMPLES = [
  {
    label: "Tired + Exam",
    text: "I'm tired, exam tomorrow, gym planned",
  },
  {
    label: "Motivated + Many tasks",
    text: "I'm feeling great today! I have 3 assignments, gym, and want to read a book",
  },
  {
    label: "Stressed + Overloaded",
    text: "I'm so stressed. I have 5 deadlines this week, an internship task, and my parents are visiting",
  },
];

const HOUR_OPTIONS = Array.from({ length: 24 }, (_, i) => ({
  value: i,
  label: `${i === 0 ? "12" : i <= 12 ? i : i - 12}:00 ${i < 12 ? "AM" : "PM"}`,
}));

export function InputPanel({ value, onChange, onSubmit, loading }: Props) {
  const [showTimeFrame, setShowTimeFrame] = useState(false);
  const [startHour, setStartHour] = useState<number | null>(null);
  const [endHour, setEndHour] = useState<number | null>(null);

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey))
      onSubmit(startHour, endHour);
  };

  const effectiveStart = startHour ?? 8;
  const effectiveEnd = endHour ?? 23;

  return (
    <div id="input-panel">
      <label
        htmlFor="day-input"
        className="block text-sm font-medium text-[var(--text-primary)] mb-1.5"
      >
        What does your day look like?
      </label>
      <p className="text-xs text-[var(--text-muted)] mb-3">
        Describe your tasks, how you're feeling, and any deadlines. The AI engine
        will build an optimized schedule.
      </p>

      <textarea
        id="day-input"
        rows={4}
        className="w-full rounded-lg border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3.5 py-2.5 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none resize-y transition-colors"
        placeholder="e.g. I am very tired and have a machine learning exam tomorrow and I had planned gym"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKey}
        maxLength={2000}
      />

      {/* Time Frame Toggle */}
      <div className="mt-3 flex items-center gap-2">
        <button
          type="button"
          onClick={() => setShowTimeFrame(!showTimeFrame)}
          className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
        >
          <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          {showTimeFrame ? "Hide Time Frame" : "Custom Time Frame"}
        </button>
        {(startHour !== null || endHour !== null) && (
          <span className="text-[10px] text-[var(--accent)] font-medium">
            {HOUR_OPTIONS[effectiveStart].label} – {HOUR_OPTIONS[effectiveEnd > 23 ? 23 : effectiveEnd].label}
          </span>
        )}
      </div>

      {/* Time Frame Picker */}
      {showTimeFrame && (
        <div className="mt-2 p-3 rounded-lg border border-[var(--border-default)] bg-[var(--bg-elevated)] animate-in fade-in slide-in-from-top-1">
          <p className="text-[11px] text-[var(--text-muted)] mb-2.5">
            Schedule tasks within this window only:
          </p>
          <div className="flex items-center gap-3">
            <div className="flex-1">
              <label className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider mb-1 block">
                From
              </label>
              <select
                value={startHour ?? ""}
                onChange={(e) => setStartHour(e.target.value ? Number(e.target.value) : null)}
                className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-card)] px-2.5 py-1.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none transition-colors"
              >
                <option value="">Default (8 AM)</option>
                {HOUR_OPTIONS.filter((h) => h.value < (endHour ?? 24)).map((h) => (
                  <option key={h.value} value={h.value}>
                    {h.label}
                  </option>
                ))}
              </select>
            </div>
            <span className="text-[var(--text-muted)] pt-4">→</span>
            <div className="flex-1">
              <label className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider mb-1 block">
                To
              </label>
              <select
                value={endHour ?? ""}
                onChange={(e) => setEndHour(e.target.value ? Number(e.target.value) : null)}
                className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-card)] px-2.5 py-1.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none transition-colors"
              >
                <option value="">Default (11 PM)</option>
                {HOUR_OPTIONS.filter((h) => h.value > (startHour ?? 0)).map((h) => (
                  <option key={h.value} value={h.value}>
                    {h.label}
                  </option>
                ))}
              </select>
            </div>
            {(startHour !== null || endHour !== null) && (
              <button
                type="button"
                onClick={() => {
                  setStartHour(null);
                  setEndHour(null);
                }}
                className="pt-4 text-xs text-[var(--text-muted)] hover:text-[var(--red)] transition-colors"
                title="Reset to defaults"
              >
                ✕
              </button>
            )}
          </div>
          <p className="text-[10px] text-[var(--text-muted)] mt-2 opacity-70">
            {effectiveEnd - effectiveStart}h available · Tasks will be packed within this window
          </p>
        </div>
      )}

      <div className="flex items-center justify-between mt-3 gap-3">
        <div className="flex items-center gap-2">
          <span className="text-xs text-[var(--text-muted)] tabular-nums">
            {value.length > 0 && `${value.length} chars`}
          </span>
          <VoiceInput
            onTranscript={(t) => onChange(value ? value + " " + t : t)}
            disabled={loading}
          />
        </div>
        <button
          type="button"
          onClick={() => onSubmit(startHour, endHour)}
          disabled={loading || !value.trim()}
          className="inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--accent-hover)] disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          id="plan-btn"
        >
          {loading ? (
            <>
              <span className="spinner" />
              Processing…
            </>
          ) : (
            "Generate Schedule"
          )}
        </button>
      </div>

      <div className="mt-5 pt-4 border-t border-[var(--border-default)]">
        <p className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider mb-2">
          Quick examples
        </p>
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((ex) => (
            <button
              key={ex.label}
              type="button"
              onClick={() => onChange(ex.text)}
              className="rounded-md border border-[var(--border-default)] bg-[var(--bg-card)] px-3 py-1.5 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
            >
              {ex.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
