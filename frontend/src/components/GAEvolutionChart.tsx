import { useMemo } from "react";

type LogEntry = {
  generation: number;
  best: number;
  avg: number;
  best_order?: string[];
};

type Props = {
  log: LogEntry[];
  summary?: {
    generations_run?: number;
    initial_fitness?: number;
    final_fitness?: number;
    improvement?: number;
    converged_early?: boolean;
  };
};

const W = 520;
const H = 160;
const PAD = { top: 16, right: 20, bottom: 32, left: 44 };
const CHART_W = W - PAD.left - PAD.right;
const CHART_H = H - PAD.top - PAD.bottom;

function scaleX(gen: number, maxGen: number) {
  return PAD.left + (gen / Math.max(maxGen, 1)) * CHART_W;
}

function scaleY(val: number, minV: number, maxV: number) {
  const range = maxV - minV || 1;
  return PAD.top + CHART_H - ((val - minV) / range) * CHART_H;
}

function polyline(points: Array<[number, number]>) {
  return points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
}

export function GAEvolutionChart({ log, summary }: Props) {
  const { bestPts, avgPts, minV, maxV } = useMemo(() => {
    if (!log?.length) return { bestPts: [], avgPts: [], minV: 0, maxV: 1 };
    const maxGen = log[log.length - 1].generation;
    const allVals = log.flatMap(e => [e.best, e.avg]);
    const minV = Math.min(...allVals) - 1;
    const maxV = Math.max(...allVals) + 1;
    const bestPts: Array<[number, number]> = log.map(e => [
      scaleX(e.generation, maxGen),
      scaleY(e.best, minV, maxV),
    ]);
    const avgPts: Array<[number, number]> = log.map(e => [
      scaleX(e.generation, maxGen),
      scaleY(e.avg, minV, maxV),
    ]);
    return { bestPts, avgPts, minV, maxV, maxGen };
  }, [log]);

  if (!log?.length) return null;

  const maxGen = log[log.length - 1].generation;
  const finalBest = log[log.length - 1].best;
  const initialBest = log[0].best;

  // Y axis ticks (3 ticks)
  const yTicks = [minV, (minV + maxV) / 2, maxV].map(v => ({
    val: v,
    y: scaleY(v, minV, maxV),
  }));

  // X axis ticks
  const xTicks = [0, Math.floor(maxGen / 2), maxGen];

  return (
    <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)] overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[var(--border-default)]">
        <div>
          <h3 className="text-sm font-medium text-[var(--text-primary)]">
            GA Fitness Evolution
          </h3>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            {maxGen} generations · Evolutionary Computing
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="flex items-center gap-1.5 text-[var(--text-muted)]">
            <span className="inline-block w-4 h-0.5 bg-[#f59e0b]" />
            Best
          </span>
          <span className="flex items-center gap-1.5 text-[var(--text-muted)]">
            <span className="inline-block w-4 h-0.5 border-t border-dashed border-[#4f6ef7]" />
            Avg
          </span>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 divide-x divide-[var(--border-default)] border-b border-[var(--border-default)]">
        {[
          { label: "Initial Fitness", value: initialBest.toFixed(1) },
          { label: "Final Fitness", value: finalBest.toFixed(1) },
          {
            label: summary?.converged_early ? "Converged" : "Completed",
            value: `+${(finalBest - initialBest).toFixed(1)}`,
          },
        ].map(({ label, value }) => (
          <div key={label} className="py-2.5 text-center">
            <p className="text-sm font-semibold text-[var(--text-primary)]">{value}</p>
            <p className="text-[10px] text-[var(--text-muted)] mt-0.5">{label}</p>
          </div>
        ))}
      </div>

      {/* SVG Chart */}
      <div className="px-2 py-3 overflow-x-auto">
        <svg
          width={W}
          height={H}
          viewBox={`0 0 ${W} ${H}`}
          style={{ fontFamily: "Inter, monospace", display: "block", margin: "0 auto" }}
        >
          {/* Grid lines */}
          {yTicks.map(({ y, val }, i) => (
            <g key={i}>
              <line
                x1={PAD.left}
                y1={y}
                x2={W - PAD.right}
                y2={y}
                stroke="#1e293b"
                strokeWidth={1}
              />
              <text
                x={PAD.left - 6}
                y={y + 4}
                textAnchor="end"
                fontSize="9"
                fill="#475569"
              >
                {val.toFixed(0)}
              </text>
            </g>
          ))}

          {/* X axis ticks */}
          {xTicks.map(gen => (
            <text
              key={gen}
              x={scaleX(gen, maxGen)}
              y={H - PAD.bottom + 14}
              textAnchor="middle"
              fontSize="9"
              fill="#475569"
            >
              {gen}
            </text>
          ))}

          {/* Avg line (dashed blue) */}
          {avgPts.length > 1 && (
            <polyline
              points={polyline(avgPts)}
              fill="none"
              stroke="#4f6ef7"
              strokeWidth={1.5}
              strokeDasharray="4 3"
              strokeOpacity={0.5}
            />
          )}

          {/* Best line (solid gold) */}
          {bestPts.length > 1 && (
            <>
              {/* Area fill */}
              <polygon
                points={[
                  ...bestPts,
                  [bestPts[bestPts.length - 1][0], H - PAD.bottom],
                  [bestPts[0][0], H - PAD.bottom],
                ]
                  .map(([x, y]) => `${x},${y}`)
                  .join(" ")}
                fill="#f59e0b"
                fillOpacity={0.08}
              />
              <polyline
                points={polyline(bestPts)}
                fill="none"
                stroke="#f59e0b"
                strokeWidth={2}
              />
            </>
          )}

          {/* Final point dot */}
          {bestPts.length > 0 && (
            <circle
              cx={bestPts[bestPts.length - 1][0]}
              cy={bestPts[bestPts.length - 1][1]}
              r={3.5}
              fill="#f59e0b"
            />
          )}

          {/* Axes */}
          <line x1={PAD.left} y1={PAD.top} x2={PAD.left} y2={H - PAD.bottom + 4} stroke="#1e293b" strokeWidth={1} />
          <line x1={PAD.left} y1={H - PAD.bottom} x2={W - PAD.right} y2={H - PAD.bottom} stroke="#1e293b" strokeWidth={1} />

          {/* Axis labels */}
          <text x={W / 2} y={H - 2} textAnchor="middle" fontSize="9" fill="#334155">
            Generation
          </text>
          <text
            x={10}
            y={H / 2}
            textAnchor="middle"
            fontSize="9"
            fill="#334155"
            transform={`rotate(-90, 10, ${H / 2})`}
          >
            Fitness
          </text>
        </svg>
      </div>

      {/* Best ordering at final generation */}
      {log[log.length - 1]?.best_order && (
        <div className="px-4 pb-3">
          <p className="text-[10px] text-[var(--text-muted)] mb-1">Optimal task ordering found by GA:</p>
          <div className="flex flex-wrap gap-1">
            {log[log.length - 1].best_order!.map((name, i) => {
              // Clean raw NLP fragments: trim punctuation, capitalise, truncate
              const clean = name
                .replace(/^[\s,;.!?]+|[\s,;.!?]+$/g, "")
                .replace(/^(i am|i'm|i have|i need to|just|and)\s+/i, "")
                .split(" ")
                .slice(0, 4)
                .join(" ")
                .replace(/^\w/, c => c.toUpperCase());
              return (
                <span
                  key={i}
                  className="text-[10px] bg-[var(--bg-elevated)] border border-[var(--border-default)] rounded px-1.5 py-0.5 text-[var(--text-secondary)]"
                  title={name}
                >
                  {i + 1}. {clean || name.slice(0, 20)}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
