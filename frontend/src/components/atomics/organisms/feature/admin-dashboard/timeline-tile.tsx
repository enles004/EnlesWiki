"use client";

import { useState } from "react";
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { HeavyBlock } from "@/services/admin.service";
import { cn } from "@/libs/utils";
import { BentoTile } from "./bento-tile";
import { useTranslation } from "@/i18n/use-translation";


/** Row 4 — correlated multi-metric timeline with per-series toggles. */
export function TimelineTile({ heavy, loading }: { heavy: HeavyBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const data = heavy?.timeseries ?? [];

  const SERIES = [
    { key: "cost", label: t("admin.dashboard.timeline.cost"), color: "var(--primary)" },
    { key: "calls", label: t("admin.dashboard.timeline.calls"), color: "#38bdf8" },
    { key: "error_count", label: t("admin.dashboard.timeline.errors"), color: "#f87171" },
    { key: "jobs_completed", label: t("admin.dashboard.timeline.jobsDone"), color: "#34d399" },
    { key: "jobs_failed", label: t("admin.dashboard.timeline.jobsFailed"), color: "#fbbf24" },
  ] as const;

  const toggle = (key: string) =>
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });

  return (
    <BentoTile span={9} label={t("admin.dashboard.timeline.title")} loading={loading}>
      <div className="flex flex-wrap gap-1.5 mb-3">
        {SERIES.map((s) => (
          <button
            key={s.key}
            onClick={() => toggle(s.key)}
            className={cn(
              "px-2.5 py-1 rounded-md border font-mono text-[10px] uppercase tracking-[0.08em] transition-all cursor-pointer",
              hidden.has(s.key)
                ? "border-border/30 text-muted-foreground/40 line-through"
                : "border-border/50 text-foreground"
            )}
            style={hidden.has(s.key) ? {} : { borderColor: s.color, color: s.color }}
          >
            {s.label}
          </button>
        ))}
      </div>
      <div className="h-[240px] w-full">
        {data.length === 0 ? (
          <p className="text-[12px] text-muted-foreground/50 font-mono py-8 text-center">Chưa có dữ liệu</p>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(128,128,128,0.08)" />
              <XAxis dataKey="date" fontSize={10} tickLine={false} stroke="rgba(128,128,128,0.4)" />
              <YAxis yAxisId="default" fontSize={10} tickLine={false} stroke="rgba(128,128,128,0.4)" />
              <YAxis yAxisId="cost" orientation="right" fontSize={10} tickLine={false} stroke="rgba(128,128,128,0.4)" tickFormatter={(v) => `$${v}`} />
              <Tooltip
                contentStyle={{
                  background: "var(--card)",
                  borderColor: "var(--border)",
                  borderRadius: 12,
                  fontSize: 11,
                  fontFamily: "ui-monospace, monospace",
                }}
              />
              {SERIES.filter((s) => !hidden.has(s.key)).map((s) => (
                <Area
                  key={s.key}
                  type="monotone"
                  dataKey={s.key}
                  name={s.label}
                  stroke={s.color}
                  fill={s.color}
                  fillOpacity={0.08}
                  strokeWidth={1.5}
                  yAxisId={s.key === "cost" ? "cost" : "default"}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </BentoTile>
  );
}
