"use client";

import { useState } from "react";
import { Check } from "lucide-react";
import type { OpsBlock } from "@/services/admin.service";
import { adminService } from "@/services/admin.service";
import { showError, showSuccess } from "@/libs/toast";
import { cn } from "@/libs/utils";
import { BentoTile } from "./bento-tile";
import { useTranslation } from "@/i18n/use-translation";

/** Row 2 — recent unresolved system events with inline resolve. */
export function ErrorFeedTile({ ops, loading }: { ops: OpsBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const [resolved, setResolved] = useState<Set<string>>(new Set());
  const errors = (ops?.recent_errors ?? []).filter((e) => !resolved.has(e.id));

  const handleResolve = async (id: string) => {
    setResolved((prev) => new Set(prev).add(id)); // optimistic
    try {
      await adminService.resolveSystemEvent(id);
      showSuccess(t("admin.dashboard.errors.resolved"));
    } catch {
      setResolved((prev) => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
      showError(t("admin.dashboard.errors.resolveFailed"));
    }
  };

  return (
    <BentoTile span={4} variant={errors.length > 0 ? "err" : "default"} label={t("admin.dashboard.errors.title")} loading={loading}>
      {errors.length === 0 ? (
        <p className="text-[12px] text-muted-foreground/50 font-mono py-4 text-center">{t("admin.dashboard.errors.empty")}</p>
      ) : (
        <div className="space-y-2">
          {errors.map((e) => (
            <div key={e.id} className="flex items-start gap-2 font-mono text-[10.5px] border-b border-dashed border-border/30 pb-2 last:border-0">
              <span className={cn(
                "mt-0.5 size-1.5 rounded-full shrink-0",
                e.severity === "danger" ? "bg-destructive" : "bg-amber-400"
              )} />
              <div className="min-w-0 flex-1">
                <div className="text-foreground/80 truncate">{e.message}</div>
                <div className="text-muted-foreground/50">
                  {e.event_type} · {new Date(e.created_at).toLocaleTimeString()}
                </div>
              </div>
              <button
                onClick={() => handleResolve(e.id)}
                className="shrink-0 p-1 rounded-md text-muted-foreground/50 hover:text-emerald-400 hover:bg-emerald-500/10 transition-colors cursor-pointer"
                title="Resolve"
              >
                <Check className="size-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}
    </BentoTile>
  );
}
