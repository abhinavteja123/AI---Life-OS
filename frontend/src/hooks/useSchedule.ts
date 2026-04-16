import { useCallback, useState } from "react";
import { createSchedule, SchedulePayload } from "../api/client";

export function useSchedule(userId: string) {
  const [data, setData] = useState<SchedulePayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(
    async (text: string, startHour?: number | null, endHour?: number | null) => {
      setLoading(true);
      setError(null);
      try {
        const res = await createSchedule(text, userId, startHour, endHour);
        setData(res);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Request failed");
        setData(null);
      } finally {
        setLoading(false);
      }
    },
    [userId]
  );

  return { data, setData, loading, error, run };
}
