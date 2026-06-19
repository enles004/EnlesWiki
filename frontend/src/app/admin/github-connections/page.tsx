"use client";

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
import { motion } from "framer-motion";
import { Github } from "lucide-react";
import { cn } from "@/libs/utils";
import {
  AdminPageFrame,
  AdminPageHeader,
  AdminTableShell,
  AdminEmptyState,
  StatusPill,
  fontMono,
} from "@/components/atomics/organisms/feature/admin/admin-kit";

const TH = "h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground";

export default function GitHubConnectionsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["admin-github-connections"],
    queryFn: () => adminService.getGitHubConnections(),
  });

  const connections = (data as any)?.data?.data?.items || [];

  return (
    <AdminPageFrame>
      <AdminPageHeader
        count={isLoading ? undefined : connections.length}
        eyebrow="GitHub connections"
        icon={<Github className="size-3" />}
        loading={isLoading}
      />

      <AdminTableShell>
        <Table>
          <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
            <TableRow className="hover:bg-transparent border-b border-border/30">
              {["User", "GitHub", "GitHub Email", "Repos", "Last Synced"].map((h, i) => (
                <TableHead
                  key={h}
                  className={cn(TH, i === 0 && "pl-6", h === "Repos" && "text-center")}
                  style={{ fontFamily: fontMono }}
                >
                  {h === "Repos" ? <span className="block text-center w-full">Repos</span> : h}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              [...Array(6)].map((_, i) => (
                <TableRow key={i} className="border-b border-border/20">
                  <TableCell className="pl-6 py-4">
                    <Skeleton className="h-4 w-32 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-5 w-24 rounded-full" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-40 rounded-md" />
                  </TableCell>
                  <TableCell className="text-center">
                    <Skeleton className="h-5 w-8 rounded-md mx-auto" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                </TableRow>
              ))
            ) : connections.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="h-72 text-center">
                  <AdminEmptyState message="No GitHub connections found" />
                </TableCell>
              </TableRow>
            ) : (
              connections.map((conn: any, i: number) => (
                <motion.tr
                  key={conn.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.25, delay: i * 0.02 }}
                  className="group border-b border-border/20 transition-colors hover:bg-muted/10"
                >
                  <TableCell className="pl-6 py-3.5">
                    <span className="text-sm font-semibold text-foreground group-hover:text-primary transition-colors">
                      {conn.username || conn.user_id}
                    </span>
                  </TableCell>
                  <TableCell>
                    {conn.github_username ? (
                      <StatusPill tone="emerald" icon={<Github className="size-3 shrink-0" />}>
                        {conn.github_username}
                      </StatusPill>
                    ) : (
                      <StatusPill tone="muted" icon={<Github className="size-3 shrink-0" />}>
                        None
                      </StatusPill>
                    )}
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground"
                    style={{ fontFamily: fontMono }}
                  >
                    {conn.github_email || "—"}
                  </TableCell>
                  <TableCell className="text-center">
                    <span
                      className="font-mono text-xs font-semibold text-foreground bg-muted/20 px-2.5 py-0.5 rounded-md border border-border/20"
                      style={{ fontFamily: fontMono }}
                    >
                      {conn.repo_count || 0}
                    </span>
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground tabular-nums"
                    style={{ fontFamily: fontMono }}
                  >
                    {conn.repos_synced_at ? new Date(conn.repos_synced_at).toLocaleString() : "—"}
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
