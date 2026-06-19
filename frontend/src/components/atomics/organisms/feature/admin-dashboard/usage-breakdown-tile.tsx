"use client";

import Link from "next/link";
import type { HeavyBlock } from "@/services/admin.service";
import { BentoTile } from "./bento-tile";
import { formatCost, formatTokens } from "./format";
import { useTranslation } from "@/i18n/use-translation";

/** Row 3 — User → Repo → Cost relationship table, rows deep-link to LLM usage. */
export function UsageBreakdownTile({ heavy, loading }: { heavy: HeavyBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const rows = heavy?.usage_user_repo ?? [];
  return (
    <BentoTile span={7} label={t("admin.dashboard.usage.title")} loading={loading}>
      {rows.length === 0 ? (
        <p className="text-[12px] text-muted-foreground/50 font-mono py-4 text-center">{t("admin.dashboard.usage.empty")}</p>
      ) : (
        <table className="w-full font-mono text-[11px]">
          <thead>
            <tr className="text-muted-foreground/40 uppercase tracking-[0.1em] text-[9px]">
              <th className="text-left pb-2 font-semibold">{t("admin.dashboard.usage.user")}</th>
              <th className="text-left pb-2 font-semibold">{t("admin.dashboard.usage.repo")}</th>
              <th className="text-right pb-2 font-semibold">{t("admin.dashboard.usage.calls")}</th>
              <th className="text-right pb-2 font-semibold">{t("admin.dashboard.usage.tokens")}</th>
              <th className="text-right pb-2 font-semibold">{t("admin.dashboard.usage.cost")}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => {
              const params = new URLSearchParams();
              if (r.user_id) params.set("user_id", r.user_id);
              if (r.repo_id) params.set("repo_id", r.repo_id);
              return (
                <tr key={i} className="border-t border-border/20 hover:bg-muted/20 transition-colors">
                  <td className="py-1.5 pr-2 truncate max-w-[120px]">
                    <Link href={`/admin/llm-usage?${params}`} className="hover:text-primary">{r.user ?? "—"}</Link>
                  </td>
                  <td className="py-1.5 pr-2 truncate max-w-[140px] text-muted-foreground/80">{r.repo ?? "—"}</td>
                  <td className="py-1.5 text-right tabular-nums text-muted-foreground/70">{r.calls}</td>
                  <td className="py-1.5 text-right tabular-nums text-muted-foreground/70">{formatTokens(r.total_tokens)}</td>
                  <td className="py-1.5 text-right tabular-nums font-semibold text-foreground">{formatCost(r.estimated_cost)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </BentoTile>
  );
}
