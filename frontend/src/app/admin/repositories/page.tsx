"use client";

import { useState, useEffect, useCallback } from "react";
import { useSearchParams } from "next/navigation";
import { useAdminRepos, useRepoLLMStats } from "@/hooks/use-admin-repos";
import { useAdminJobs } from "@/hooks/use-admin-jobs";
import { useAdminChatSessions } from "@/hooks/use-admin-chat";
import { useDebounce } from "@/hooks/use-debounce";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScrollArea } from "@/components/ui/scroll-area";
import { motion } from "framer-motion";
import {
  FolderGit2,
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  MessageSquare,
  ExternalLink,
  Lock,
  Globe,
  GitBranch,
  ScanLine,
  Cpu,
  BookOpenText,
  MinusCircle,
  Star,
  FileCode2,
  User,
  Hash,
  Layers,
  Package,
  Wrench,
  CalendarDays,
  RefreshCcw,
} from "lucide-react";
import { cn } from "@/libs/utils";
import { format } from "date-fns";
import {
  AdminPageFrame,
  AdminPageHeader,
  AdminToolbar,
  AdminTableShell,
  AdminEmptyState,
  SearchBox,
  FilterPillGroup,
  StatusPill,
  SectionMarker,
  type PillTone,
  fontMono,
  fontDisplay,
} from "@/components/atomics/organisms/feature/admin/admin-kit";

const TH = "h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground";

const repoStatusConfig: Record<
  string,
  { tone: PillTone; label: string; spin?: boolean; pulse?: boolean; icon: any }
> = {
  not_indexed:    { tone: "amber",       label: "Not Indexed",      icon: MinusCircle },
  pending:        { tone: "amber",       label: "Pending",           icon: Clock },
  cloning:        { tone: "sky",         label: "Cloning",  spin: true, pulse: true, icon: Loader2 },
  scanning:       { tone: "sky",         label: "Scanning", spin: true, pulse: true, icon: ScanLine },
  processing:     { tone: "sky",         label: "Processing", spin: true, pulse: true, icon: Cpu },
  indexing:       { tone: "sky",         label: "Indexing", spin: true, pulse: true, icon: GitBranch },
  wiki_generating:{ tone: "sky",         label: "Wiki Gen", spin: true, pulse: true, icon: BookOpenText },
  indexed:        { tone: "emerald",     label: "Indexed",  pulse: true,              icon: CheckCircle2 },
  completed:      { tone: "emerald",     label: "Indexed",  pulse: true,              icon: CheckCircle2 },
  ready:          { tone: "emerald",     label: "Ready",    pulse: true,              icon: CheckCircle2 },
  failed:         { tone: "destructive", label: "Failed",                             icon: AlertCircle },
  error:          { tone: "destructive", label: "Error",                              icon: AlertCircle },
};

const jobStatusConfig: Record<
  string,
  { tone: PillTone; label: string; spin?: boolean; pulse?: boolean }
> = {
  completed:   { tone: "emerald", label: "Completed",   pulse: true },
  in_progress: { tone: "sky",     label: "In Progress", spin: true, pulse: true },
  pending:     { tone: "amber",   label: "Pending" },
  failed:      { tone: "destructive", label: "Failed" },
};

const STATUS_FILTERS = [
  { value: "",               label: "All" },
  { value: "indexed",        label: "Indexed" },
  { value: "wiki_generating",label: "Wiki Gen" },
  { value: "indexing",       label: "Indexing" },
  { value: "scanning",       label: "Scanning" },
  { value: "cloning",        label: "Cloning" },
  { value: "pending",        label: "Pending" },
  { value: "not_indexed",    label: "Not Indexed" },
  { value: "failed",         label: "Failed" },
];

export default function RepositoriesPage() {
  const searchParams = useSearchParams();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") ?? "");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [selectedRepo, setSelectedRepo] = useState<any | null>(null);
  const [sheetOpen, setSheetOpen] = useState(false);

  const debouncedSearch = useDebounce(search, 500);

  const focusId = searchParams.get("focus");

  useEffect(() => { setPage(1); }, [debouncedSearch, statusFilter]);

  const { data, isLoading } = useAdminRepos({
    search: debouncedSearch || undefined,
    status: statusFilter || undefined,
    page,
    page_size: pageSize,
  });

  const repos = (data as any)?.data?.data?.items || [];
  const total = (data as any)?.data?.data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  useEffect(() => {
    if (!focusId || isLoading || repos.length === 0) return;
    const target = repos.find((r: any) => r.id === focusId);
    if (target) {
      setSelectedRepo(target);
      setSheetOpen(true);
    }
  }, [focusId, isLoading, repos]);

  const openSheet = useCallback((repo: any) => {
    setSelectedRepo(repo);
    setSheetOpen(true);
  }, []);

  return (
    <AdminPageFrame>
      <AdminPageHeader
        count={total}
        eyebrow="Repositories indexed"
        icon={<FolderGit2 className="size-3" />}
        loading={isLoading}
      />

      <AdminToolbar>
        <SearchBox
          value={search}
          onChange={setSearch}
          placeholder="Search repositories by name…"
          className="flex-1 max-w-sm"
        />
        <FilterPillGroup options={STATUS_FILTERS} value={statusFilter} onChange={setStatusFilter} />
      </AdminToolbar>

      <AdminTableShell
        pagination={{
          currentPage: page,
          totalPages,
          pageSize,
          totalItems: total,
          onPageChange: setPage,
          onPageSizeChange: (s) => { setPageSize(s); setPage(1); },
        }}
      >
        <Table>
          <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
            <TableRow className="hover:bg-transparent border-b border-border/30">
              <TableHead className={cn(TH, "pl-6")} style={{ fontFamily: fontMono }}>Name</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Status</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Visibility</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Progress</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Files</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Last Indexed</TableHead>
              <TableHead className={cn(TH, "pr-6 text-right")} style={{ fontFamily: fontMono }}>Detail</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              [...Array(6)].map((_, i) => (
                <TableRow key={i} className="border-b border-border/20">
                  <TableCell className="pl-6 py-4"><Skeleton className="h-4 w-44 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-5 w-20 rounded-full" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-16 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-2 w-32 rounded-full" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-12 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-24 rounded-md" /></TableCell>
                  <TableCell className="pr-6"><Skeleton className="h-7 w-7 rounded-lg ml-auto" /></TableCell>
                </TableRow>
              ))
            ) : repos.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="h-72 text-center">
                  <AdminEmptyState message="No repositories match your criteria" />
                </TableCell>
              </TableRow>
            ) : (
              repos.map((repo: any, i: number) => {
                const cfg = repoStatusConfig[repo.status] || repoStatusConfig.pending;
                const Icon = cfg.icon;
                const isTerminal = repo.status === "indexed" || repo.status === "ready" || repo.status === "completed";
                const progress = isTerminal ? 100 : (repo.progress || 0);
                return (
                  <motion.tr
                    key={repo.id}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.25, delay: i * 0.02 }}
                    className="group border-b border-border/20 transition-colors hover:bg-muted/10 cursor-pointer"
                    onClick={() => openSheet(repo)}
                  >
                    <TableCell className="pl-6 py-3.5">
                      <span className="text-sm font-semibold text-foreground group-hover:text-primary transition-colors">
                        {repo.name}
                      </span>
                    </TableCell>
                    <TableCell>
                      <StatusPill tone={cfg.tone} dot pulse={cfg.pulse}
                        icon={<Icon className={cn("size-3 shrink-0", cfg.spin && "animate-spin")} />}>
                        {cfg.label}
                      </StatusPill>
                    </TableCell>
                    <TableCell>
                      {repo.is_private ? (
                        <Badge variant="outline" className="gap-1 text-muted-foreground">
                          <Lock className="size-3" />
                          Private
                        </Badge>
                      ) : (
                        <Badge variant="secondary" className="gap-1">
                          <Globe className="size-3" />
                          Public
                        </Badge>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="w-36">
                        <div className="flex justify-between mb-1">
                          <span className="text-[10px] tracking-[0.12em] uppercase text-muted-foreground/60 font-bold tabular-nums" style={{ fontFamily: fontMono }}>
                            {progress}%
                          </span>
                        </div>
                        <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden border border-border/20">
                          <motion.div
                            className={cn("h-full rounded-full bg-gradient-to-r",
                              repo.status === "failed" || repo.status === "error"
                                ? "from-destructive to-red-500"
                                : "from-primary to-violet-500"
                            )}
                            initial={{ width: 0 }}
                            animate={{ width: `${progress}%` }}
                            transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                          />
                        </div>
                      </div>
                    </TableCell>
                    <TableCell className="text-xs font-mono tabular-nums text-muted-foreground" style={{ fontFamily: fontMono }}>
                      {repo.total_files ? repo.total_files.toLocaleString() : "—"}
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground tabular-nums" style={{ fontFamily: fontMono }}>
                      {repo.created_at ? new Date(repo.created_at).toLocaleDateString() : "—"}
                    </TableCell>
                    <TableCell className="pr-6 text-right" onClick={(e) => e.stopPropagation()}>
                      <button
                        onClick={() => openSheet(repo)}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-xl text-muted-foreground opacity-60 hover:opacity-100 hover:bg-muted/30 hover:text-primary transition-all duration-200 cursor-pointer"
                      >
                        <ExternalLink className="h-4 w-4" />
                      </button>
                    </TableCell>
                  </motion.tr>
                );
              })
            )}
          </TableBody>
        </Table>
      </AdminTableShell>

      <RepoDetailSheet
        repo={selectedRepo}
        open={sheetOpen}
        onOpenChange={setSheetOpen}
      />
    </AdminPageFrame>
  );
}

/* ── Repo Detail Sheet ────────────────────────────────────────────────── */
function RepoDetailSheet({
  repo,
  open,
  onOpenChange,
}: {
  repo: any;
  open: boolean;
  onOpenChange: (v: boolean) => void;
}) {
  const { data: jobsData, isLoading: loadingJobs } = useAdminJobs(
    repo ? { repo_id: repo.id, page_size: 10 } : undefined,
  );
  const { data: llmStatsData, isLoading: loadingLlm } = useRepoLLMStats(repo?.id);
  const { data: chatData, isLoading: loadingChat } = useAdminChatSessions(
    repo ? { repo_id: repo.id, page_size: 1 } : undefined,
  );

  if (!repo) return null;

  const jobs = (jobsData as any)?.data?.data?.items || [];
  const chatTotal = (chatData as any)?.data?.data?.total ?? 0;

  const llmStats = (llmStatsData as any)?.data?.data;
  const totalCost: number = llmStats?.total_cost ?? 0;
  const totalTokens: number = llmStats?.total_tokens ?? 0;
  const totalCalls: number = llmStats?.total_calls ?? 0;
  const purposeMap: Record<string, { calls: number; cost: number }> = llmStats?.by_purpose ?? {};

  const cfg = repoStatusConfig[repo.status] || repoStatusConfig.pending;
  const StatusIcon = cfg.icon;
  const isTerminal = repo.status === "indexed" || repo.status === "ready" || repo.status === "completed";
  const displayProgress = isTerminal ? 100 : (repo.progress || 0);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        className="w-full sm:max-w-[580px] p-0 backdrop-blur-md bg-card/95 border-l border-border/40 flex flex-col"
        style={{ fontFamily: fontMono }}
      >
        <SheetHeader className="px-6 pt-6 pb-4 border-b border-border/40 shrink-0">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <SheetTitle
                className="text-xl font-bold tracking-tight truncate"
                style={{ fontStretch: "80%", fontFamily: fontDisplay }}
              >
                {repo.name}
              </SheetTitle>
              <div className="flex items-center gap-2 mt-0.5">
                {repo.github_url ? (
                  <TooltipProvider delayDuration={300}>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <a
                          href={repo.github_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-xs text-primary/70 hover:text-primary truncate transition-colors"
                        >
                          {repo.github_url.replace("https://", "")}
                          <ExternalLink className="size-3 shrink-0" />
                        </a>
                      </TooltipTrigger>
                      <TooltipContent side="bottom">Open on GitHub</TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                ) : (
                  <span className="text-xs text-muted-foreground/60 truncate">{repo.git_url || "—"}</span>
                )}
                {repo.is_private ? (
                  <Badge variant="outline" className="gap-1 text-muted-foreground text-[10px] py-0">
                    <Lock className="size-2.5" />Private
                  </Badge>
                ) : (
                  <Badge variant="secondary" className="gap-1 text-[10px] py-0">
                    <Globe className="size-2.5" />Public
                  </Badge>
                )}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 mt-3">
            <StatusPill tone={cfg.tone} dot pulse={cfg.pulse}
              icon={<StatusIcon className={cn("size-3", cfg.spin && "animate-spin")} />}>
              {cfg.label}
            </StatusPill>
            <span className="text-xs text-muted-foreground tabular-nums" style={{ fontFamily: fontMono }}>
              {displayProgress}% complete
            </span>
            {repo.total_files ? (
              <span className="text-xs text-muted-foreground tabular-nums">
                {repo.total_files.toLocaleString()} files
              </span>
            ) : null}
          </div>
        </SheetHeader>

        <ScrollArea className="flex-1 min-h-0">
          <div className="px-6 py-5 space-y-8">

            {/* ── Overview ── */}
            <section>
              <SectionMarker number="01" label="Overview" />
              <div className="space-y-3">
                {repo.gh_description && (
                  <p className="text-xs text-muted-foreground/80 leading-relaxed">
                    {repo.gh_description}
                  </p>
                )}
                <div className="grid grid-cols-2 gap-2">
                  {[
                    { icon: FileCode2, label: "Language",    value: repo.gh_language || repo.fingerprint?.primary_language || "—" },
                    { icon: Star,      label: "Stars",       value: repo.gh_stars != null ? repo.gh_stars.toLocaleString() : "—" },
                    { icon: GitBranch, label: "Branch",      value: repo.default_branch || "—" },
                    { icon: FolderGit2,label: "Files",       value: repo.total_files ? `${repo.processed_files?.toLocaleString()} / ${repo.total_files.toLocaleString()}` : "—" },
                    { icon: CalendarDays, label: "Added",    value: repo.created_at ? format(new Date(repo.created_at), "dd MMM yyyy") : "—" },
                    { icon: RefreshCcw,   label: "Updated",  value: repo.updated_at ? format(new Date(repo.updated_at), "dd MMM yyyy HH:mm") : "—" },
                  ].map(({ icon: Icon, label, value }) => (
                    <div key={label} className="flex items-center gap-2 p-2.5 rounded-xl bg-card/20 border border-border/30">
                      <Icon className="size-3.5 text-muted-foreground/50 shrink-0" />
                      <div className="min-w-0">
                        <div className="text-[10px] uppercase tracking-widest text-muted-foreground/40">{label}</div>
                        <div className="text-xs font-semibold text-foreground truncate tabular-nums" style={{ fontFamily: fontMono }}>{value}</div>
                      </div>
                    </div>
                  ))}
                </div>
                {!repo.is_private && repo.last_commit_hash && (
                  <div className="flex items-center gap-2 p-2.5 rounded-xl bg-card/20 border border-border/30">
                    <Hash className="size-3.5 text-muted-foreground/50 shrink-0" />
                    <div className="min-w-0">
                      <div className="text-[10px] uppercase tracking-widest text-muted-foreground/40">Last Commit</div>
                      <div className="text-xs font-semibold text-foreground font-mono">{repo.last_commit_hash.slice(0, 12)}</div>
                    </div>
                  </div>
                )}
              </div>
            </section>

            {/* ── Tech Stack ── */}
            {repo.fingerprint && (
              <section>
                <SectionMarker number="02" label="Tech Stack" />
                <div className="space-y-3">
                  {repo.fingerprint.frameworks?.length > 0 && (
                    <div className="flex items-start gap-2">
                      <Layers className="size-3.5 text-muted-foreground/50 shrink-0 mt-0.5" />
                      <div>
                        <div className="text-[10px] uppercase tracking-widest text-muted-foreground/40 mb-1.5">Frameworks</div>
                        <div className="flex flex-wrap gap-1.5">
                          {repo.fingerprint.frameworks.map((f: string) => (
                            <Badge key={f} variant="secondary" className="text-[10px] py-0">{f}</Badge>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                  {repo.fingerprint.libraries?.length > 0 && (
                    <div className="flex items-start gap-2">
                      <Package className="size-3.5 text-muted-foreground/50 shrink-0 mt-0.5" />
                      <div>
                        <div className="text-[10px] uppercase tracking-widest text-muted-foreground/40 mb-1.5">Libraries</div>
                        <div className="flex flex-wrap gap-1.5">
                          {repo.fingerprint.libraries.slice(0, 8).map((l: string) => (
                            <Badge key={l} variant="outline" className="text-[10px] py-0 text-muted-foreground">{l}</Badge>
                          ))}
                          {repo.fingerprint.libraries.length > 8 && (
                            <Badge variant="outline" className="text-[10px] py-0 text-muted-foreground/50">+{repo.fingerprint.libraries.length - 8} more</Badge>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                  {Object.keys(repo.fingerprint.build_tools || {}).length > 0 && (
                    <div className="flex items-start gap-2">
                      <Wrench className="size-3.5 text-muted-foreground/50 shrink-0 mt-0.5" />
                      <div>
                        <div className="text-[10px] uppercase tracking-widest text-muted-foreground/40 mb-1.5">Build Tools</div>
                        <div className="flex flex-wrap gap-1.5">
                          {Object.keys(repo.fingerprint.build_tools).map((t: string) => (
                            <Badge key={t} variant="outline" className="text-[10px] py-0 text-muted-foreground">{t}</Badge>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                  {repo.fingerprint.languages && Object.keys(repo.fingerprint.languages).length > 1 && (
                    <div className="space-y-1.5 mt-1">
                      {Object.entries(repo.fingerprint.languages as Record<string, number>)
                        .sort(([, a], [, b]) => b - a)
                        .slice(0, 5)
                        .map(([lang, pct]) => (
                          <div key={lang} className="flex items-center gap-2">
                            <span className="text-[10px] uppercase tracking-wider text-muted-foreground/60 w-20 shrink-0">{lang}</span>
                            <div className="flex-1 h-1 bg-muted/30 rounded-full overflow-hidden">
                              <div className="h-full bg-primary/60 rounded-full" style={{ width: `${Math.min(pct, 100)}%` }} />
                            </div>
                            <span className="text-[10px] tabular-nums text-muted-foreground/50 w-8 text-right" style={{ fontFamily: fontMono }}>{Math.round(pct)}%</span>
                          </div>
                        ))}
                    </div>
                  )}
                </div>
              </section>
            )}

            {/* ── Owner ── */}
            <section>
              <SectionMarker number={repo.fingerprint ? "03" : "02"} label="Owner" />
              <div className="flex items-center gap-3 p-3.5 rounded-xl bg-card/20 border border-border/30">
                {repo.owner_avatar_url ? (
                  <img src={repo.owner_avatar_url} alt={repo.owner_username} className="size-8 rounded-full border border-border/30 shrink-0" />
                ) : (
                  <div className="size-8 rounded-full bg-muted/30 border border-border/30 flex items-center justify-center shrink-0">
                    <User className="size-4 text-muted-foreground/40" />
                  </div>
                )}
                <div className="min-w-0">
                  <div className="text-sm font-semibold text-foreground">{repo.owner_username || "—"}</div>
                  {repo.owner_github_username && (
                    <a
                      href={`https://github.com/${repo.owner_github_username}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-primary/70 hover:text-primary transition-colors"
                    >
                      @{repo.owner_github_username}
                    </a>
                  )}
                  {!repo.is_private && repo.owner_email && (
                    <div className="text-xs text-muted-foreground/50 truncate">{repo.owner_email}</div>
                  )}
                </div>
              </div>
            </section>

            {/* ── Ingestion Timeline ── */}
            <section>
              <SectionMarker number={repo.fingerprint ? "04" : "03"} label="Ingestion Timeline" right={`last ${jobs.length} jobs`} />
              {loadingJobs ? (
                <div className="space-y-3">
                  {[...Array(3)].map((_, i) => <Skeleton key={i} className="h-12 w-full rounded-xl" />)}
                </div>
              ) : jobs.length === 0 ? (
                <p className="text-xs text-muted-foreground/50 uppercase tracking-widest text-center py-6">No jobs recorded</p>
              ) : (
                <div className="space-y-2.5">
                  {jobs.map((job: any) => {
                    const jCfg = jobStatusConfig[job.status] || { tone: "amber" as PillTone, label: job.status };
                    return (
                      <div key={job.id} className="flex items-center justify-between p-3.5 rounded-xl bg-card/20 border border-border/30 hover:bg-card/35 transition-all duration-200">
                        <div className="flex items-center gap-3 min-w-0">
                          <StatusPill tone={jCfg.tone} dot pulse={jCfg.pulse}>
                            {jCfg.label}
                          </StatusPill>
                          <span className="text-xs text-muted-foreground/80 uppercase tracking-wider font-semibold truncate">
                            {(job.job_type || "").replace(/_/g, " ")}
                          </span>
                        </div>
                        <div className="text-xs text-muted-foreground/60 tabular-nums shrink-0 text-right">
                          {job.started_at ? format(new Date(job.started_at), "MMM d HH:mm") : "—"}
                          {job.completed_at ? ` → ${format(new Date(job.completed_at), "HH:mm")}` : ""}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            {/* ── LLM Telemetry ── */}
            <section>
              <SectionMarker number={repo.fingerprint ? "05" : "04"} label="LLM Telemetry" />
              {loadingLlm ? (
                <div className="grid grid-cols-3 gap-3">
                  {[...Array(3)].map((_, i) => <Skeleton key={i} className="h-16 rounded-xl" />)}
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-3 gap-3 mb-4">
                    {[
                      { label: "Cost", value: totalCost < 0.001 ? "$0.00" : `$${totalCost.toFixed(4)}` },
                      { label: "Tokens", value: (totalTokens / 1000).toFixed(1) + "k" },
                      { label: "Calls", value: String(totalCalls) },
                    ].map(({ label, value }) => (
                      <div key={label} className="p-3 rounded-xl bg-card/20 border border-border/30 text-center">
                        <div className="text-lg font-bold text-primary tabular-nums" style={{ fontFamily: fontDisplay }}>{value}</div>
                        <div className="text-[10px] uppercase tracking-widest text-muted-foreground/60 mt-0.5">{label}</div>
                      </div>
                    ))}
                  </div>
                  {Object.keys(purposeMap).length > 0 && (
                    <div className="space-y-1.5">
                      {Object.entries(purposeMap)
                        .sort(([, a], [, b]) => (b as any).calls - (a as any).calls)
                        .slice(0, 5)
                        .map(([purpose, stat]: [string, any]) => (
                          <div key={purpose} className="flex items-center justify-between text-xs">
                            <span className="text-muted-foreground/70 uppercase tracking-wider">{purpose.replace(/_/g, " ")}</span>
                            <span className="tabular-nums font-semibold text-foreground">{stat.calls} calls</span>
                          </div>
                        ))}
                      <a
                        href={`/admin/llm-usage?repo_id=${repo.id}`}
                        className="block text-xs text-primary/80 hover:text-primary underline underline-offset-2 mt-2 text-right"
                      >
                        View all telemetry →
                      </a>
                    </div>
                  )}
                </>
              )}
            </section>

            {/* ── Conversations ── */}
            <section>
              <SectionMarker number={repo.fingerprint ? "06" : "05"} label="Conversations" />
              {loadingChat ? (
                <Skeleton className="h-14 w-full rounded-xl" />
              ) : (
                <div className="flex items-center justify-between p-4 rounded-xl bg-card/20 border border-border/30">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-xl bg-primary/10 border border-primary/20 text-primary">
                      <MessageSquare className="size-4" />
                    </div>
                    <div>
                      <div className="text-lg font-bold tabular-nums text-foreground" style={{ fontFamily: fontDisplay }}>{chatTotal}</div>
                      <div className="text-[10px] uppercase tracking-widest text-muted-foreground/60">chat sessions</div>
                    </div>
                  </div>
                  {chatTotal > 0 && (
                    <a
                      href={`/admin/chat-feedback?repo_id=${repo.id}`}
                      className="text-xs font-semibold text-primary hover:underline underline-offset-2"
                    >
                      View all →
                    </a>
                  )}
                </div>
              )}
            </section>

            {/* ── Error Log ── */}
            {repo.error_log && (
              <section>
                <SectionMarker number={repo.fingerprint ? "07" : "06"} label="Error Log" />
                <pre className="text-xs bg-black/30 border border-border/30 text-muted-foreground p-3 rounded-xl max-h-48 overflow-auto whitespace-pre-wrap leading-relaxed">
                  {repo.error_log}
                </pre>
              </section>
            )}
          </div>
        </ScrollArea>
      </SheetContent>
    </Sheet>
  );
}
