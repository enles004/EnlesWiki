"use client";

import type { OpsBlock } from "@/services/admin.service";
import { cn } from "@/libs/utils";
import { BentoTile } from "./bento-tile";
import { useTranslation } from "@/i18n/use-translation";

/** Row 2 — Celery queue depths with warning thresholds. */
export function QueuesTile({ ops, loading }: { ops: OpsBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const entries = ops ? Object.entries(ops.queues) : [];
  return (
    <BentoTile span={3} label={t("admin.dashboard.queues.title")} loading={loading}>
      <div className="space-y-2.5">
        {entries.length === 0 && (
          <p className="text-[11px] text-muted-foreground/50 font-mono">{t("admin.dashboard.queues.empty")}</p>
        )}
        {entries.map(([queue, size]) => {
          const critical = size >= 20;
          const warning = size >= 5 && size < 20;
          return (
            <div key={queue} className="font-mono text-[10.5px]">
              <div className="flex justify-between mb-1">
                <span className="uppercase tracking-[0.08em] text-muted-foreground/70 truncate">
                  {queue.replace(/_/g, " ")}
                </span>
                <span className={cn(
                  "tabular-nums font-semibold",
                  critical ? "text-destructive" : warning ? "text-amber-400" : "text-muted-foreground/50"
                )}>
                  {size}
                </span>
              </div>
              <div className="h-1 w-full bg-muted/40 rounded-full overflow-hidden">
                <div
                  className={cn("h-full rounded-full", critical ? "bg-destructive" : warning ? "bg-amber-400" : "bg-primary")}
                  style={{ width: `${Math.min((size / 25) * 100, 100)}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </BentoTile>
  );
}
