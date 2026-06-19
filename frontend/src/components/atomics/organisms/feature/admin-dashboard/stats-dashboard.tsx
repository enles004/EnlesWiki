"use client";

import { useState } from "react";
import { useTranslation } from "@/i18n/use-translation";
import { RefreshCw } from "lucide-react";
import { cn } from "@/libs/utils";
import { useDashboardStream } from "./use-dashboard-stream";
import { PulseRow } from "./pulse-row";
import { JobsLiveTile } from "./jobs-live-tile";
import { ErrorFeedTile } from "./error-feed-tile";
import { QueuesTile } from "./queues-tile";
import { UsageBreakdownTile } from "./usage-breakdown-tile";
import { ModelCostTile } from "./model-cost-tile";
import { TimelineTile } from "./timeline-tile";
import { WikiDocsTile } from "./wiki-docs-tile";

const PERIOD_OPTIONS = [
  { label: "7d", value: 7 },
  { label: "30d", value: 30 },
  { label: "90d", value: 90 },
];

const CONNECTION_LABEL: Record<string, string> = {
  connecting: "admin.dashboard.connection.connecting",
  open: "admin.dashboard.connection.open",
  reconnecting: "admin.dashboard.connection.reconnecting",
  failed: "admin.dashboard.connection.failed",
};

export default function StatsDashboard() {
  const { t } = useTranslation();
  const [period, setPeriod] = useState(30);
  const [refreshKey, setRefreshKey] = useState(0);
  const { ops, heavy, heavyStale, connection, loading } = useDashboardStream(period, refreshKey);

  return (
    <div className="p-6 max-w-[1400px] mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold tracking-tight">{t("admin.dashboard.title")}</h1>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1 bg-muted/40 rounded-lg p-1">
            {PERIOD_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                onClick={() => setPeriod(opt.value)}
                className={cn(
                  "px-3 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer",
                  period === opt.value
                    ? "bg-primary text-primary-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                )}
              >
                {opt.label}
              </button>
            ))}
          </div>
          <span
            className={cn(
              "flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-mono font-semibold select-none",
              connection === "open" && "border-primary/25 bg-primary/5 text-primary",
              connection === "failed" && "border-destructive/30 bg-destructive/5 text-destructive",
              (connection === "connecting" || connection === "reconnecting") &&
                "border-amber-400/30 bg-amber-400/5 text-amber-400"
            )}
          >
            <span className="relative flex h-1.5 w-1.5">
              {connection === "open" && (
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75" />
              )}
              <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-current" />
            </span>
            {t(CONNECTION_LABEL[connection])}
          </span>
          {heavyStale && (
            <span className="px-3 py-1.5 rounded-lg border border-amber-400/30 bg-amber-400/5 text-amber-400 text-xs font-mono font-semibold select-none">
              {t("admin.dashboard.heavyDataDelayed")}
            </span>
          )}
          <button
            onClick={() => setRefreshKey((k) => k + 1)}
            className="flex items-center justify-center h-8 w-8 border border-border/50 bg-card/40 hover:bg-muted/40 rounded-lg text-muted-foreground hover:text-foreground transition-all cursor-pointer"
            title="Reconnect stream"
          >
            <RefreshCw className={cn("size-3.5", loading && "animate-spin text-primary")} />
          </button>
        </div>
      </div>

      {/* Bento grid */}
      <div className="grid grid-cols-12 gap-3">
        <PulseRow ops={ops} heavy={heavy} loading={loading} />
        <JobsLiveTile ops={ops} loading={loading} />
        <ErrorFeedTile ops={ops} loading={loading} />
        <QueuesTile ops={ops} loading={loading} />
        <UsageBreakdownTile heavy={heavy} loading={loading} />
        <ModelCostTile heavy={heavy} loading={loading} />
        <TimelineTile heavy={heavy} loading={loading} />
        <WikiDocsTile heavy={heavy} loading={loading} />
      </div>
    </div>
  );
}
