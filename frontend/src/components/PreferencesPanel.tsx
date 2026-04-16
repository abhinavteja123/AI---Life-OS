import { useCallback, useEffect, useState } from "react";
import type { UserPreferences } from "../api/client";
import { getPreferences, savePreferences } from "../api/client";

type Props = {
  userId: string;
  onClose: () => void;
  onSaved?: (prefs: UserPreferences) => void;
};

type FixedTask = { name: string; hour: number; minute: number; duration: number };

const HOUR_LABEL = (h: number) =>
  h === 0 ? "12 AM" : h < 12 ? `${h} AM` : h === 12 ? "12 PM" : `${h - 12} PM`;

export function PreferencesPanel({ userId, onClose, onSaved }: Props) {
  const [prefs, setPrefs] = useState<UserPreferences | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [fixedTasks, setFixedTasks] = useState<FixedTask[]>([]);

  useEffect(() => {
    getPreferences(userId)
      .then((p) => {
        setPrefs(p);
        // Load fixed tasks from prefs
        try {
          const ft = (p as Record<string, unknown>).fixed_tasks;
          if (Array.isArray(ft)) setFixedTasks(ft as FixedTask[]);
        } catch { /* empty */ }
      })
      .finally(() => setLoading(false));
  }, [userId]);

  const update = useCallback(
    (key: keyof UserPreferences, val: number | string | boolean) =>
      setPrefs((p) => (p ? { ...p, [key]: val } : p)),
    [],
  );

  const addFixedTask = () => {
    setFixedTasks((ft) => [...ft, { name: "", hour: 18, minute: 0, duration: 60 }]);
  };

  const updateFixedTask = (idx: number, key: keyof FixedTask, val: string | number) => {
    setFixedTasks((ft) =>
      ft.map((t, i) => (i === idx ? { ...t, [key]: val } : t)),
    );
  };

  const removeFixedTask = (idx: number) => {
    setFixedTasks((ft) => ft.filter((_, i) => i !== idx));
  };

  const handleSave = async () => {
    if (!prefs) return;
    setSaving(true);
    try {
      const payload = { ...prefs, fixed_tasks: fixedTasks };
      const r = await savePreferences(userId, payload as Partial<UserPreferences>);
      setPrefs(r.preferences);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
      onSaved?.(r.preferences);
    } catch {
      // silently fail
    } finally {
      setSaving(false);
    }
  };

  if (loading || !prefs) {
    return (
      <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm">
        <div className="rounded-2xl border border-[var(--border-default)] bg-[var(--bg-card)] px-8 py-12 text-center">
          <span className="spinner" />
          <p className="text-xs text-[var(--text-muted)] mt-2">Loading preferences…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div
        className="w-full max-w-lg mx-4 rounded-2xl border border-[var(--border-default)] bg-[var(--bg-card)] shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-6 py-4 border-b border-[var(--border-default)] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <svg className="w-4 h-4 text-[var(--text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>
            </svg>
            <div>
              <h2 className="text-sm font-semibold text-[var(--text-primary)]">Preferences</h2>
              <p className="text-xs text-[var(--text-muted)] mt-0.5">
                These directly affect how your schedule is built
              </p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg border border-[var(--border-default)] p-1.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors">
            <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="px-6 py-5 space-y-6 max-h-[65vh] overflow-y-auto">

          {/* ── Schedule Window ────── */}
          <section>
            <div className="flex items-center gap-2 mb-3">
              <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
              </svg>
              <h4 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider">Schedule Window</h4>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs text-[var(--text-secondary)] mb-1">Wake up</label>
                <select value={prefs.wake_hour} onChange={(e) => update("wake_hour", +e.target.value)} className="w-full rounded-lg border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none">
                  {Array.from({ length: 13 }, (_, i) => i + 4).map((h) => (
                    <option key={h} value={h}>{HOUR_LABEL(h)}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs text-[var(--text-secondary)] mb-1">Sleep</label>
                <select value={prefs.sleep_hour} onChange={(e) => update("sleep_hour", +e.target.value)} className="w-full rounded-lg border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none">
                  {Array.from({ length: 11 }, (_, i) => i + 18).map((h) => {
                    const dh = h >= 24 ? h - 24 : h;
                    return <option key={h} value={dh}>{HOUR_LABEL(dh)}</option>;
                  })}
                </select>
              </div>
            </div>
          </section>

          {/* ── Default Durations ────── */}
          <section>
            <div className="flex items-center gap-2 mb-3">
              <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <line x1="17" y1="10" x2="3" y2="10"/><line x1="21" y1="6" x2="3" y2="6"/><line x1="21" y1="14" x2="3" y2="14"/><line x1="17" y1="18" x2="3" y2="18"/>
              </svg>
              <h4 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider">Default Durations</h4>
            </div>
            {[
              { key: "study_duration" as const, label: "Study session", options: [30, 45, 60, 90, 120] },
              { key: "exercise_duration" as const, label: "Workout", options: [15, 30, 45, 60, 90] },
              { key: "break_duration" as const, label: "Break", options: [5, 10, 15, 20, 30] },
            ].map((item) => (
              <div key={item.key} className="mb-3">
                <label className="block text-xs text-[var(--text-secondary)] mb-1.5">{item.label}</label>
                <div className="flex gap-1.5">
                  {item.options.map((mins) => (
                    <button key={mins} type="button" onClick={() => update(item.key, mins)}
                      className={`flex-1 rounded-lg border px-1.5 py-1.5 text-xs font-medium transition-all ${
                        prefs[item.key] === mins
                          ? "border-[var(--accent)] bg-[var(--accent)] text-white"
                          : "border-[var(--border-default)] text-[var(--text-secondary)] hover:border-[var(--border-hover)]"
                      }`}
                    >{mins}m</button>
                  ))}
                </div>
              </div>
            ))}
          </section>

          {/* ── Peak Energy ────── */}
          <section>
            <div className="flex items-center gap-2 mb-3">
              <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
              </svg>
              <h4 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider">Peak Energy</h4>
            </div>
            <div className="grid grid-cols-4 gap-1.5">
              {([
                { value: "morning", label: "Morning" },
                { value: "afternoon", label: "Afternoon" },
                { value: "evening", label: "Evening" },
                { value: "night", label: "Night" },
              ] as const).map((opt) => (
                <button key={opt.value} type="button" onClick={() => update("peak_energy", opt.value)}
                  className={`rounded-lg border px-2 py-2 text-xs font-medium transition-all ${
                    prefs.peak_energy === opt.value
                      ? "border-[var(--accent)] bg-[var(--accent-bg)] text-[var(--text-primary)]"
                      : "border-[var(--border-default)] text-[var(--text-secondary)] hover:border-[var(--border-hover)]"
                  }`}
                >{opt.label}</button>
              ))}
            </div>
            <p className="text-[10px] text-[var(--text-muted)] mt-1.5">
              High-priority tasks are scheduled during your peak energy window
            </p>
          </section>

          {/* ── Scheduling Behavior ────── */}
          <section>
            <div className="flex items-center gap-2 mb-3">
              <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>
              </svg>
              <h4 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider">Scheduling Behavior</h4>
            </div>
            <div className="space-y-2">
              <label className="flex items-center justify-between rounded-lg border border-[var(--border-default)] px-3 py-2.5 cursor-pointer hover:border-[var(--border-hover)] transition-colors">
                <div>
                  <span className="text-xs font-medium text-[var(--text-primary)]">Hard tasks first</span>
                  <span className="block text-[10px] text-[var(--text-muted)]">Priority tasks during peak energy hours</span>
                </div>
                <input type="checkbox" checked={prefs.hard_tasks_first} onChange={(e) => update("hard_tasks_first", e.target.checked)} className="w-4 h-4 accent-[var(--accent)]"/>
              </label>
              <label className="flex items-center justify-between rounded-lg border border-[var(--border-default)] px-3 py-2.5 cursor-pointer hover:border-[var(--border-hover)] transition-colors">
                <div>
                  <span className="text-xs font-medium text-[var(--text-primary)]">Weekend relaxed mode</span>
                  <span className="block text-[10px] text-[var(--text-muted)]">Lighter scheduling on Sat & Sun</span>
                </div>
                <input type="checkbox" checked={prefs.weekend_relaxed} onChange={(e) => update("weekend_relaxed", e.target.checked)} className="w-4 h-4 accent-[var(--accent)]"/>
              </label>
            </div>

            <div className="mt-3">
              <label className="block text-xs text-[var(--text-secondary)] mb-1.5">Max tasks per day</label>
              <div className="flex gap-1.5">
                {[4, 6, 8, 10, 12].map((n) => (
                  <button key={n} type="button" onClick={() => update("max_tasks_per_day", n)}
                    className={`flex-1 rounded-lg border px-1.5 py-1.5 text-xs font-medium transition-all ${
                      prefs.max_tasks_per_day === n
                        ? "border-[var(--accent)] bg-[var(--accent)] text-white"
                        : "border-[var(--border-default)] text-[var(--text-secondary)] hover:border-[var(--border-hover)]"
                    }`}
                  >{n}</button>
                ))}
              </div>
            </div>
          </section>

          {/* ── Fixed Tasks ────── */}
          <section>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
                </svg>
                <h4 className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider">Fixed Tasks</h4>
              </div>
              <button type="button" onClick={addFixedTask}
                className="rounded-lg border border-[var(--border-default)] px-2.5 py-1 text-[10px] text-[var(--accent)] hover:border-[var(--accent)] transition-colors"
              >+ Add task</button>
            </div>
            <p className="text-[10px] text-[var(--text-muted)] mb-2">
              Pin recurring tasks at fixed times. These are auto-added every time you generate a schedule.
            </p>

            {fixedTasks.length === 0 ? (
              <div className="rounded-lg border border-dashed border-[var(--border-default)] px-4 py-4 text-center">
                <p className="text-xs text-[var(--text-muted)]">No fixed tasks yet</p>
                <p className="text-[10px] text-[var(--text-muted)] mt-0.5">e.g. "Gym at 6 PM", "Meditation at 7 AM"</p>
              </div>
            ) : (
              <div className="space-y-2">
                {fixedTasks.map((t, i) => (
                  <div key={i} className="flex items-center gap-2 rounded-lg border border-[var(--border-default)] px-3 py-2">
                    <input
                      type="text"
                      value={t.name}
                      onChange={(e) => updateFixedTask(i, "name", e.target.value)}
                      placeholder="Task name"
                      className="flex-1 min-w-0 bg-transparent text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:outline-none"
                    />
                    <select value={t.hour} onChange={(e) => updateFixedTask(i, "hour", +e.target.value)}
                      className="rounded border border-[var(--border-default)] bg-[var(--bg-elevated)] px-1.5 py-1 text-xs text-[var(--text-primary)] focus:outline-none"
                    >
                      {Array.from({ length: 24 }, (_, h) => (
                        <option key={h} value={h}>{HOUR_LABEL(h)}</option>
                      ))}
                    </select>
                    <select value={t.duration} onChange={(e) => updateFixedTask(i, "duration", +e.target.value)}
                      className="rounded border border-[var(--border-default)] bg-[var(--bg-elevated)] px-1.5 py-1 text-xs text-[var(--text-primary)] focus:outline-none"
                    >
                      {[15, 30, 45, 60, 90, 120].map((d) => (
                        <option key={d} value={d}>{d}m</option>
                      ))}
                    </select>
                    <button type="button" onClick={() => removeFixedTask(i)}
                      className="p-1 text-[var(--text-muted)] hover:text-[var(--red)] transition-colors"
                    >
                      <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                      </svg>
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-[var(--border-default)] flex justify-end gap-2">
          <button type="button" onClick={onClose}
            className="rounded-lg border border-[var(--border-default)] px-4 py-2 text-xs text-[var(--text-secondary)] hover:border-[var(--border-hover)] transition-colors"
          >Cancel</button>
          <button type="button" onClick={handleSave} disabled={saving}
            className="rounded-lg bg-[var(--accent)] px-5 py-2 text-xs font-medium text-white hover:bg-[var(--accent-hover)] disabled:opacity-50 transition-colors"
          >{saved ? "✓ Saved!" : saving ? "Saving…" : "Save Preferences"}</button>
        </div>
      </div>
    </div>
  );
}
