"use client";

import { useEffect, useRef, useState } from "react";
import type { DashboardStreamPayload, HeavyBlock, OpsBlock } from "@/services/admin.service";

export type StreamConnection = "connecting" | "open" | "reconnecting" | "failed";

/**
 * Single SSE connection feeding every dashboard tile.
 * - merges partial payloads (ops every 10s, heavy every 60s)
 * - reconnects with backoff (max 3 attempts)
 * - closes while the tab is hidden, reopens on return
 */
export function useDashboardStream(periodDays: number, refreshKey = 0) {
  const [ops, setOps] = useState<OpsBlock | null>(null);
  const [heavy, setHeavy] = useState<HeavyBlock | null>(null);
  const [heavyStale, setHeavyStale] = useState(false);
  const [connection, setConnection] = useState<StreamConnection>("connecting");
  const retryRef = useRef(0);

  useEffect(() => {
    let es: EventSource | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | undefined;
    let disposed = false;

    const connect = () => {
      if (disposed || document.hidden) return;
      es?.close();
      es = new EventSource(`/api/admin/stats/dashboard/stream?period_days=${periodDays}`);
      setConnection(retryRef.current > 0 ? "reconnecting" : "connecting");
      es.onopen = () => {
        retryRef.current = 0;
        setConnection("open");
      };
      es.onmessage = (event) => {
        try {
          const payload: DashboardStreamPayload = JSON.parse(event.data);
          if (payload.ops) setOps(payload.ops);
          if (payload.heavy) {
            setHeavy(payload.heavy);
            setHeavyStale(false);
          } else if (payload.heavy_error) {
            setHeavyStale(true);
          }
        } catch (err) {
          console.error("Failed to parse dashboard stream payload:", err);
        }
      };
      es.onerror = () => {
        es?.close();
        if (disposed) return;
        if (retryRef.current >= 3) {
          setConnection("failed");
          return;
        }
        retryRef.current += 1;
        setConnection("reconnecting");
        retryTimer = setTimeout(connect, 1000 * 2 ** (retryRef.current - 1));
      };
    };

    const onVisibility = () => {
      if (document.hidden) {
        es?.close();
        es = null;
      } else {
        if (retryTimer) clearTimeout(retryTimer);
        retryRef.current = 0;
        connect();
      }
    };

    document.addEventListener("visibilitychange", onVisibility);
    connect();

    return () => {
      disposed = true;
      if (retryTimer) clearTimeout(retryTimer);
      es?.close();
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [periodDays, refreshKey]);

  return { ops, heavy, heavyStale, connection, loading: !ops && !heavy };
}
