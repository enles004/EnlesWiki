"use client";

import { BookOpen } from "lucide-react";
import type { HeavyBlock } from "@/services/admin.service";
import { BentoTile } from "./bento-tile";
import { useTranslation } from "@/i18n/use-translation";

const fontMono = `"Recursive", ui-monospace, monospace`;

/** Row 4 — generated wiki documentation coverage and quality. */
export function WikiDocsTile({ heavy, loading }: { heavy: HeavyBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const wiki = heavy?.stats?.wiki;
  const verifiedPct =
    wiki && wiki.total_sections > 0
      ? Math.round((wiki.verified_sections / wiki.total_sections) * 100)
      : null;
  const lastGenerated = wiki?.last_generated_at
    ? new Date(wiki.last_generated_at).toLocaleDateString()
    : null;

  return (
    <BentoTile span={3} label={t("admin.dashboard.wiki.title")} loading={loading}>
      {!wiki || wiki.total_docs === 0 ? (
        <p className="text-[11px] text-muted-foreground/50 font-mono">{t("admin.dashboard.wiki.empty")}</p>
      ) : (
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <BookOpen className="size-4 text-primary" />
            <span className="text-xl font-bold tabular-nums" style={{ fontFamily: fontMono }}>
              {wiki.total_docs}
            </span>
            <span className="text-[11px] text-muted-foreground/70 font-mono">{t("admin.dashboard.wiki.docs")}</span>
          </div>
          <div className="font-mono text-[10.5px] text-muted-foreground/70 space-y-1">
            <div className="flex justify-between">
              <span>{t("admin.dashboard.wiki.sections")}</span>
              <span className="tabular-nums font-semibold text-foreground">{wiki.total_sections}</span>
            </div>
            <div className="flex justify-between">
              <span>{t("admin.dashboard.wiki.verified")}</span>
              <span className="tabular-nums font-semibold text-foreground">
                {verifiedPct == null ? "—" : `${wiki.verified_sections} (${verifiedPct}%)`}
              </span>
            </div>
            <div className="flex justify-between">
              <span>{t("admin.dashboard.wiki.lastGenerated")}</span>
              <span className="tabular-nums font-semibold text-foreground">{lastGenerated ?? "—"}</span>
            </div>
          </div>
        </div>
      )}
    </BentoTile>
  );
}
