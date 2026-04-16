import { useState } from "react";
import { submitFeedback } from "../api/client";

type Block = {
  task: string;
  type?: string;
  optional?: boolean;
};

type Props = {
  sessionId: string;
  blocks: Block[];
};

type FeedbackState = Record<string, "completed" | "skipped" | "rescheduled">;

export function FeedbackPanel({ sessionId, blocks }: Props) {
  const [feedback, setFeedback] = useState<FeedbackState>({});
  const [sending, setSending] = useState<string | null>(null);

  const tasks = blocks.filter((b) => b.type !== "sleep");
  if (tasks.length === 0) return null;

  const submit = async (
    task: string,
    outcome: "completed" | "skipped" | "rescheduled"
  ) => {
    setSending(task);
    try {
      await submitFeedback(sessionId, task, outcome);
      setFeedback((prev) => ({ ...prev, [task]: outcome }));
    } catch {
      /* noop */
    } finally {
      setSending(null);
    }
  };

  const doneCount = Object.keys(feedback).length;

  return (
    <div className="rounded-lg border border-[var(--border-default)] bg-[var(--bg-card)]">
      <div className="px-4 py-3 border-b border-[var(--border-default)]">
        <h3 className="text-sm font-medium text-[var(--text-primary)]">
          Track Completion
        </h3>
        <p className="text-xs text-[var(--text-muted)] mt-0.5">
          Mark tasks to train the learning module (10+ entries activates RandomForest)
        </p>
      </div>

      <div className="divide-y divide-[var(--border-default)]">
        {tasks.map((b) => {
          const status = feedback[b.task];
          const isLoading = sending === b.task;

          return (
            <div
              key={b.task}
              className="flex items-center justify-between px-4 py-2.5"
            >
              <div className="flex items-center gap-2 min-w-0">
                {status ? (
                  <span
                    className="inline-block h-1.5 w-1.5 rounded-full shrink-0"
                    style={{
                      backgroundColor:
                        status === "completed"
                          ? "var(--green)"
                          : status === "skipped"
                            ? "var(--red)"
                            : "var(--amber)",
                    }}
                  />
                ) : (
                  <span className="inline-block h-1.5 w-1.5 rounded-full shrink-0 bg-[var(--border-hover)]" />
                )}
                <span
                  className={`text-sm truncate ${
                    status
                      ? "text-[var(--text-muted)] line-through"
                      : "text-[var(--text-primary)]"
                  }`}
                >
                  {b.task}
                </span>
                {status && (
                  <span className="text-[10px] text-[var(--text-muted)] capitalize">{status}</span>
                )}
              </div>

              {!status && (
                <div className="flex gap-1 shrink-0">
                  {(
                    [
                      ["completed", "Done", "var(--green)"],
                      ["skipped", "Skip", "var(--red)"],
                      ["rescheduled", "Later", "var(--amber)"],
                    ] as const
                  ).map(([outcome, label, color]) => (
                    <button
                      key={outcome}
                      type="button"
                      disabled={isLoading}
                      onClick={() => submit(b.task, outcome)}
                      className="rounded border border-[var(--border-default)] px-2 py-1 text-[10px] font-medium hover:bg-[var(--bg-hover)] disabled:opacity-40 transition-colors"
                      style={{ color }}
                    >
                      {isLoading ? "…" : label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {doneCount > 0 && (
        <div className="px-4 py-2 border-t border-[var(--border-default)]">
          <p className="text-xs text-[var(--text-muted)]">
            {doneCount} of {tasks.length} tasks tracked
          </p>
        </div>
      )}
    </div>
  );
}
