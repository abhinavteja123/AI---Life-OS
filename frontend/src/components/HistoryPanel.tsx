import { useCallback, useEffect, useState } from "react";
import { getHistory } from "../api/client";

type Entry = {
  session_id: string;
  input_text: string;
  schedule: unknown[];
  decisions: unknown[];
  created_at: string | null;
};

type Props = {
  userId: string;
  onReplay?: (text: string) => void;
  /** Pass the latest session_id so the panel auto-refreshes when a new schedule arrives */
  latestSessionId?: string | null;
};

function formatTimestamp(iso: string | null): { date: string; time: string; relative: string } {
  if (!iso) return { date: "–", time: "–", relative: "No date" };

  // Handle multiple timestamp formats:
  // - SQLite: "2026-04-16T09:48:31.123456" (no timezone)
  // - Supabase: "2026-04-16T09:48:31+00:00" or "2026-04-16 09:48:31.123+00"
  // - ISO: "2026-04-16T09:48:31.123Z"
  let normalized = iso.trim();
  // Replace space separator with T for Supabase format
  normalized = normalized.replace(/^(\d{4}-\d{2}-\d{2})\s+(\d)/, "$1T$2");
  // If no timezone info at all, assume UTC
  if (!/[Z+]/.test(normalized.slice(10))) {
    normalized += "Z";
  }

  const d = new Date(normalized);
  if (isNaN(d.getTime())) return { date: "–", time: "–", relative: "–" };

  const now = new Date();
  const diffMs = now.getTime() - d.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMins / 60);
  const diffDays = Math.floor(diffHours / 24);

  const date = d.toLocaleDateString("en-IN", {
    day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata",
  });
  const time = d.toLocaleTimeString("en-IN", {
    hour: "2-digit", minute: "2-digit", hour12: true, timeZone: "Asia/Kolkata",
  });

  let relative: string;
  if (diffMins < 0)          relative = "Just now";
  else if (diffMins < 1)     relative = "Just now";
  else if (diffMins < 60)    relative = `${diffMins}m ago`;
  else if (diffHours < 24)   relative = `${diffHours}h ago`;
  else if (diffDays === 1)   relative = "Yesterday";
  else if (diffDays < 7)     relative = `${diffDays} days ago`;
  else                       relative = date;

  return { date, time, relative };
}

export function HistoryPanel({ userId, onReplay, latestSessionId }: Props) {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    else setRefreshing(true);
    try {
      const r = await getHistory(userId);
      setEntries((r.schedules as Entry[]) || []);
    } catch {
      setEntries([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [userId]);

  // Initial load
  useEffect(() => { load(); }, [load]);

  // Auto-refresh when a new schedule is generated
  useEffect(() => {
    if (latestSessionId) {
      const t = setTimeout(() => load(true), 800); // small delay to let backend commit
      return () => clearTimeout(t);
    }
  }, [latestSessionId, load]);

  return (
    <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)]">
      {/* Header */}
      <div className="px-4 py-3 border-b border-[var(--border-default)] flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium text-[var(--text-primary)]">Schedule History</h3>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            {entries.length > 0 ? `${entries.length} sessions saved in M3` : "Past planning sessions"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {entries.length > 0 && (
            <span className="text-[10px] text-[var(--text-muted)] border border-[var(--border-default)] rounded px-2 py-0.5">
              Supabase M3
            </span>
          )}
          {/* Refresh button */}
          <button
            type="button"
            onClick={() => load(true)}
            disabled={refreshing}
            title="Refresh history"
            className="rounded-md border border-[var(--border-default)] p-1.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors disabled:opacity-40"
          >
            <svg
              className={`w-3 h-3 ${refreshing ? "animate-spin" : ""}`}
              viewBox="0 0 24 24" fill="none" stroke="currentColor"
              strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
            >
              <polyline points="23 4 23 10 17 10"/>
              <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>
            </svg>
          </button>
        </div>
      </div>

      {/* Body */}
      {loading ? (
        <div className="px-4 py-8 text-center">
          <span className="spinner" />
          <p className="text-xs text-[var(--text-muted)] mt-2">Loading history…</p>
        </div>
      ) : entries.length === 0 ? (
        <div className="px-4 py-8 text-center space-y-1">
          <p className="text-sm text-[var(--text-muted)]">No past schedules yet</p>
          <p className="text-xs text-[var(--text-muted)]">
            Generate your first schedule — it will appear here with full timestamps
          </p>
        </div>
      ) : (
        <div className="divide-y divide-[var(--border-default)]">
          {entries.slice(0, 20).map((e) => {
            const { date, time, relative } = formatTimestamp(e.created_at);
            const taskCount = Array.isArray(e.schedule) ? e.schedule.length : 0;

            return (
              <div
                key={e.session_id}
                className="flex items-start justify-between gap-3 px-4 py-3 hover:bg-[var(--bg-hover)] transition-colors"
              >
                <div className="min-w-0 flex-1">
                  {/* Input text */}
                  <p className="text-sm text-[var(--text-secondary)] truncate">
                    {e.input_text}
                  </p>

                  {/* Meta row */}
                  <div className="flex items-center flex-wrap gap-x-2 gap-y-1 mt-1.5">
                    {/* Tasks badge */}
                    <span className="inline-flex items-center gap-1 text-[10px] text-[var(--text-muted)]">
                      <svg className="w-2.5 h-2.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/>
                        <line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/>
                        <line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>
                      </svg>
                      {taskCount} tasks
                    </span>

                    <span className="text-[10px] text-[var(--border-hover)]">·</span>

                    {/* Calendar date */}
                    <span className="inline-flex items-center gap-1 text-[10px] text-[var(--text-muted)]">
                      <svg className="w-2.5 h-2.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="3" y="4" width="18" height="18" rx="2"/>
                        <line x1="16" y1="2" x2="16" y2="6"/>
                        <line x1="8" y1="2" x2="8" y2="6"/>
                        <line x1="3" y1="10" x2="21" y2="10"/>
                      </svg>
                      {date}
                    </span>

                    <span className="text-[10px] text-[var(--border-hover)]">·</span>

                    {/* Clock time */}
                    <span className="inline-flex items-center gap-1 text-[10px] text-[var(--text-muted)]">
                      <svg className="w-2.5 h-2.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="12" cy="12" r="10"/>
                        <polyline points="12 6 12 12 16 14"/>
                      </svg>
                      {time}
                    </span>

                    <span className="text-[10px] text-[var(--border-hover)]">·</span>

                    {/* Relative time — coloured accent */}
                    <span className="text-[10px] text-[var(--accent)] font-medium">{relative}</span>
                  </div>
                </div>

                {/* Replay button */}
                {onReplay && (
                  <button
                    type="button"
                    onClick={() => onReplay(e.input_text)}
                    className="shrink-0 mt-0.5 rounded border border-[var(--border-default)] px-2.5 py-1 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
                  >
                    Replay
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
