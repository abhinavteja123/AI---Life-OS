/**
 * Generates an .ics (iCalendar) file for the schedule and triggers download.
 * Compatible with Google Calendar, Apple Calendar, Outlook.
 */
export function exportToICal(
  blocks: Array<Record<string, unknown>>,
  title: string = "AI Life OS Schedule"
) {
  const today = new Date();
  const dateStr = today.toISOString().split("T")[0].replace(/-/g, "");
  const uid_base = `ailifeos-${Date.now()}`;

  const pad2 = (n: number) => String(n).padStart(2, "0");

  const events = blocks
    .filter(b => b.task !== "sleep" && b.start_minutes !== undefined)
    .map((block, i) => {
      const startMins = Number(block.start_minutes ?? 0);
      const durMins = Number(block.duration ?? 60);
      const endMins = startMins + durMins;

      const sh = Math.floor(startMins / 60);
      const sm = startMins % 60;
      const eh = Math.floor(endMins / 60);
      const em = endMins % 60;

      const dtStart = `${dateStr}T${pad2(sh)}${pad2(sm)}00`;
      const dtEnd = `${dateStr}T${pad2(eh)}${pad2(em)}00`;

      return [
        "BEGIN:VEVENT",
        `UID:${uid_base}-${i}@ailifeos`,
        `DTSTAMP:${dateStr}T000000Z`,
        `DTSTART;TZID=Asia/Kolkata:${dtStart}`,
        `DTEND;TZID=Asia/Kolkata:${dtEnd}`,
        `SUMMARY:[${String(block.type ?? "task").toUpperCase()}] ${String(block.task ?? "Task")}`,
        `DESCRIPTION:Priority: ${block.priority} | Duration: ${durMins}min | Type: ${block.type}`,
        `CATEGORIES:${String(block.type ?? "general").toUpperCase()}`,
        "END:VEVENT",
      ].join("\r\n");
    });

  const ics = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//AI Life OS//Schedule//EN",
    `X-WR-CALNAME:${title}`,
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
    ...events,
    "END:VCALENDAR",
  ].join("\r\n");

  const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `ailifeos-schedule-${dateStr}.ics`;
  a.click();
  URL.revokeObjectURL(url);
}
