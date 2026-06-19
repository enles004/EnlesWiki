"use client";

import { useState, useEffect } from "react";
import { useAdminJobs } from "@/hooks/use-admin-jobs";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { motion } from "framer-motion";
import { CheckCircle2, Clock, Loader2, XCircle, Boxes } from "lucide-react";
import { cn } from "@/libs/utils";
import {
  AdminPageFrame,
  AdminPageHeader,
  AdminToolbar,
  AdminTableShell,
  AdminEmptyState,
  FilterPillGroup,
  StatusPill,
  type PillTone,
  fontMono,
} from "@/components/atomics/organisms/feature/admin/admin-kit";

const TH = "h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground";

const statusConfig: Record<
  string,
  { icon: any; tone: PillTone; spin?: boolean; pulse?: boolean }
> = {
  completed: { icon: CheckCircle2, tone: "emerald", pulse: true },
  running: { icon: Loader2, tone: "sky", spin: true, pulse: true },
  pending: { icon: Clock, tone: "amber" },
  failed: { icon: XCircle, tone: "destructive" },
};

const STATUS_FILTERS = [
  { value: "", label: "All" },
  { value: "completed", label: "Completed" },
  { value: "running", label: "Running" },
  { value: "pending", label: "Pending" },
  { value: "failed", label: "Failed" },
];

export default function IngestionJobsPage() {
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  useEffect(() => {
    setPage(1);
  }, [statusFilter]);

  const { data, isLoading } = useAdminJobs({
    status: statusFilter || undefined,
    page,
    page_size: pageSize,
  });
  const jobs = (data as any)?.data?.data?.items || [];
  const total = (data as any)?.data?.data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  return (
    <AdminPageFrame>
      <AdminPageHeader
        count={total}
        eyebrow="Ingestion jobs"
        icon={<Boxes className="size-3" />}
        loading={isLoading}
      />

      <AdminToolbar>
        <span
          className="text-xs tracking-[0.16em] uppercase text-muted-foreground/60 font-bold self-center"
          style={{ fontFamily: fontMono }}
        >
          Filter by status
        </span>
        <FilterPillGroup options={STATUS_FILTERS} value={statusFilter} onChange={setStatusFilter} />
      </AdminToolbar>

      <AdminTableShell
        pagination={{
          currentPage: page,
          totalPages,
          pageSize,
          totalItems: total,
          onPageChange: setPage,
          onPageSizeChange: (s) => {
            setPageSize(s);
            setPage(1);
          },
        }}
      >
        <Table>
          <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
            <TableRow className="hover:bg-transparent border-b border-border/30">
              {["Repository", "Type", "Status", "Started", "Completed"].map((h, i) => (
                <TableHead
                  key={h}
                  className={cn(TH, i === 0 && "pl-6")}
                  style={{ fontFamily: fontMono }}
                >
                  {h}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              [...Array(6)].map((_, i) => (
                <TableRow key={i} className="border-b border-border/20">
                  <TableCell className="pl-6 py-4">
                    <Skeleton className="h-4 w-40 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-5 w-16 rounded-full" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-5 w-20 rounded-full" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                </TableRow>
              ))
            ) : jobs.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="h-72 text-center">
                  <AdminEmptyState message="No ingestion jobs found" />
                </TableCell>
              </TableRow>
            ) : (
              jobs.map((job: any, i: number) => {
                const config = statusConfig[job.status] || statusConfig.pending;
                const Icon = config.icon;
                return (
                  <motion.tr
                    key={job.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.25, delay: i * 0.02 }}
                    className="group border-b border-border/20 transition-colors hover:bg-muted/10"
                  >
                    <TableCell className="pl-6 py-3.5">
                      <span className="text-sm font-semibold text-foreground group-hover:text-primary transition-colors">
                        {job.repo_name || job.repo_id}
                      </span>
                    </TableCell>
                    <TableCell>
                      <StatusPill tone="muted">{job.job_type}</StatusPill>
                    </TableCell>
                    <TableCell>
                      <StatusPill
                        tone={config.tone}
                        dot
                        pulse={config.pulse}
                        icon={<Icon className={cn("size-3", config.spin && "animate-spin")} />}
                      >
                        {job.status}
                      </StatusPill>
                    </TableCell>
                    <TableCell
                      className="text-xs text-muted-foreground tabular-nums"
                      style={{ fontFamily: fontMono }}
                    >
                      {job.started_at ? new Date(job.started_at).toLocaleString() : "—"}
                    </TableCell>
                    <TableCell
                      className="text-xs text-muted-foreground tabular-nums"
                      style={{ fontFamily: fontMono }}
                    >
                      {job.completed_at ? new Date(job.completed_at).toLocaleString() : "—"}
                    </TableCell>
                  </motion.tr>
                );
              })
            )}
          </TableBody>
        </Table>
      </AdminTableShell>
    </AdminPageFrame>
  );
}
