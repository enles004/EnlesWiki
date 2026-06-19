"use client";

import Link from "next/link";
import { Activity } from "lucide-react";
import type { OpsBlock } from "@/services/admin.service";
import { BentoTile } from "./bento-tile";
import { useTranslation } from "@/i18n/use-translation";

/** Row 2 — live ingestion jobs with per-phase progress bars. */
export function JobsLiveTile({ ops, loading }: { ops: OpsBlock | null; loading: boolean }) {
  const { t } = useTranslation();
  const jobs = ops?.active_jobs ?? [];

  return (
    <BentoTile 
      span={5} 
      variant={jobs.length > 0 ? "hero" : "default"} 
      label={
        <div className="flex items-center gap-2">
          <Activity className="size-4 text-primary" />
          {t("admin.dashboard.jobs.title")}
        </div>
      } 
      loading={loading}
    >
      {jobs.length === 0 ? (
        <p className="text-[12px] text-muted-foreground/50 font-mono py-4 text-center">
          {t("admin.dashboard.jobs.empty")}
        </p>
      ) : (
        <div className="space-y-3.5">
          {jobs.map((job) => (
            <Link key={job.repo_id} href={`/admin/repositories?status=indexing`} className="block group">
              <div className="flex items-baseline justify-between font-mono text-[11.5px] mb-1.5">
                <span className="font-semibold text-foreground truncate group-hover:text-primary transition-colors">
                  {job.name}
                </span>
                <span className="text-muted-foreground/70 tabular-nums shrink-0 ml-2">
                  <b className="text-primary">{job.status}</b>
                  {" · "}{Math.round(job.progress)}%
                  {job.total_files > 0 && ` · ${job.processed_files}/${job.total_files} ${t("admin.dashboard.jobs.files")}`}
                </span>
              </div>
              <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden border border-border/20">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-primary to-primary/70 transition-[width] duration-700"
                  style={{ width: `${Math.min(job.progress, 100)}%` }}
                />
              </div>
            </Link>
          ))}
        </div>
      )}
    </BentoTile>
  );
}
