import { useState } from "react";

type Props = {
  lines: string[];
  decisions: Array<Record<string, unknown>>;
};

function moduleTag(line: string): string | null {
  const match = line.match(/^(M[1-6]\s?\w*)/);
  return match ? match[1].trim() : null;
}

export function AIExplanation({ lines, decisions }: Props) {
  const [showRules, setShowRules] = useState(false);

  return (
    <div
      id="ai-explanation"
      className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)]"
    >
      <div className="px-4 py-3 border-b border-[var(--border-default)]">
        <h3 className="text-sm font-medium text-[var(--text-primary)]">
          Decision Trace
        </h3>
        <p className="text-xs text-[var(--text-muted)] mt-0.5">
          Why each module made its decision
        </p>
      </div>

      <div className="divide-y divide-[var(--border-default)]">
        {lines.map((line, i) => {
          const tag = moduleTag(line);
          return (
            <div
              key={i}
              className="flex items-start gap-2.5 px-4 py-2.5"
            >
              {tag && (
                <span className="shrink-0 mt-px rounded bg-[var(--accent-muted)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--accent)] font-mono">
                  {tag}
                </span>
              )}
              <span className="text-xs text-[var(--text-secondary)] leading-relaxed">
                {tag ? line.slice(line.indexOf(":") + 1).trim() : line}
              </span>
            </div>
          );
        })}
      </div>

      {/* Experta Rules */}
      {decisions.length > 0 && (
        <div className="border-t border-[var(--border-default)]">
          <button
            type="button"
            onClick={() => setShowRules(!showRules)}
            className="w-full flex items-center justify-between px-4 py-2.5 hover:bg-[var(--bg-hover)] transition-colors"
          >
            <span className="text-xs font-medium text-[var(--text-secondary)]">
              Rule Decisions ({decisions.length})
            </span>
            <span className="text-xs text-[var(--text-muted)]">
              {showRules ? "Hide" : "Show"}
            </span>
          </button>

          {showRules && (
            <div className="px-4 pb-3 space-y-1.5">
              {decisions.map((d, i) => (
                <div
                  key={i}
                  className="flex items-start gap-2 rounded border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2"
                >
                  <code className="text-xs font-mono text-[var(--amber)] shrink-0">
                    {String(d.action)}
                  </code>
                  {d.target ? (
                    <span className="text-xs text-[var(--text-muted)]">
                      → {String(d.target)}
                    </span>
                  ) : null}
                  {d.reason ? (
                    <span className="text-xs text-[var(--text-muted)] ml-auto text-right">
                      {String(d.reason)}
                    </span>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
