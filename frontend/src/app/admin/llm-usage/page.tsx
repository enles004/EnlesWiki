"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { useLLMUsage, useLLMUsageSummary } from "@/hooks/use-admin-llm";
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
import { Download, Cpu, Coins, Hash } from "lucide-react";
import { cn } from "@/libs/utils";
import { adminService } from "@/services/admin.service";
import {
  AdminPageFrame,
  AdminPageHeader,
  AdminTableShell,
  AdminEmptyState,
  AdminToolbar,
  FilterPillGroup,
  ActiveFilterChip,
  GhostButton,
  StatTile,
  StatusPill,
  fontMono,
} from "@/components/atomics/organisms/feature/admin/admin-kit";

const TH = "h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground";

export default function LLMUsagePage() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  const searchParams = useSearchParams();
  const [purposeFilter, setPurposeFilter] = useState(searchParams.get("purpose") ?? "");
  const [repoFilter, setRepoFilter] = useState(searchParams.get("repo_id") ?? "");
  const [userFilter, setUserFilter] = useState(searchParams.get("user_id") ?? "");

  const { data, isLoading } = useLLMUsage({
    page,
    page_size: pageSize,
    purpose: purposeFilter || undefined,
    repo_id: repoFilter || undefined,
    user_id: userFilter || undefined,
  });
  const { data: summary } = useLLMUsageSummary();

  const logs = (data as any)?.data?.data || [];
  const total = (data as any)?.data?.metadata?.total || 0;
  const totalPages = Math.ceil(total / pageSize);
  const summaryData = (summary as any)?.data?.data;

  return (
    <AdminPageFrame>
      <AdminPageHeader
        count={total}
        eyebrow="LLM telemetry logs"
        icon={<Cpu className="size-3" />}
        loading={isLoading}
        actions={
          <GhostButton onClick={() => window.open(adminService.getLLMUsageExportUrl())}>
            <Download className="size-3.5" />
            Export CSV
          </GhostButton>
        }
      />

      {/* Summary tiles */}
      <div className="px-8 py-5 grid grid-cols-1 sm:grid-cols-3 gap-5 shrink-0 relative z-10">
        <StatTile
          label="Total Tokens"
          value={summaryData?.total_tokens ?? 0}
          sub="across all purposes"
          loading={!summaryData}
          icon={<Hash className="size-4" />}
        />
        <StatTile
          label="Total Cost"
          value={summaryData?.total_cost ?? 0}
          decimals={4}
          prefix="$"
          sub="estimated spend"
          accent
          loading={!summaryData}
          icon={<Coins className="size-4" />}
        />
        <StatTile
          label="Total Requests"
          value={summaryData?.total_calls ?? 0}
          sub="api calls logged"
          loading={!summaryData}
          icon={<Cpu className="size-4" />}
        />
      </div>

      <AdminToolbar>
        <FilterPillGroup
          options={[
            { value: "", label: "All" },
            { value: "chat", label: "Chat" },
            { value: "embedding", label: "Embedding" },
            { value: "analysis", label: "Analysis" },
            { value: "agent", label: "Agent" },
          ]}
          value={purposeFilter}
          onChange={(v) => { setPurposeFilter(v); setPage(1); }}
        />
        <div className="flex items-center gap-2 flex-wrap">
          {repoFilter && (
            <ActiveFilterChip label="repo" value={repoFilter} onClear={() => { setRepoFilter(""); setPage(1); }} />
          )}
          {userFilter && (
            <ActiveFilterChip label="user" value={userFilter} onClear={() => { setUserFilter(""); setPage(1); }} />
          )}
        </div>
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
              {["Purpose", "Repo", "User", "Model", "Provider", "Tokens", "Cost", "Date"].map((h, i) => (
                <TableHead
                  key={h}
                  className={cn(
                    TH,
                    i === 0 && "pl-6",
                    (h === "Tokens" || h === "Cost") && "text-right",
                  )}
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
                    <Skeleton className="h-5 w-24 rounded-full" />
                  </TableCell>
                  <TableCell><Skeleton className="h-4 w-24 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-20 rounded-md" /></TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-20 rounded-md" />
                  </TableCell>
                  <TableCell className="text-right">
                    <Skeleton className="h-4 w-16 rounded-md ml-auto" />
                  </TableCell>
                  <TableCell className="text-right">
                    <Skeleton className="h-4 w-14 rounded-md ml-auto" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                </TableRow>
              ))
            ) : logs.length === 0 ? (
              <TableRow>
                <TableCell colSpan={8} className="h-72 text-center">
                  <AdminEmptyState message="No usage telemetry recorded" />
                </TableCell>
              </TableRow>
            ) : (
              logs.map((log: any, i: number) => (
                <motion.tr
                  key={log.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.25, delay: i * 0.02 }}
                  className="group border-b border-border/20 transition-colors hover:bg-muted/10"
                >
                  <TableCell className="pl-6 py-3.5">
                    <StatusPill tone="primary">{(log.purpose || "—").replace(/_/g, " ")}</StatusPill>
                  </TableCell>
                  <TableCell>
                    {log.repo_id ? (
                      <a
                        href={`/admin/repositories?focus=${log.repo_id}`}
                        className="text-xs font-semibold text-primary hover:underline underline-offset-2 max-w-[120px] truncate block"
                        style={{ fontFamily: fontMono }}
                      >
                        {log.repo_id.slice(0, 8)}…
                      </a>
                    ) : (
                      <span className="text-xs text-muted-foreground/40">—</span>
                    )}
                  </TableCell>
                  <TableCell>
                    {log.user_id ? (
                      <a
                        href={`/admin/llm-usage?user_id=${log.user_id}`}
                        className="text-xs font-semibold text-sky-400 hover:underline underline-offset-2 max-w-[100px] truncate block"
                        style={{ fontFamily: fontMono }}
                        onClick={(e) => {
                          e.preventDefault();
                          setUserFilter(log.user_id);
                          setPage(1);
                        }}
                      >
                        {log.user_id.slice(0, 8)}…
                      </a>
                    ) : (
                      <span className="text-xs text-muted-foreground/40">—</span>
                    )}
                  </TableCell>
                  <TableCell
                    className="text-xs text-foreground/90"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.model || "—"}
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground uppercase tracking-wider"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.provider || "—"}
                  </TableCell>
                  <TableCell
                    className="text-right text-sm text-foreground tabular-nums font-semibold"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.total_tokens?.toLocaleString() || "—"}
                  </TableCell>
                  <TableCell
                    className="text-right text-sm text-primary tabular-nums font-semibold"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.estimated_cost ? `$${log.estimated_cost.toFixed(4)}` : "—"}
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground tabular-nums"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.created_at ? new Date(log.created_at).toLocaleString() : "—"}
                  </TableCell>
                </motion.tr>
              ))
            )}
          </TableBody>
        </Table>
      </AdminTableShell>
    </AdminPageFrame>
  );
}
