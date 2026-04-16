import { useMemo, useState } from "react";

type LogEntry = {
  state?: { remaining: string[]; scheduled_len: number; time_mins: number; energy: number };
  g?: number;
  h?: number;
  f?: number;
  expand_chosen?: string;
};

type Props = { log: LogEntry[] };

/* ── Colour helpers ──────────────────────────────────────────────────────── */
const TYPE_COLORS: Record<string, string> = {
  study: "#4f6ef7",
  exercise: "#f59e0b",
  break: "#22c55e",
  general: "#8b5cf6",
  sleep: "#64748b",
};

function typeColor(name: string) {
  const l = name.toLowerCase();
  if (l.includes("assignment") || l.includes("lab") || l.includes("project") || l.includes("exam") || l.includes("record") || l.includes("dip") || l.includes("revision")) return TYPE_COLORS.study;
  if (l.includes("gym") || l.includes("workout") || l.includes("run") || l.includes("yoga") || l.includes("exercise")) return TYPE_COLORS.exercise;
  if (l.includes("break") || l.includes("rest")) return TYPE_COLORS.break;
  if (l.includes("sleep")) return TYPE_COLORS.sleep;
  return TYPE_COLORS.general;
}

/* ── Build graph data from A* log ─────────────────────────────────────────── */
type Node = { id: string; label: string; depth: number; g: number; h: number; f: number; isVisit: boolean; x: number; y: number };
type Edge = { from: string; to: string; label: string; color: string; isOptimal: boolean };

function buildGraph(log: LogEntry[]): { nodes: Node[]; edges: Edge[]; optimalPath: string[] } {
  const nodes: Map<string, Node> = new Map();
  const edges: Edge[] = [];

  // Track parent-child relationships during A* expansion
  // The A* log alternates between visit-state entries and expand entries
  let lastVisitId: string | null = null;
  let lastVisitDepth = 0;
  const stateStack: string[] = []; // track visited states for edge building

  let counter = 0;

  for (const entry of log) {
    if (entry.state !== undefined) {
      // This is a "visit" entry
      const remaining = entry.state.remaining || [];
      const depth = entry.state.scheduled_len ?? 0;
      const id = `state_${depth}_${remaining.join("_").slice(0, 30)}_${counter++}`;

      if (!nodes.has(id)) {
        nodes.set(id, {
          id,
          label: remaining.length === 0 ? "GOAL ✓" : `rem: ${remaining.length}`,
          depth,
          g: entry.g ?? 0,
          h: entry.h ?? 0,
          f: entry.f ?? 0,
          isVisit: true,
          x: 0,
          y: 0,
        });
      }
      lastVisitId = id;
      lastVisitDepth = depth;
      stateStack[depth] = id;
    } else if (entry.expand_chosen !== undefined) {
      // This is an "expand" entry — creates an edge from parent to child
      const taskName = entry.expand_chosen;
      const parentId = stateStack[lastVisitDepth] ?? lastVisitId;
      const childId = `expand_${taskName}_${counter++}`;

      if (!nodes.has(childId)) {
        nodes.set(childId, {
          id: childId,
          label: taskName,
          depth: lastVisitDepth + 1,
          g: entry.g ?? 0,
          h: entry.h ?? 0,
          f: entry.f ?? 0,
          isVisit: false,
          x: 0,
          y: 0,
        });
      }

      if (parentId) {
        edges.push({
          from: parentId,
          to: childId,
          label: `f=${(entry.f ?? 0).toFixed(1)}`,
          color: typeColor(taskName),
          isOptimal: false,
        });
      }
    }
  }

  // Lay out nodes: group by depth, space evenly
  const byDepth = new Map<number, Node[]>();
  for (const node of nodes.values()) {
    if (!byDepth.has(node.depth)) byDepth.set(node.depth, []);
    byDepth.get(node.depth)!.push(node);
  }

  const nodeW = 130;
  const nodeH = 52;
  const hGap = 40;
  const vGap = 80;

  let maxX = 0;
  for (const [depth, group] of byDepth.entries()) {
    const totalW = group.length * (nodeW + hGap) - hGap;
    group.forEach((n, i) => {
      n.x = i * (nodeW + hGap);
      n.y = depth * (nodeH + vGap);
    });
    maxX = Math.max(maxX, totalW);
  }

  // Identify optimal path (lowest-f expand chain)
  const optimalPath: string[] = [];
  const expandNodes = [...nodes.values()].filter(n => !n.isVisit).sort((a, b) => a.depth - b.depth);
  if (expandNodes.length > 0) {
    let minFByDepth = new Map<number, Node>();
    for (const n of expandNodes) {
      if (!minFByDepth.has(n.depth) || n.f < minFByDepth.get(n.depth)!.f) {
        minFByDepth.set(n.depth, n);
      }
    }
    for (const n of minFByDepth.values()) optimalPath.push(n.id);
  }

  // Mark optimal edges
  for (const edge of edges) {
    edge.isOptimal = optimalPath.includes(edge.to);
  }

  return { nodes: [...nodes.values()], edges, optimalPath };
}

/* ── SVG Graph Component ─────────────────────────────────────────────────── */
function AStarGraph({ log }: { log: LogEntry[] }) {
  const { nodes, edges, optimalPath } = useMemo(() => buildGraph(log), [log]);

  if (nodes.length === 0) return null;

  const PAD = 24;
  const nodeW = 130;
  const nodeH = 52;

  const maxX = Math.max(...nodes.map(n => n.x)) + nodeW + PAD * 2;
  const maxY = Math.max(...nodes.map(n => n.y)) + nodeH + PAD * 2;

  return (
    <div className="overflow-x-auto">
      <svg
        width={maxX + PAD}
        height={maxY + PAD}
        viewBox={`0 0 ${maxX + PAD} ${maxY + PAD}`}
        style={{ fontFamily: "Inter, sans-serif", minWidth: 400 }}
      >
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill="#334155" />
          </marker>
          <marker id="arrow-opt" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill="#f59e0b" />
          </marker>
        </defs>

        {/* Edges */}
        {edges.map((edge, i) => {
          const from = nodes.find(n => n.id === edge.from);
          const to = nodes.find(n => n.id === edge.to);
          if (!from || !to) return null;
          const x1 = from.x + PAD + nodeW / 2;
          const y1 = from.y + PAD + nodeH;
          const x2 = to.x + PAD + nodeW / 2;
          const y2 = to.y + PAD;
          const midX = (x1 + x2) / 2;
          const midY = (y1 + y2) / 2;
          const isOpt = edge.isOptimal;
          return (
            <g key={i}>
              <path
                d={`M ${x1} ${y1} Q ${midX} ${midY} ${x2} ${y2}`}
                fill="none"
                stroke={isOpt ? "#f59e0b" : "#1e293b"}
                strokeWidth={isOpt ? 2 : 1}
                strokeDasharray={isOpt ? "" : "4 3"}
                markerEnd={isOpt ? "url(#arrow-opt)" : "url(#arrow)"}
              />
              <text
                x={midX}
                y={midY - 4}
                textAnchor="middle"
                fontSize="9"
                fill={isOpt ? "#f59e0b" : "#475569"}
              >
                {edge.label}
              </text>
            </g>
          );
        })}

        {/* Nodes */}
        {nodes.map((node) => {
          const x = node.x + PAD;
          const y = node.y + PAD;
          const isOpt = optimalPath.includes(node.id);
          const nodeColor = node.isVisit ? "#0f172a" : typeColor(node.label);
          const borderColor = isOpt ? "#f59e0b" : node.isVisit ? "#1e293b" : nodeColor + "66";

          return (
            <g key={node.id}>
              <rect
                x={x}
                y={y}
                width={nodeW}
                height={nodeH}
                rx={8}
                fill={node.isVisit ? "#0f172a" : "#111827"}
                stroke={borderColor}
                strokeWidth={isOpt ? 2 : 1}
              />

              {/* Task color bar on left */}
              {!node.isVisit && (
                <rect x={x} y={y + 8} width={3} height={nodeH - 16} rx={2} fill={nodeColor} />
              )}

              {/* Label */}
              <text
                x={x + (node.isVisit ? nodeW / 2 : nodeW / 2 + 2)}
                y={y + 18}
                textAnchor="middle"
                fontSize="11"
                fontWeight="600"
                fill={node.isVisit ? "#64748b" : "#e2e8f0"}
              >
                {node.label.length > 14 ? node.label.slice(0, 13) + "…" : node.label}
              </text>

              {/* g / h / f values */}
              <text x={x + 10} y={y + 36} fontSize="9" fill="#475569">
                g={node.g.toFixed(1)}
              </text>
              <text x={x + nodeW / 2} y={y + 36} textAnchor="middle" fontSize="9" fill="#475569">
                h={node.h.toFixed(1)}
              </text>
              <text x={x + nodeW - 10} y={y + 36} textAnchor="end" fontSize="9" fill={isOpt ? "#f59e0b" : "#64748b"} fontWeight={isOpt ? "600" : "400"}>
                f={node.f.toFixed(1)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

/* ── Table view (existing) ───────────────────────────────────────────────── */
function AStarTable({ log }: { log: LogEntry[] }) {
  const rows = log.map((entry, i) => {
    if (entry.expand_chosen !== undefined) {
      return {
        idx: i + 1,
        type: "expand",
        g: entry.g?.toFixed(1) ?? "–",
        h: entry.h?.toFixed(1) ?? "–",
        f: entry.f?.toFixed(1) ?? "–",
        detail: `→ ${entry.expand_chosen}`,
        color: typeColor(entry.expand_chosen),
      };
    }
    return {
      idx: i + 1,
      type: "visit",
      g: entry.g?.toFixed(1) ?? "–",
      h: entry.h?.toFixed(1) ?? "–",
      f: entry.f?.toFixed(1) ?? "–",
      detail: `remaining: ${entry.state?.remaining?.length ?? "?"}`,
      color: "#4f6ef7",
    };
  });

  return (
    <div className="overflow-x-auto">
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "12px" }}>
        <thead>
          <tr>
            {["#", "Type", "g(n)", "h(n)", "f(n)", "Detail"].map(col => (
              <th key={col} style={{ textAlign: col === "#" || col === "Type" ? "left" : "center", padding: "6px 8px", borderBottom: "1px solid var(--border-default)", color: "var(--text-muted)", fontWeight: 500 }}>
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.idx} style={{ borderBottom: "1px solid var(--border-default)" }}>
              <td style={{ padding: "5px 8px", color: "var(--text-muted)" }}>{row.idx}</td>
              <td style={{ padding: "5px 8px" }}>
                <span style={{ color: row.color, fontWeight: 500 }}>{row.type}</span>
              </td>
              <td style={{ padding: "5px 8px", textAlign: "center", color: "var(--text-secondary)" }}>{row.g}</td>
              <td style={{ padding: "5px 8px", textAlign: "center", color: "var(--text-secondary)" }}>{row.h}</td>
              <td style={{ padding: "5px 8px", textAlign: "center", fontWeight: 600, color: "var(--text-primary)" }}>{row.f}</td>
              <td style={{ padding: "5px 8px", color: "var(--text-secondary)", fontStyle: row.type === "expand" ? "normal" : "italic" }}>{row.detail}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ── Main export ─────────────────────────────────────────────────────────── */
type ViewMode = "graph" | "table";

export function AStarViewer({ log }: Props) {
  const [open, setOpen] = useState(false);
  const [view, setView] = useState<ViewMode>("graph");

  if (!log || log.length === 0) return null;

  const visits = log.filter(e => e.state !== undefined).length;
  const expands = log.filter(e => e.expand_chosen !== undefined).length;
  const finalF = [...log].reverse().find(e => e.f !== undefined)?.f ?? 0;

  return (
    <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[var(--border-default)]">
        <div>
          <h3 className="text-sm font-medium text-[var(--text-primary)]">A* Search Trace</h3>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            {visits} states explored · {expands} expansions — Informed Search
          </p>
        </div>
        <div className="flex items-center gap-2">
          {/* View toggle */}
          {open && (
            <div className="inline-flex rounded-lg border border-[var(--border-default)] overflow-hidden text-xs">
              {(["graph", "table"] as ViewMode[]).map(v => (
                <button
                  key={v}
                  type="button"
                  onClick={() => setView(v)}
                  className="px-3 py-1.5 capitalize transition-colors"
                  style={{
                    background: view === v ? "var(--bg-elevated)" : "transparent",
                    color: view === v ? "var(--text-primary)" : "var(--text-muted)",
                    fontWeight: view === v ? 600 : 400,
                  }}
                >
                  {v === "graph" ? "⬡ Graph" : "≡ Table"}
                </button>
              ))}
            </div>
          )}
          <button
            type="button"
            onClick={() => setOpen(o => !o)}
            className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors"
          >
            {open ? "Hide" : "Show"}
          </button>
        </div>
      </div>

      {/* Stats row */}
      {!open && (
        <div className="grid grid-cols-3 divide-x divide-[var(--border-default)]">
          {[
            { value: visits, label: "States" },
            { value: expands, label: "Expansions" },
            { value: finalF.toFixed(1), label: "Final F(n)" },
          ].map(({ value, label }) => (
            <div key={label} className="py-3 text-center">
              <p className="text-xl font-semibold text-[var(--text-primary)]">{value}</p>
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)] mt-0.5">{label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Content */}
      {open && (
        <div className="p-4">
          {/* Legend */}
          <div className="flex flex-wrap gap-3 mb-4 text-[10px] text-[var(--text-muted)]">
            <span className="flex items-center gap-1.5">
              <span style={{ display: "inline-block", width: 18, height: 2, background: "#f59e0b" }} />
              Optimal path (lowest f)
            </span>
            <span className="flex items-center gap-1.5">
              <span style={{ display: "inline-block", width: 18, height: 1, borderTop: "1px dashed #334155" }} />
              Explored alternative
            </span>
            {Object.entries(TYPE_COLORS).slice(0, 3).map(([type, color]) => (
              <span key={type} className="flex items-center gap-1.5">
                <span style={{ display: "inline-block", width: 8, height: 8, borderRadius: 2, background: color }} />
                {type}
              </span>
            ))}
          </div>

          {view === "graph" ? (
            <AStarGraph log={log} />
          ) : (
            <AStarTable log={log} />
          )}
        </div>
      )}
    </div>
  );
}
