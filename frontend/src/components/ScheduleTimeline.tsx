import { useMemo, useState } from "react";
import { exportToICal } from "../lib/exportICal";

type Block = {
  task: string;
  start?: string;
  start_minutes?: number;
  duration?: number;
  priority?: number;
  type?: string;
  optional?: boolean;
};

type PlanStep = { label?: string; goal?: string; duration?: number };

type Props = {
  blocks: Block[];
  plan: PlanStep[];
  onEditBlock?: (index: number, updated: Block) => void;
  onDeleteBlock?: (index: number) => void;
};

const TYPE_LABELS: Record<string, string> = {
  study: "Study",
  exercise: "Exercise",
  break: "Break",
  sleep: "Sleep",
  general: "General",
};

const TYPE_COLORS: Record<string, string> = {
  study: "var(--accent)",
  exercise: "var(--amber)",
  break: "var(--green)",
  sleep: "var(--text-muted)",
  general: "#8b5cf6",
};

/* ── Analytics bar ────────────────────────────────────────────────── */
function AnalyticsBar({ blocks }: { blocks: Block[] }) {
  const stats = useMemo(() => {
    const totals: Record<string, number> = { study: 0, exercise: 0, break: 0, general: 0 };
    for (const b of blocks) {
      if (b.type === "sleep") continue;
      const t = b.type || "general";
      totals[t] = (totals[t] || 0) + (b.duration || 0);
    }
    const total = Object.values(totals).reduce((a, b) => a + b, 0);
    return { totals, total };
  }, [blocks]);

  if (stats.total === 0) return null;

  const segments = Object.entries(stats.totals)
    .filter(([, v]) => v > 0)
    .map(([type, mins]) => ({
      type,
      mins,
      pct: (mins / stats.total) * 100,
      color: TYPE_COLORS[type] || "#8b5cf6",
    }));

  return (
    <div className="px-4 py-3 border-t border-[var(--border-default)] bg-[var(--bg-elevated)]">
      <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)] mb-2">Time breakdown</p>
      {/* Stacked bar */}
      <div className="h-1.5 w-full rounded-full overflow-hidden flex mb-2">
        {segments.map(seg => (
          <div
            key={seg.type}
            style={{ width: `${seg.pct}%`, background: seg.color }}
          />
        ))}
      </div>
      {/* Legend */}
      <div className="flex flex-wrap gap-3">
        {segments.map(seg => (
          <div key={seg.type} className="flex items-center gap-1.5">
            <span className="h-1.5 w-1.5 rounded-full" style={{ background: seg.color }} />
            <span className="text-[10px] text-[var(--text-muted)]">
              {TYPE_LABELS[seg.type]} · {seg.mins}m ({seg.pct.toFixed(0)}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ── Sub-type label derivation ────────────────────────────────────── */
function getSubTypeTag(taskName: string): { label: string; color: string } | null {
  const low = taskName.toLowerCase();
  if (low.includes("lab") && low.includes("record")) return { label: "Lab Record", color: "#06b6d4" };
  if (low.includes("lab") && low.includes("report")) return { label: "Lab Report", color: "#06b6d4" };
  if (low.includes("project")) return { label: "Project", color: "#a78bfa" };
  if (/\bassignment\s+\d+/.test(low)) return null;
  if (low.includes("assignment")) return { label: "Assignment", color: "#4f6ef7" };
  if (low.includes("exam") || low.includes("revision")) return { label: "Exam", color: "#f43f5e" };
  if (low.includes("dip")) return { label: "DIP", color: "#f59e0b" };
  if (low.includes("coding") || low.includes("programming")) return { label: "Coding", color: "#22c55e" };
  if (low.includes("presentation") || low.includes("viva")) return { label: "Presentation", color: "#f59e0b" };
  if (low.includes("notes") || low.includes("lecture")) return { label: "Notes", color: "#64748b" };
  return null;
}

/* ── Inline edit form ────────────────────────────────────────────── */
function EditForm({
  block,
  onSave,
  onCancel,
}: {
  block: Block;
  onSave: (updated: Block) => void;
  onCancel: () => void;
}) {
  const [task, setTask] = useState(block.task);
  const [duration, setDuration] = useState(block.duration ?? 60);
  const [startTime, setStartTime] = useState(block.start ?? "08:00");
  const [type, setType] = useState(block.type ?? "general");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const [h, m] = startTime.split(":").map(Number);
    onSave({
      ...block,
      task: task.trim() || block.task,
      duration,
      start: startTime,
      start_minutes: h * 60 + m,
      type,
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      onClick={(e) => e.stopPropagation()}
      className="px-4 pb-3 pl-[4.5rem] space-y-2.5 animate-in fade-in"
    >
      <div className="grid grid-cols-2 gap-2">
        {/* Task name */}
        <div className="col-span-2">
          <label className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider mb-0.5 block">
            Task Name
          </label>
          <input
            type="text"
            value={task}
            onChange={(e) => setTask(e.target.value)}
            className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none transition-colors"
          />
        </div>
        {/* Start time */}
        <div>
          <label className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider mb-0.5 block">
            Start Time
          </label>
          <input
            type="time"
            value={startTime}
            onChange={(e) => setStartTime(e.target.value)}
            className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none transition-colors"
          />
        </div>
        {/* Duration */}
        <div>
          <label className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider mb-0.5 block">
            Duration (min)
          </label>
          <input
            type="number"
            min={5}
            max={480}
            step={5}
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
            className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none transition-colors"
          />
        </div>
        {/* Type */}
        <div>
          <label className="text-[10px] text-[var(--text-muted)] uppercase tracking-wider mb-0.5 block">
            Type
          </label>
          <select
            value={type}
            onChange={(e) => setType(e.target.value)}
            className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-sm text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none transition-colors"
          >
            {Object.entries(TYPE_LABELS).map(([k, v]) => (
              <option key={k} value={k}>{v}</option>
            ))}
          </select>
        </div>
      </div>
      <div className="flex items-center gap-2 pt-1">
        <button
          type="submit"
          className="rounded-md bg-[var(--accent)] px-3 py-1 text-xs font-medium text-white hover:bg-[var(--accent-hover)] transition-colors"
        >
          Save
        </button>
        <button
          type="button"
          onClick={(e) => { e.stopPropagation(); onCancel(); }}
          className="rounded-md border border-[var(--border-default)] px-3 py-1 text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

/* ── Main timeline ────────────────────────────────────────────────── */
export function ScheduleTimeline({ blocks, plan, onEditBlock, onDeleteBlock }: Props) {
  const [expandedTask, setExpandedTask] = useState<string | null>(null);
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  const [exported, setExported] = useState(false);

  const sorted = useMemo(() => {
    const withIndex = blocks.map((b, i) => ({ ...b, _origIndex: i }));
    return withIndex.sort((a, b) => (a.start_minutes ?? 0) - (b.start_minutes ?? 0));
  }, [blocks]);

  const matchingSubtasks = expandedTask
    ? plan.filter((p) => {
        const g = (p.goal || "").toLowerCase();
        const t = expandedTask.toLowerCase();
        return g.includes(t) || t.includes(g) ||
          (t.includes("lab") && g.includes("lab")) ||
          (t.includes("project") && g.includes("project")) ||
          (t.includes("dip") && g.includes("dip")) ||
          (t.includes("assignment") && g.includes("assignment")) ||
          (t.includes("coding") && g.includes("coding"));
      })
    : [];

  const handleExport = () => {
    exportToICal(blocks as Record<string, unknown>[]);
    setExported(true);
    setTimeout(() => setExported(false), 3000);
  };

  const totalStudyMins = blocks
    .filter(b => b.type === "study")
    .reduce((s, b) => s + (b.duration || 0), 0);

  const isEditable = !!(onEditBlock || onDeleteBlock);

  return (
    <div
      id="schedule-timeline"
      className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] overflow-hidden"
    >
      {/* Header */}
      <div className="px-4 py-3 border-b border-[var(--border-default)] flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium text-[var(--text-primary)]">
            Generated Schedule
          </h3>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            {sorted.filter(b => b.type !== "sleep").length} blocks
            {totalStudyMins > 0 && ` · ${(totalStudyMins / 60).toFixed(1)}h study`}
            {isEditable ? " · Click the pencil icon to edit a task" : " · Click a task to see its STRIPS subtasks"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {/* Export button */}
          <button
            type="button"
            onClick={handleExport}
            title="Export to Google Calendar / Apple Calendar"
            className="flex items-center gap-1.5 rounded-lg border border-[var(--border-default)] px-3 py-1.5 text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)] transition-colors"
          >
            {exported ? "✓ Exported" : "↓ .ics"}
          </button>
        </div>
      </div>

      {/* Blocks */}
      <div className="divide-y divide-[var(--border-default)]">
        {sorted.map((b, i) => {
          const origIdx = (b as any)._origIndex as number;
          const type = b.type || "general";
          const color = TYPE_COLORS[type] || TYPE_COLORS.general;
          const isExpanded = expandedTask === b.task && editingIndex === null;
          const isEditing = editingIndex === origIdx;
          const dur = b.duration ?? 0;
          const subTag = getSubTypeTag(b.task);

          return (
            <div key={`${b.task}-${i}`}>
              <div className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-[var(--bg-hover)] transition-colors">
                {/* Time */}
                <span className="text-xs font-mono text-[var(--text-muted)] w-12 shrink-0">
                  {b.start || "–"}
                </span>

                {/* Color bar */}
                <span
                  className="w-0.5 h-8 rounded-full shrink-0"
                  style={{ backgroundColor: color }}
                />

                {/* Task info */}
                <button
                  type="button"
                  onClick={() => {
                    if (editingIndex !== null) return;
                    setExpandedTask(isExpanded ? null : b.task);
                  }}
                  className="flex-1 min-w-0 text-left"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-[var(--text-primary)] truncate">
                      {b.task}
                    </span>
                    {subTag && (
                      <span
                        className="shrink-0 text-[10px] rounded px-1.5 py-px leading-none font-medium"
                        style={{ color: subTag.color, background: subTag.color + "18", border: `1px solid ${subTag.color}44` }}
                      >
                        {subTag.label}
                      </span>
                    )}
                    {b.optional && (
                      <span className="text-[10px] text-[var(--amber)] border border-[var(--amber)] rounded px-1 py-px leading-none">
                        optional
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-xs text-[var(--text-muted)]">
                      {dur > 0 ? `${dur} min` : "–"}
                    </span>
                    <span className="text-[10px] text-[var(--text-muted)]">·</span>
                    <span className="text-xs" style={{ color }}>
                      {TYPE_LABELS[type] || type}
                    </span>
                    {b.priority && (
                      <>
                        <span className="text-[10px] text-[var(--text-muted)]">·</span>
                        <span className="text-xs text-[var(--text-muted)]">
                          P{b.priority}
                        </span>
                      </>
                    )}
                  </div>
                </button>

                {/* Edit / Delete buttons */}
                {isEditable && type !== "sleep" && (
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditingIndex(isEditing ? null : origIdx);
                        setExpandedTask(null);
                      }}
                      className="rounded p-1.5 text-[var(--text-muted)] hover:text-[var(--accent)] hover:bg-[var(--bg-elevated)] transition-colors"
                      title="Edit task"
                    >
                      {isEditing ? (
                        <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                      ) : (
                        <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
                      )}
                    </button>
                    {onDeleteBlock && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteBlock(origIdx);
                        }}
                        className="rounded p-1.5 text-[var(--text-muted)] hover:text-[var(--red)] hover:bg-[var(--bg-elevated)] transition-colors"
                        title="Remove task"
                      >
                        <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                      </button>
                    )}
                  </div>
                )}

                {/* Expand arrow (when not editable) */}
                {!isEditable && (
                  <button
                    type="button"
                    onClick={() => setExpandedTask(isExpanded ? null : b.task)}
                    className="text-xs text-[var(--text-muted)] shrink-0"
                  >
                    {isExpanded ? "▾" : "›"}
                  </button>
                )}
              </div>

              {/* Edit form */}
              {isEditing && onEditBlock && (
                <EditForm
                  block={b}
                  onSave={(updated) => {
                    onEditBlock(origIdx, updated);
                    setEditingIndex(null);
                  }}
                  onCancel={() => setEditingIndex(null)}
                />
              )}

              {/* STRIPS Subtask detail */}
              {isExpanded && matchingSubtasks.length > 0 && (
                <div className="px-4 pb-3 pl-[4.5rem]">
                  <p className="text-[11px] text-[var(--text-muted)] mb-1.5">
                    STRIPS Subtask Decomposition
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {matchingSubtasks.map((s, j) => (
                      <span
                        key={j}
                        className="inline-flex items-center gap-1 rounded border border-[var(--border-default)] bg-[var(--bg-elevated)] px-2 py-1 text-xs text-[var(--text-secondary)]"
                      >
                        <span className="text-[10px] text-[var(--text-muted)]">{j + 1}.</span>
                        {s.label}
                        {s.duration && (
                          <span className="text-[10px] text-[var(--text-muted)]">
                            {s.duration}m
                          </span>
                        )}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {isExpanded && matchingSubtasks.length === 0 && (
                <div className="px-4 pb-3 pl-[4.5rem]">
                  <p className="text-xs text-[var(--text-muted)]">No subtask decomposition for this task.</p>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Analytics bar */}
      <AnalyticsBar blocks={blocks} />

      {/* Full plan summary */}
      {plan.length > 0 && (
        <div className="px-4 py-3 border-t border-[var(--border-default)]">
          <p className="text-xs text-[var(--text-muted)]">
            <span className="font-medium">Full plan:</span>{" "}
            {plan.map((p) => p.label).filter(Boolean).join(" → ")}
          </p>
        </div>
      )}
    </div>
  );
}
