import { useState, useRef, useEffect, useCallback } from "react";
import axios from "axios";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

type Message = {
  id: string;
  role: "user" | "assistant";
  text: string;
  intent?: string;
  followups?: string[];
  ts: Date;
};

type Props = {
  userId: string;
  sessionId?: string | null;
};

const INTENT_ICONS: Record<string, string> = {
  why_scheduled:  "🔍",
  burnout_status: "🧘",
  productivity:   "⚡",
  xp_badges:      "⭐",
  srs_review:     "📚",
  next_task:      "▶️",
  history_stats:  "📊",
  general_help:   "💡",
  smart_fallback: "🤔",
};

const WELCOME: Message = {
  id: "welcome",
  role: "assistant",
  intent: "general_help",
  text: "👋 **Hi! I'm your Schedule Assistant.**\n\nI read directly from your M3 memory, M6 learning model, and M7 gamification — **no external AI needed.** Just ask me anything about your schedule.",
  followups: [
    "Am I burning out?",
    "When am I most productive?",
    "How much XP do I have?",
    "What should I do right now?",
  ],
  ts: new Date(),
};

/** Renders markdown-lite: **bold**, newlines, bullet • */
function RenderMarkdown({ text }: { text: string }) {
  const paragraphs = text.split(/\n\n+/);
  return (
    <div className="space-y-2 text-sm leading-relaxed">
      {paragraphs.map((para, i) => {
        const lines = para.split("\n");
        return (
          <div key={i} className="space-y-0.5">
            {lines.map((line, j) => {
              const parts = line.split(/(\*\*[^*]+\*\*)/g);
              const rendered = parts.map((part, k) =>
                part.startsWith("**") && part.endsWith("**")
                  ? <strong key={k} className="font-semibold text-white">{part.slice(2, -2)}</strong>
                  : <span key={k}>{part}</span>
              );
              return (
                <div key={j} className={line.startsWith("•") || line.startsWith("  •") ? "pl-1" : ""}>
                  {rendered}
                </div>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

/** Follow-up suggestion chips */
function FollowupChips({ chips, onSelect }: { chips: string[]; onSelect: (t: string) => void }) {
  if (!chips?.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5 mt-2">
      {chips.map(chip => (
        <button
          key={chip}
          onClick={() => onSelect(chip)}
          className="text-[10px] rounded-full px-2.5 py-1 transition-all hover:scale-105 active:scale-95"
          style={{
            background: "rgba(99,102,241,0.12)",
            border: "1px solid rgba(99,102,241,0.28)",
            color: "#a5b4fc",
          }}
        >
          {chip}
        </button>
      ))}
    </div>
  );
}

export function ScheduleAssistant({ userId, sessionId }: Props) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([WELCOME]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    if (open) {
      setUnread(0);
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
      setTimeout(() => inputRef.current?.focus(), 150);
    }
  }, [messages, open]);

  const sendMessage = useCallback(async (text: string) => {
    if (!text.trim() || loading) return;
    const userMsg: Message = { id: Date.now() + "-u", role: "user", text: text.trim(), ts: new Date() };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    // Build conversation context (last 6 messages)
    const convHistory = messages.slice(-6).map(m => ({ role: m.role, text: m.text }));

    try {
      const { data } = await axios.post(`${API}/api/chat`, {
        message: text.trim(),
        user_id: userId,
        session_id: sessionId || null,
        conversation: convHistory,
      });
      const aMsg: Message = {
        id: Date.now() + "-a",
        role: "assistant",
        text: data.reply,
        intent: data.intent,
        followups: data.followups || [],
        ts: new Date(),
      };
      setMessages(prev => [...prev, aMsg]);
      if (!open) setUnread(u => u + 1);
    } catch {
      setMessages(prev => [...prev, {
        id: Date.now() + "-err",
        role: "assistant",
        text: "⚠️ Can't reach the backend. Is the server running on port 8000?",
        ts: new Date(),
      }]);
    } finally {
      setLoading(false);
    }
  }, [userId, sessionId, loading, messages, open]);

  const handleKey = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(input); }
  };

  const clearChat = () => setMessages([WELCOME]);

  return (
    <>
      {/* Floating trigger */}
      <button
        id="assistant-toggle"
        onClick={() => setOpen(v => !v)}
        title="Schedule Assistant"
        aria-label="Open Schedule Assistant"
        className="fixed bottom-6 right-6 z-50 flex items-center justify-center w-14 h-14 rounded-full transition-all duration-300 hover:scale-110 active:scale-95"
        style={{
          background: "linear-gradient(135deg, #6366f1, #8b5cf6)",
          boxShadow: "0 8px 32px rgba(99,102,241,0.55)",
        }}
      >
        {open ? (
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round">
            <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
          </svg>
        ) : (
          <>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
            </svg>
            {unread > 0 && (
              <span className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-red-500 text-white text-[9px] flex items-center justify-center font-bold">
                {unread}
              </span>
            )}
          </>
        )}
        {/* Online pulse */}
        {!open && (
          <span className="absolute top-1 right-1 w-3 h-3 rounded-full bg-green-400 border-2 border-[#0f172a] animate-pulse"/>
        )}
      </button>

      {/* Chat panel */}
      <div
        className="fixed bottom-24 right-6 z-50 flex flex-col overflow-hidden rounded-2xl border transition-all duration-300 origin-bottom-right"
        style={{
          width: "400px",
          height: open ? "580px" : "0px",
          opacity: open ? 1 : 0,
          pointerEvents: open ? "auto" : "none",
          background: "linear-gradient(160deg, #0d1117 0%, #1a1033 100%)",
          borderColor: "rgba(99,102,241,0.3)",
          boxShadow: "0 20px 70px rgba(0,0,0,0.7), 0 0 0 1px rgba(99,102,241,0.15)",
          transform: open ? "translateY(0) scale(1)" : "translateY(24px) scale(0.94)",
        }}
      >
        {/* Header */}
        <div className="flex items-center gap-3 px-4 py-3 border-b shrink-0"
          style={{ borderColor: "rgba(99,102,241,0.2)", background: "rgba(99,102,241,0.07)" }}>
          <div className="flex items-center justify-center w-8 h-8 rounded-full shrink-0"
            style={{ background: "linear-gradient(135deg, #6366f1, #8b5cf6)" }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round">
              <circle cx="12" cy="12" r="3"/>
              <path d="M12 2v3M12 19v3M4.22 4.22l2.12 2.12M17.66 17.66l2.12 2.12M2 12h3M19 12h3M4.22 19.78l2.12-2.12M17.66 6.34l2.12-2.12"/>
            </svg>
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-semibold text-white">Schedule Assistant</p>
            <p className="text-[10px] text-purple-300">M3 · M6 · M7 pipeline · No external AI</p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <div className="flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse"/>
              <span className="text-[10px] text-green-400">Live</span>
            </div>
            <button
              onClick={clearChat}
              title="Clear chat"
              className="w-6 h-6 flex items-center justify-center rounded opacity-40 hover:opacity-80 transition-opacity"
            >
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2" strokeLinecap="round">
                <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4h6v2"/>
              </svg>
            </button>
          </div>
        </div>

        {/* Messages */}
        <div
          className="flex-1 overflow-y-auto px-3 py-3 space-y-4"
          style={{ scrollbarWidth: "thin", scrollbarColor: "#312e81 transparent" }}
        >
          {messages.map(msg => (
            <div key={msg.id} className={`flex gap-2 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              {msg.role === "assistant" && (
                <div
                  className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 mt-0.5 text-xs"
                  style={{ background: "linear-gradient(135deg, #6366f1, #8b5cf6)" }}
                >
                  {INTENT_ICONS[msg.intent || "general_help"] || "🤖"}
                </div>
              )}

              <div className="flex flex-col max-w-[84%] gap-1">
                <div
                  className="rounded-2xl px-3 py-2.5"
                  style={msg.role === "user"
                    ? { background: "linear-gradient(135deg, #6366f1, #7c3aed)", color: "white", borderBottomRightRadius: "4px" }
                    : { background: "rgba(255,255,255,0.055)", border: "1px solid rgba(255,255,255,0.09)", color: "#e2e8f0", borderBottomLeftRadius: "4px" }
                  }
                >
                  {msg.role === "user"
                    ? <p className="text-sm">{msg.text}</p>
                    : <RenderMarkdown text={msg.text}/>
                  }
                  <p className="text-[9px] mt-1.5 opacity-35">
                    {msg.ts.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </p>
                </div>

                {/* Followup chips below assistant message */}
                {msg.role === "assistant" && msg.followups?.length ? (
                  <FollowupChips chips={msg.followups} onSelect={sendMessage}/>
                ) : null}
              </div>
            </div>
          ))}

          {/* Typing indicator */}
          {loading && (
            <div className="flex gap-2 justify-start">
              <div className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 text-xs"
                style={{ background: "linear-gradient(135deg, #6366f1, #8b5cf6)" }}>💭</div>
              <div className="rounded-2xl px-4 py-3 flex gap-1 items-center"
                style={{ background: "rgba(255,255,255,0.055)", borderBottomLeftRadius: "4px" }}>
                {[0,1,2].map(i => (
                  <span key={i} className="w-1.5 h-1.5 rounded-full bg-purple-400"
                    style={{ animation: "bounce 1.2s ease-in-out infinite", animationDelay: `${i*0.2}s` }}/>
                ))}
              </div>
            </div>
          )}
          <div ref={bottomRef}/>
        </div>

        {/* Input */}
        <div className="px-3 pb-3 pt-2 shrink-0 border-t" style={{ borderColor: "rgba(99,102,241,0.15)" }}>
          <div className="flex items-center gap-2 rounded-xl px-3 py-2"
            style={{ background: "rgba(255,255,255,0.05)", border: "1px solid rgba(99,102,241,0.28)" }}>
            <input
              ref={inputRef}
              id="assistant-input"
              type="text"
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="Ask about your schedule, burnout, XP…"
              disabled={loading}
              className="flex-1 bg-transparent text-sm text-white placeholder-[#475569] outline-none disabled:opacity-50"
            />
            <button
              onClick={() => sendMessage(input)}
              disabled={!input.trim() || loading}
              className="flex items-center justify-center w-7 h-7 rounded-lg transition-all disabled:opacity-25 hover:scale-110 active:scale-95"
              style={{ background: "linear-gradient(135deg, #6366f1, #7c3aed)" }}
            >
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round">
                <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
              </svg>
            </button>
          </div>
          <p className="text-[9px] text-center mt-1.5 text-[#334155]">
            Powered by your M3/M6/M7 pipeline · No external AI
          </p>
        </div>
      </div>

      <style>{`
        @keyframes bounce {
          0%, 60%, 100% { transform: translateY(0); }
          30% { transform: translateY(-6px); }
        }
      `}</style>
    </>
  );
}
