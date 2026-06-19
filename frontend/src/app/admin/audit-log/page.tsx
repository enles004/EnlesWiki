"use client";

import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { motion } from "framer-motion";
import { ScrollText } from "lucide-react";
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

const ACTION_FILTERS = [
  { value: "", label: "All" },
  { value: "create", label: "Create" },
  { value: "update", label: "Update" },
  { value: "delete", label: "Delete" },
];
const TARGET_FILTERS = [
  { value: "", label: "All" },
  { value: "user", label: "User" },
  { value: "repo", label: "Repo" },
  { value: "setting", label: "Setting" },
];

const actionTone: Record<string, PillTone> = {
  create: "emerald",
  update: "sky",
  delete: "destructive",
};

export default function AuditLogPage() {
  const [actionFilter, setActionFilter] = useState("");
  const [targetTypeFilter, setTargetTypeFilter] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [selectedDetails, setSelectedDetails] = useState<any>(null);

  useEffect(() => {
    setPage(1);
  }, [actionFilter, targetTypeFilter]);

  const { data, isLoading } = useQuery({
    queryKey: [
      "admin-audit-log",
      { action: actionFilter, target_type: targetTypeFilter, page, page_size: pageSize },
    ],
    queryFn: () =>
      adminService.getAuditLog({
        action: actionFilter || undefined,
        target_type: targetTypeFilter || undefined,
        page,
        page_size: pageSize,
      }),
    placeholderData: (prev: any) => prev,
  });

  const logs = (data as any)?.data?.data?.items || [];
  const total = (data as any)?.data?.data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  return (
    <AdminPageFrame>
      <AdminPageHeader
        count={total}
        eyebrow="Audit log entries"
        icon={<ScrollText className="size-3" />}
        loading={isLoading}
      />

      <AdminToolbar>
        <div className="flex items-center gap-2.5">
          <span
            className="text-xs tracking-[0.16em] uppercase text-muted-foreground/60 font-bold"
            style={{ fontFamily: fontMono }}
          >
            Action
          </span>
          <FilterPillGroup options={ACTION_FILTERS} value={actionFilter} onChange={setActionFilter} />
        </div>
        <div className="flex items-center gap-2.5">
          <span
            className="text-xs tracking-[0.16em] uppercase text-muted-foreground/60 font-bold"
            style={{ fontFamily: fontMono }}
          >
            Target
          </span>
          <FilterPillGroup
            options={TARGET_FILTERS}
            value={targetTypeFilter}
            onChange={setTargetTypeFilter}
          />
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
              {["Admin", "Action", "Target", "Details", "Date"].map((h, i) => (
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
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-5 w-16 rounded-full" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-16 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-40 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                </TableRow>
              ))
            ) : logs.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="h-72 text-center">
                  <AdminEmptyState message="No audit log entries found" />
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
                  <TableCell
                    className="pl-6 py-3.5 text-sm font-semibold text-foreground"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.admin_id}
                  </TableCell>
                  <TableCell>
                    <StatusPill tone={actionTone[log.action] || "muted"}>{log.action}</StatusPill>
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground uppercase tracking-wider"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.target_type}
                  </TableCell>
                  <TableCell
                    className="max-w-[260px] truncate text-xs text-muted-foreground/80 cursor-pointer hover:text-primary transition-colors"
                    style={{ fontFamily: fontMono }}
                    onClick={() => log.details && setSelectedDetails(log.details)}
                  >
                    {log.details ? JSON.stringify(log.details) : "—"}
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

      <Dialog open={!!selectedDetails} onOpenChange={(open) => !open && setSelectedDetails(null)}>
        <DialogContent
          className="backdrop-blur-md bg-card/95 border border-border/40 rounded-2xl p-0 gap-0 sm:max-w-2xl max-h-[80vh] flex flex-col overflow-hidden shadow-2xl"
          style={{ fontFamily: fontMono }}
        >
          <DialogHeader className="px-7 pt-6 pb-5 border-b border-border/40 shrink-0">
            <DialogTitle className="text-lg font-bold tracking-tight">
              Audit Log Details
            </DialogTitle>
          </DialogHeader>
          <div className="flex-1 overflow-y-auto p-7 bg-muted/10">
            <pre className="text-xs text-sky-400 bg-black/40 rounded-xl p-5 overflow-x-auto border border-border/20 shadow-inner">
              {selectedDetails ? JSON.stringify(selectedDetails, null, 2) : ""}
            </pre>
          </div>
        </DialogContent>
      </Dialog>
    </AdminPageFrame>
  );
}
