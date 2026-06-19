"use client";

import Link from "next/link";
import type { HeavyBlock } from "@/services/admin.service";
import { BentoTile } from "./bento-tile";
import { formatCost } from "./format";
import { useTranslation } from "@/i18n/use-translation";

/** Row 3 — Purpose → Model → Cost bars (shows e.g. how much deepseek-chat burns). */
export function ModelCostTile({ heavy, loading }: { heavy: HeavyBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const rows = heavy?.usage_purpose_model ?? [];
  const maxCost = Math.max(...rows.map((r) => r.estimated_cost), 0.000001);
  return (
    <BentoTile span={5} label={t("admin.dashboard.modelCost.title")} loading={loading}>
      {rows.length === 0 ? (
        <p className="text-[12px] text-muted-foreground/50 font-mono py-4 text-center">{t("admin.dashboard.usage.empty")}</p>
      ) : (
        <div className="space-y-3">
          {rows.map((r, i) => (
            <Link
              key={i}
              href={`/admin/llm-usage?purpose=${encodeURIComponent(r.purpose ?? "")}`}
              className="block group font-mono text-[10.5px]"
            >
              <div className="flex justify-between mb-1">
                <span className="uppercase tracking-[0.08em] text-muted-foreground/80 group-hover:text-primary transition-colors truncate">
                  {(r.purpose ?? "?").replace(/_/g, " ")} → {r.model}
                </span>
                <span className="tabular-nums font-semibold text-foreground shrink-0 ml-2">{formatCost(r.estimated_cost)}</span>
              </div>
              <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-primary to-sky-400"
                  style={{ width: `${(r.estimated_cost / maxCost) * 100}%` }}
                />
              </div>
            </Link>
          ))}
        </div>
      )}
    </BentoTile>
  );
}
