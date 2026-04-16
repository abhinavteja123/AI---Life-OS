import { useState } from "react";
import type { UserPreferences } from "../api/client";
import { savePreferences } from "../api/client";

type Props = {
  userId: string;
  onComplete: (prefs: UserPreferences) => void;
};

const HOUR_LABEL = (h: number) =>
  h === 0 ? "12 AM" : h < 12 ? `${h} AM` : h === 12 ? "12 PM" : `${h - 12} PM`;

export function OnboardingModal({ userId, onComplete }: Props) {
  const [step, setStep] = useState(0);
  const [saving, setSaving] = useState(false);
  const [prefs, setPrefs] = useState({
    wake_hour: 8,
    sleep_hour: 23,
    study_duration: 90,
    exercise_duration: 60,
    break_duration: 20,
    peak_energy: "morning" as UserPreferences["peak_energy"],
    hard_tasks_first: true,
    max_tasks_per_day: 8,
  });

  const update = (key: string, val: number | string | boolean) =>
    setPrefs((p) => ({ ...p, [key]: val }));

  const handleSave = async () => {
    setSaving(true);
    try {
      const r = await savePreferences(userId, { ...prefs, onboarding_done: true });
      onComplete(r.preferences);
    } catch {
      onComplete({ ...prefs, onboarding_done: true } as UserPreferences);
    } finally {
      setSaving(false);
    }
  };

  const steps = [
    // Step 0: Welcome
    <div key="welcome" className="text-center space-y-4">
      <div className="mx-auto w-12 h-12 rounded-full bg-[var(--accent-bg)] flex items-center justify-center">
        <svg className="w-6 h-6 text-[var(--accent)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
        </svg>
      </div>
      <h2 className="text-xl font-bold text-[var(--text-primary)]">
        Welcome to AI Life OS
      </h2>
      <p className="text-sm text-[var(--text-secondary)] max-w-sm mx-auto leading-relaxed">
        Answer a few quick questions so the AI builds schedules that match <strong>your</strong> rhythm.
      </p>
      <p className="text-xs text-[var(--text-muted)]">
        Takes about 30 seconds · You can edit these anytime in Settings
      </p>
    </div>,

    // Step 1: Sleep cycle
    <div key="sleep" className="space-y-5">
      <div className="flex items-center gap-2.5">
        <svg className="w-4 h-4 text-[var(--accent)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
        </svg>
        <h3 className="text-sm font-semibold text-[var(--text-primary)]">Your Daily Rhythm</h3>
      </div>
      <p className="text-xs text-[var(--text-muted)]">This sets the start and end of your schedulable day</p>
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-xs text-[var(--text-secondary)] mb-1.5">I wake up at</label>
          <select value={prefs.wake_hour} onChange={(e) => update("wake_hour", +e.target.value)}
            className="w-full rounded-lg border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
          >
            {Array.from({ length: 13 }, (_, i) => i + 4).map((h) => (
              <option key={h} value={h}>{HOUR_LABEL(h)}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-[var(--text-secondary)] mb-1.5">I sleep at</label>
          <select value={prefs.sleep_hour} onChange={(e) => update("sleep_hour", +e.target.value)}
            className="w-full rounded-lg border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
          >
            {Array.from({ length: 11 }, (_, i) => i + 18).map((h) => {
              const dh = h >= 24 ? h - 24 : h;
              return <option key={h} value={dh}>{HOUR_LABEL(dh)}</option>;
            })}
          </select>
        </div>
      </div>
    </div>,

    // Step 2: Durations
    <div key="durations" className="space-y-5">
      <div className="flex items-center gap-2.5">
        <svg className="w-4 h-4 text-[var(--accent)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <line x1="17" y1="10" x2="3" y2="10"/><line x1="21" y1="6" x2="3" y2="6"/><line x1="21" y1="14" x2="3" y2="14"/><line x1="17" y1="18" x2="3" y2="18"/>
        </svg>
        <h3 className="text-sm font-semibold text-[var(--text-primary)]">Default Durations</h3>
      </div>
      <p className="text-xs text-[var(--text-muted)]">Used when you don't specify a time (e.g. "study math")</p>
      {[
        { key: "study_duration", label: "Study session", options: [30, 45, 60, 90, 120] },
        { key: "exercise_duration", label: "Workout", options: [15, 30, 45, 60, 90] },
        { key: "break_duration", label: "Break", options: [5, 10, 15, 20, 30] },
      ].map((item) => (
        <div key={item.key}>
          <label className="block text-xs text-[var(--text-secondary)] mb-2">{item.label}</label>
          <div className="flex gap-2">
            {item.options.map((mins) => (
              <button key={mins} type="button" onClick={() => update(item.key, mins)}
                className={`flex-1 rounded-lg border px-2 py-2 text-xs font-medium transition-all ${
                  prefs[item.key as keyof typeof prefs] === mins
                    ? "border-[var(--accent)] bg-[var(--accent)] text-white shadow-sm"
                    : "border-[var(--border-default)] text-[var(--text-secondary)] hover:border-[var(--border-hover)]"
                }`}
              >{mins}m</button>
            ))}
          </div>
        </div>
      ))}
    </div>,

    // Step 3: Peak energy + behavior
    <div key="peak" className="space-y-5">
      <div className="flex items-center gap-2.5">
        <svg className="w-4 h-4 text-[var(--accent)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
        </svg>
        <h3 className="text-sm font-semibold text-[var(--text-primary)]">Energy & Priority</h3>
      </div>

      <div>
        <label className="block text-xs text-[var(--text-secondary)] mb-2">When are you most productive?</label>
        <div className="grid grid-cols-2 gap-2">
          {([
            { value: "morning", label: "Morning", sub: "6 AM – 12 PM" },
            { value: "afternoon", label: "Afternoon", sub: "12 PM – 5 PM" },
            { value: "evening", label: "Evening", sub: "5 PM – 9 PM" },
            { value: "night", label: "Night", sub: "9 PM – 2 AM" },
          ] as const).map((opt) => (
            <button key={opt.value} type="button" onClick={() => update("peak_energy", opt.value)}
              className={`rounded-lg border px-3 py-2.5 text-left transition-all ${
                prefs.peak_energy === opt.value
                  ? "border-[var(--accent)] bg-[var(--accent-bg)] shadow-sm"
                  : "border-[var(--border-default)] hover:border-[var(--border-hover)]"
              }`}
            >
              <span className="text-xs font-medium text-[var(--text-primary)]">{opt.label}</span>
              <span className="block text-[10px] text-[var(--text-muted)]">{opt.sub}</span>
            </button>
          ))}
        </div>
      </div>

      <label className="flex items-center justify-between rounded-lg border border-[var(--border-default)] px-4 py-3 cursor-pointer hover:border-[var(--border-hover)] transition-colors">
        <div>
          <span className="text-xs font-medium text-[var(--text-primary)]">Hard tasks first</span>
          <span className="block text-[10px] text-[var(--text-muted)]">Schedule demanding tasks during peak hours</span>
        </div>
        <input type="checkbox" checked={prefs.hard_tasks_first} onChange={(e) => update("hard_tasks_first", e.target.checked)} className="w-4 h-4 accent-[var(--accent)]"/>
      </label>

      <div>
        <label className="block text-xs text-[var(--text-secondary)] mb-2">Max tasks per day</label>
        <div className="flex gap-2">
          {[4, 6, 8, 10, 12].map((n) => (
            <button key={n} type="button" onClick={() => update("max_tasks_per_day", n)}
              className={`flex-1 rounded-lg border px-2 py-2 text-xs font-medium transition-all ${
                prefs.max_tasks_per_day === n
                  ? "border-[var(--accent)] bg-[var(--accent)] text-white shadow-sm"
                  : "border-[var(--border-default)] text-[var(--text-secondary)] hover:border-[var(--border-hover)]"
              }`}
            >{n}</button>
          ))}
        </div>
      </div>
    </div>,
  ];

  const isLast = step === steps.length - 1;
  const isFirst = step === 0;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-md mx-4 rounded-2xl border border-[var(--border-default)] bg-[var(--bg-card)] shadow-2xl overflow-hidden">
        {/* Progress */}
        <div className="h-1 bg-[var(--bg-elevated)]">
          <div className="h-full bg-[var(--accent)] transition-all duration-300"
            style={{ width: `${((step + 1) / steps.length) * 100}%` }}
          />
        </div>

        {/* Content */}
        <div className="px-6 py-6 min-h-[300px] flex flex-col justify-center">
          {steps[step]}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-[var(--border-default)] flex items-center justify-between">
          <span className="text-xs text-[var(--text-muted)]">{step + 1} / {steps.length}</span>
          <div className="flex gap-2">
            {!isFirst && (
              <button type="button" onClick={() => setStep((s) => s - 1)}
                className="rounded-lg border border-[var(--border-default)] px-4 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--border-hover)] transition-colors"
              >Back</button>
            )}
            {isFirst && (
              <button type="button" onClick={handleSave}
                className="rounded-lg border border-[var(--border-default)] px-4 py-2 text-xs text-[var(--text-muted)] hover:border-[var(--border-hover)] transition-colors"
              >Skip</button>
            )}
            <button type="button"
              onClick={() => { if (isLast) handleSave(); else setStep((s) => s + 1); }}
              disabled={saving}
              className="rounded-lg bg-[var(--accent)] px-5 py-2 text-xs font-medium text-white hover:bg-[var(--accent-hover)] disabled:opacity-50 transition-colors"
            >{saving ? "Saving..." : isLast ? "Start Planning →" : "Next →"}</button>
          </div>
        </div>
      </div>
    </div>
  );
}
