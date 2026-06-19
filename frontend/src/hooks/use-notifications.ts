import { useEffect, useRef, useState, useCallback } from "react";

export interface Notification {
  id: string;
  title: string;
  body: string;
  type: "system" | "admin" | "indexing" | "error";
  is_read: boolean;
  created_at: string;
}

interface UseNotificationsReturn {
  notifications: Notification[];
  unreadCount: number;
  markAsRead: (id: string) => Promise<void>;
  loading: boolean;
}

export function useNotifications(): UseNotificationsReturn {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    fetch("/api/notifications?page=1&page_size=50")
      .then((res) => res.json())
      .then((data) => {
        setNotifications(data.data || []);
        setUnreadCount(data.metadata?.unread_count || 0);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const es = new EventSource("/api/notifications/stream");
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      try {
        const notif: Notification = JSON.parse(event.data);
        setNotifications((prev) => [notif, ...prev]);
        setUnreadCount((prev) => prev + 1);
      } catch {
        // ignore parse errors (heartbeats)
      }
    };

    es.onerror = () => {
      // Will auto-reconnect by default
    };

    return () => {
      es.close();
      eventSourceRef.current = null;
    };
  }, []);

  const markAsRead = useCallback(async (id: string) => {
    try {
      await fetch(`/api/notifications/${id}/read`, { method: "PUT" });
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch {
      // silently fail
    }
  }, []);

  return { notifications, unreadCount, markAsRead, loading };
}
