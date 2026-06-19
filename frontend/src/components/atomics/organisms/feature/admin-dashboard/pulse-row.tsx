"use client";

import type { HeavyBlock, OpsBlock } from "@/services/admin.service";
import { BentoTile } from "./bento-tile";
import { formatCostCompact } from "./format";
import { useTranslation } from "@/i18n/use-translation";
import { cn } from "@/lib/utils";

const fontMono = `"Recursive", ui-monospace, monospace`;

/** Row 1 — five small tiles answering "is everything OK?" at a glance. */
export function PulseRow({ ops, heavy, loading }: { ops: OpsBlock | null; heavy: HeavyBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const queueBacklog = ops ? Object.values(ops.queues).reduce((a, b) => a + b, 0) : 0;
  const workersDown = ops?.worker_count === 0;
  const degraded = workersDown || (ops?.unresolved_errors ?? 0) > 0 || queueBacklog >= 20;
  const isOffline = ops?.worker_count === 0;
  const systemColor = isOffline ? "text-red-500" : degraded ? "text-amber-500" : "text-emerald-500";

  const costToday = heavy?.cost_today ?? 0;
  const costYesterday = heavy?.cost_yesterday ?? 0;
  const costDelta = costYesterday > 0 ? Math.round(((costToday - costYesterday) / costYesterday) * 100) : null;

  return (
    <>
      <BentoTile span={3} variant={degraded ? "err" : "ok"} label={t("admin.dashboard.pulse.systemPulse")} loading={loading}>
        <div className="text-xl font-bold" style={{ fontFamily: fontMono }}>
          {isOffline ? t("admin.dashboard.pulse.offline") : degraded ? t("admin.dashboard.pulse.degraded") : t("admin.dashboard.pulse.healthy")}
        </div>
        <div className="text-[11px] text-muted-foreground/70 font-mono mt-1">
          {ops?.worker_count == null ? t("admin.dashboard.pulse.workersUnknown") : `${ops.worker_count} ${t("admin.dashboard.pulse.worker", { count: ops.worker_count })}`}
          {" · "} {t("admin.dashboard.pulse.backlog")} {queueBacklog}
        </div>
      </BentoTile>

      <BentoTile span={3} variant="hero" label={t("admin.dashboard.pulse.processing")} loading={loading} href="/admin/repositories?status=indexing">
        <div className="text-xl font-bold" style={{ fontFamily: fontMono }}>{ops?.active_jobs.length ?? 0} {t("admin.dashboard.pulse.jobs")}</div>
        <div className="text-[11px] text-muted-foreground/70 font-mono mt-1 truncate">
          {ops?.active_jobs.length ? ops.active_jobs.map((j) => j.name).join(" · ") : t("admin.dashboard.pulse.noJobs")}
        </div>
      </BentoTile>

      <BentoTile
        span={2}
        variant={(ops?.unresolved_errors ?? 0) > 0 ? "err" : "default"}
        label={t("admin.dashboard.pulse.errors")}
        loading={loading}
      >
        <div className="text-xl font-bold" style={{ fontFamily: fontMono }}>{ops?.unresolved_errors ?? 0}</div>
        <div className="text-[11px] text-muted-foreground/70 font-mono mt-1">{t("admin.dashboard.pulse.unresolved")}</div>
      </BentoTile>

      <BentoTile span={2} label={t("admin.dashboard.pulse.costToday")} loading={loading} href="/admin/llm-usage">
        <div className="text-xl font-bold" style={{ fontFamily: fontMono }}>{formatCostCompact(costToday)}</div>
        <div className="text-[11px] text-muted-foreground/70 font-mono mt-1">
          {costDelta == null ? "—" : `${costDelta >= 0 ? "↑" : "↓"} ${Math.abs(costDelta)}% ${t("admin.dashboard.pulse.vsYesterday")}`}
        </div>
      </BentoTile>

      <BentoTile span={2} label={t("admin.dashboard.pulse.users")} loading={loading} href="/admin/users">
        <div className="text-xl font-bold" style={{ fontFamily: fontMono }}>{heavy?.stats?.users?.active ?? 0}</div>
        <div className="text-[11px] text-muted-foreground/70 font-mono mt-1">/ {heavy?.stats?.users?.total ?? 0} {t("admin.dashboard.pulse.total")}</div>
      </BentoTile>
    </>
  );
}
