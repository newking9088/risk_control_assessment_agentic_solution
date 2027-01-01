import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

export interface PresenceUser {
  user_id: string;
  display_name: string;
  role: string;
  last_heartbeat: string;
}

export function usePresence(
  assessmentId: string,
  currentUser: { id: string; name: string } | null,
) {
  const [activeUsers, setActiveUsers] = useState<PresenceUser[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // The caller builds a new object on each render. Depend on what is in it, or every
  // reply would start the next request.
  const userId = currentUser?.id;
  const name = currentUser?.name;

  const sendHeartbeat = useCallback(async () => {
    if (!userId) return;
    try {
      const res = await api.post(`/api/v1/assessments/${assessmentId}/presence`, {
        display_name: name,
        role: "editor",
      });
      const data = await res.json();
      setActiveUsers(data);
      setIsConnected(true);
    } catch {
      setIsConnected(false);
    }
  }, [assessmentId, userId, name]);

  useEffect(() => {
    if (!assessmentId || !userId) return;
    sendHeartbeat();
    intervalRef.current = setInterval(sendHeartbeat, 30_000);
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [assessmentId, userId, sendHeartbeat]);

  return { activeUsers, isConnected };
}
