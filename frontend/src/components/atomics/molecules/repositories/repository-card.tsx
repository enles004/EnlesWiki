"use client";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";

import { Repo } from "@/types/repo.types";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";

import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { cn } from "@/libs/utils";
import {
  MoreHorizontal,
  Trash,
  Play,
  ExternalLink,
  Info,
  GitBranch,
  Check,
  AlertCircle,
  Clock,
  Loader2,
  Plus,
  Github,
} from "lucide-react";
import { useTranslation } from "@/i18n/use-translation";
import { ProjectDetectionBadges, ProjectInfoSection } from "./project-detection-summary";

/* ────────────────────────────────────────────────────────────────────────────
   RepositoryCard — Swiss-Editorial card
   N° XX masthead bar · oversize name · mono status · hairline progress · corner +

   Note: Progress data comes exclusively from the Repo prop (React Query cache).
   SSE connections are managed by RunningJobCard / QueuedJobRow in the
   repositories page, which update the cache — this card just reads from it.
   ──────────────────────────────────────────────────────────────────────────── */

const BG_ELEV = "var(--card)";
const FG = "var(--foreground)";
const FG_MUTED = "var(--muted-foreground)";
const FG_SUBTLE = "color-mix(in oklab, var(--foreground) 60%, transparent)";
const FG_FAINT = "color-mix(in oklab, var(--foreground) 42%, transparent)";
const HAIRLINE = "var(--border)";
const HAIRLINE_SOFT = "color-mix(in oklab, var(--foreground) 9%, transparent)";
const ACCENT = "var(--primary)";

const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontMono = `"Recursive", ui-monospace, monospace`;

interface RepositoryCardProps {
  repo: Repo;
  index?: number;
  isSelected: boolean;
  onSelect: (repo: Repo) => void;
  onIndex: (id: string) => void;
  onDelete: (id: string) => void;
  isDeleting?: boolean;
}

interface StatusConfig {
  icon: React.ElementType;
  tone: string;
  label: string;
  /** Whether the repo is "locked" — disables actions, shows spinner. */
  isActive: boolean;
  /** Whether to render the progress strip UI. Defaults to true when isActive. */
  showProgress?: boolean;
}

const STATUS_CONFIG: Record<string, StatusConfig> = {
  indexed:   { icon: Check,       tone: "var(--chart-2)",   label: "Indexed",          isActive: false },
  completed: { icon: Check,       tone: "var(--chart-2)",   label: "Completed",        isActive: false },
  failed:    { icon: AlertCircle, tone: "var(--destructive)",label: "Failed",           isActive: false },
  not_indexed:{ icon: Clock,      tone: FG_FAINT,           label: "Not indexed",      isActive: false },
  // pending = queued, not yet running → keep isActive=true so actions are disabled,
  // but showProgress=false so we don't render a misleading 0% bar.
  pending:   { icon: Clock,       tone: "var(--chart-4)",   label: "Queued",           isActive: true,  showProgress: false },
  cloning:   { icon: Loader2,     tone: "var(--chart-1)",   label: "Cloning",          isActive: true },
  scanning:  { icon: Loader2,     tone: "var(--chart-2)",   label: "Scanning",         isActive: true },
  processing:{ icon: Loader2,     tone: "var(--chart-3)",   label: "Processing",       isActive: true },
  indexing:  { icon: Loader2,     tone: ACCENT,             label: "Indexing",         isActive: true },
  wiki_generating: { icon: Loader2, tone: "var(--chart-4)", label: "Generating wiki",  isActive: true },
};

function StatCell({
  label,
  value,
  border,
  borderTop,
  mono,
}: {
  label: string;
  value: string;
  border?: "right" | "left";
  borderTop?: boolean;
  mono?: boolean;
}) {
  return (
    <div
      className="px-4 py-3"
      style={{
        borderRight: border === "right" ? `1px solid ${HAIRLINE}` : undefined,
        borderTop: borderTop ? `1px solid ${HAIRLINE}` : undefined,
      }}
    >
      <div className="text-[10px] uppercase tracking-[0.14em]" style={{ fontFamily: fontMono, color: FG_FAINT, marginBottom: 4 }}>
        {label}
      </div>
      <div
        className={cn("text-[14px] font-semibold truncate", mono && "font-mono")}
        style={{ fontFamily: mono ? fontMono : fontDisplay, fontStretch: mono ? undefined : "82%", color: FG }}
      >
        {value}
      </div>
    </div>
  );
}

export function RepositoryCard({
  repo,
  index = 0,
  isSelected,
  onSelect,
  onIndex,
  onDelete,
  isDeleting = false,
}: RepositoryCardProps) {
  const { t, language } = useTranslation();
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [showDetailDialog, setShowDetailDialog] = useState(false);
  const formatDate = (d: string) =>
    new Intl.DateTimeFormat(language === "vi" ? "vi-VN" : "en-US", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(d));
  const statusConfig = STATUS_CONFIG[repo.status] ?? {
    icon: Clock, tone: FG_MUTED, label: repo.status, isActive: false,
  };
  const StatusIcon = statusConfig.icon;
  const isStatusActive  = statusConfig.isActive;
  const showProgressStrip = isStatusActive && statusConfig.showProgress !== false;

  // Progress comes from React Query cache (updated by the SSE hooks in the
  // repositories page). Smooth-animate locally when the value changes.
  const displayPercentage = repo.progress ?? 0;
  const [animatedProgress, setAnimatedProgress] = useState(displayPercentage);

  useEffect(() => {
    if (displayPercentage > animatedProgress) {
      const timer = setInterval(() => {
        setAnimatedProgress((prev: number) => {
          if (prev >= displayPercentage) {
            clearInterval(timer);
            return displayPercentage;
          }
          const diff = displayPercentage - prev;
          const step = Math.max(0.1, diff / 10);
          return prev + step;
        });
      }, 30);
      return () => clearInterval(timer);
    } else if (displayPercentage < animatedProgress) {
      setAnimatedProgress(displayPercentage);
    }
  }, [displayPercentage, animatedProgress]);

  const numLabel = String(index + 1).padStart(2, "0");

  return (
    <>
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: Math.min(index * 0.04, 0.4), ease: [0.16, 1, 0.3, 1] }}
        onClick={() => onSelect(repo)}
        className={cn(
          "group relative flex flex-col border cursor-pointer transition-all duration-200 rounded-[var(--radius)] overflow-hidden",
        )}
        style={{
          background: BG_ELEV,
          borderColor: isSelected ? ACCENT : HAIRLINE,
          color: FG,
          fontFamily: `"Recursive", system-ui, sans-serif`,
        }}
        whileHover={{ y: -2 }}
      >
        {/* Corner ornament */}
        <Plus
          className="absolute -top-2.5 -left-2.5 size-5 transition-colors"
          strokeWidth={1.5}
          style={{ color: isSelected ? ACCENT : FG }}
        />

        {/* Masthead bar — N° + status kicker */}
        <div
          className="flex items-baseline justify-between px-5 py-3 border-b"
          style={{ borderColor: HAIRLINE, fontFamily: fontMono, fontSize: 10, letterSpacing: "0.18em" }}
        >
          <span className="uppercase" style={{ color: FG_FAINT }}>N° {numLabel}</span>
          <span className="uppercase flex items-center gap-1.5" style={{ color: statusConfig.tone }}>
            <StatusIcon className={cn("size-3", isStatusActive && repo.status !== "pending" && "animate-spin")} />
            {statusConfig.label}
          </span>
        </div>

        {/* Body */}
        <div className="px-5 pt-5 pb-4 flex-1">
          {/* Repo name */}
          <div className="flex items-start justify-between gap-2 mb-3">
            <h3
              className="text-[clamp(1.15rem,1.8vw,1.5rem)] leading-[1.05] tracking-[-0.02em] font-bold truncate flex-1"
              style={{ fontFamily: fontDisplay, fontStretch: "84%", color: FG }}
              title={repo.name}
            >
              {repo.name}
            </h3>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7 shrink-0 -mt-1 -mr-1 opacity-0 group-hover:opacity-100 data-[state=open]:opacity-100 transition-opacity"
                  onClick={(e) => e.stopPropagation()}
                  style={{ color: FG_MUTED }}
                >
                  <MoreHorizontal className="size-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-44">
                {repo.status === "not_indexed" && (
                  <DropdownMenuItem
                    onClick={(e) => { e.stopPropagation(); onIndex(repo.id); }}
                    disabled={isStatusActive}
                    className="cursor-pointer"
                  >
                    <Play className="size-4 mr-2" />
                    {t("repositoryCard.index")}
                  </DropdownMenuItem>
                )}
                <DropdownMenuItem
                  onClick={(e) => { e.stopPropagation(); setShowDetailDialog(true); }}
                  className="cursor-pointer"
                >
                  <Info className="size-4 mr-2" />
                  {t("repositoryCard.viewDetails")}
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  variant="destructive"
                  onClick={(e) => { e.stopPropagation(); setShowDeleteDialog(true); }}
                  disabled={isDeleting || isStatusActive}
                  className="cursor-pointer"
                >
                  <Trash className="size-4 mr-2" />
                  {t("repositoryCard.delete")}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          {/* GitHub URL */}
          <a
            href={repo.git_url}
            target="_blank"
            rel="noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="inline-flex items-center gap-1.5 text-[11px] hover:underline truncate max-w-full"
            style={{ fontFamily: fontMono, color: FG_SUBTLE }}
          >
            <ExternalLink className="size-2.5 shrink-0" />
            <span className="truncate">{repo.git_url.replace(/^https?:\/\//, "")}</span>
          </a>

          {/* Progress strip — only when truly running (not pending/queued) */}
          {showProgressStrip && (
            <div className="mt-5 space-y-2">
              <Progress
                value={animatedProgress}
                className="h-[3px]"
                style={{
                  ["--progress-indicator-color" as any]: statusConfig.tone
                }}
                indicatorClassName="bg-[var(--progress-indicator-color,var(--primary))]"
              />
              <div
                className="flex items-center justify-between text-[10px] tracking-[0.16em] uppercase"
                style={{ fontFamily: fontMono, color: FG_SUBTLE }}
              >
                <span className="flex items-center gap-1.5">
                  <Loader2 className="size-3 animate-spin" />
                  {statusConfig.label}
                </span>
                <span className="tabular-nums" style={{ color: FG }}>
                  {Math.floor(animatedProgress)}%
                </span>
              </div>
            </div>
          )}

          {/* Queued indicator (pending only) */}
          {repo.status === "pending" && (
            <div className="mt-5 flex items-center gap-2 text-[10px] tracking-[0.14em] uppercase" style={{ fontFamily: fontMono, color: FG_FAINT }}>
              <Clock className="size-3" />
              <span>In queue</span>
            </div>
          )}
        </div>

        {/* Footer */}
        <div
          className="px-5 py-3 border-t flex items-center justify-between text-[10px] tracking-[0.18em] uppercase"
          style={{ borderColor: HAIRLINE, fontFamily: fontMono, color: FG_FAINT }}
        >
          <span className="flex items-center gap-1.5">
            <GitBranch className="size-3" />
            {repo.default_branch || "main"}
          </span>
          <span className="flex items-center gap-1 group-hover:gap-2 transition-all" style={{ color: isSelected ? ACCENT : FG_SUBTLE }}>
            Open <span aria-hidden>→</span>
          </span>
        </div>

        {/* Selected accent stripe */}
        {isSelected && (
          <span className="absolute top-0 left-0 bottom-0 w-1" style={{ background: ACCENT }} />
        )}
      </motion.div>

      <Dialog open={showDetailDialog} onOpenChange={setShowDetailDialog}>
        <DialogContent
          className="sm:max-w-[480px] rounded-xl p-0 gap-0 overflow-hidden"
          onClick={(e) => e.stopPropagation()}
          style={{ fontFamily: fontDisplay }}
        >
          <div className="p-6 pb-0">
            <div className="flex items-start gap-4">
              <div
                className="size-10 rounded-xl flex items-center justify-center shrink-0"
                style={{ background: `color-mix(in oklab, ${statusConfig.tone} 12%, transparent)` }}
              >
                <StatusIcon
                  className={cn("size-4", isStatusActive && repo.status !== "pending" && "animate-spin")}
                  style={{ color: statusConfig.tone }}
                />
              </div>
              <div className="min-w-0 flex-1">
                <DialogTitle
                  className="text-lg font-bold tracking-tight truncate"
                  style={{ fontFamily: fontDisplay, fontStretch: "84%", color: FG }}
                >
                  {repo.name}
                </DialogTitle>
                <DialogDescription asChild>
                  <div className="flex items-center gap-2.5 mt-1">
                    <span
                      className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium leading-none"
                      style={{ background: `color-mix(in oklab, ${statusConfig.tone} 15%, transparent)`, color: statusConfig.tone, fontFamily: fontMono }}
                    >
                      {statusConfig.label}
                    </span>
                    <span className="flex items-center gap-1" style={{ fontFamily: fontMono, fontSize: 11, color: FG_FAINT }}>
                      <GitBranch className="size-3" />
                      {repo.default_branch || "main"}
                    </span>
                  </div>
                </DialogDescription>
                {repo.fingerprint && (
                  <ProjectDetectionBadges fingerprint={repo.fingerprint} />
                )}
              </div>
            </div>

            <div
              className="mt-4 rounded-xl p-3.5 border"
              style={{ borderColor: HAIRLINE, background: `color-mix(in oklab, ${FG} 2%, transparent)` }}
            >
              <a
                href={repo.git_url}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-2.5 group"
              >
                <div
                  className="size-7 rounded-lg flex items-center justify-center shrink-0"
                  style={{ background: `color-mix(in oklab, ${statusConfig.tone} 10%, transparent)` }}
                >
                  <Github className="size-3.5" style={{ color: statusConfig.tone }} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="text-[13px] font-medium truncate" style={{ color: FG }}>
                    {repo.git_url.replace(/^https?:\/\//, "")}
                  </div>
                  <div className="text-[11px]" style={{ fontFamily: fontMono, color: FG_FAINT }}>
                    Open on GitHub →
                  </div>
                </div>
              </a>
            </div>

            {repo.fingerprint && (
              <ProjectInfoSection fingerprint={repo.fingerprint} />
            )}
          </div>

          <div className="p-6">
            <div
              className="grid grid-cols-2 rounded-xl overflow-hidden border"
              style={{ borderColor: HAIRLINE }}
            >
              <StatCell
                label="Created"
                value={formatDate(repo.created_at)}
                border="right"
              />
              <StatCell label="Updated" value={formatDate(repo.updated_at)} />
              <StatCell
                label="Default branch"
                value={repo.default_branch || "main"}
                border="right"
                borderTop
              />
              {repo.last_commit_hash ? (
                <StatCell
                  label="Last commit"
                  value={repo.last_commit_hash.slice(0, 7)}
                  borderTop
                  mono
                />
              ) : (
                <StatCell label="Last commit" value="—" borderTop />
              )}
            </div>
          </div>

          <div
            className="px-6 py-3.5 border-t flex items-center justify-between"
            style={{ borderColor: HAIRLINE, background: `color-mix(in oklab, ${FG} 1.5%, transparent)` }}
          >
            <code className="text-[10px] tracking-[0.12em]" style={{ fontFamily: fontMono, color: FG_FAINT }}>
              {repo.id.slice(0, 8)}…
            </code>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setShowDetailDialog(false)}
                className="h-8 text-[12px] rounded-lg"
                style={{ color: FG_MUTED }}
              >
                Close
              </Button>
              <Button
                size="sm"
                onClick={() => window.open(repo.git_url, "_blank")}
                className="h-8 text-[12px] rounded-lg gap-1.5 cursor-pointer"
              >
                <ExternalLink className="size-3.5" />
                Open on GitHub
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent onClick={(e) => e.stopPropagation()}>
          <AlertDialogHeader>
            <AlertDialogTitle style={{ fontFamily: fontDisplay, fontStretch: "82%", color: FG }}>
              {t("repositoryCard.deleteDialog.title")}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {t("repositoryCard.deleteDialog.confirmLine1")}{" "}
              <span className="font-medium" style={{ color: "var(--destructive)" }}>
                {t("repositoryCard.deleteDialog.cannotBeUndone")}
              </span>
              .
              {t("repositoryCard.deleteDialog.confirmLine2")}
              <strong style={{ color: FG }}> {repo.name}</strong>?
              {t("repositoryCard.deleteDialog.confirmLine3")}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel onClick={(e) => e.stopPropagation()} disabled={isDeleting}>
              {t("repositoryCard.deleteDialog.cancel")}
            </AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90 min-w-[100px]"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(repo.id);
                setShowDeleteDialog(false);
              }}
              disabled={isDeleting}
            >
              {isDeleting ? (
                <><Loader2 className="mr-2 h-4 w-4 animate-spin" />{t("repositoryCard.deleting")}</>
              ) : t("repositoryCard.deleteDialog.confirm")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
