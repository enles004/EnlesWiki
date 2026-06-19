"use client";

import { useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { Loader2, MessageSquare, ArrowUpRight, X } from "lucide-react";

import { useRepositories, repositoriesKeys } from "@/hooks/use-repositories";
import { useRepoWsProgress } from "@/hooks/use-repo-ws-progress";
import { useActiveStreamStore } from "@/stores/active-stream-store";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { showSuccess, showError } from "@/libs/toast";
import { buildRepoUrl } from "@/libs/utils";
import { Repo } from "@/types/repo.types";

/** Statuses for which an ingestion/wiki job is still in flight. */
const ACTIVE_STATUSES = [
  "pending",
  "cloning",
  "scanning",
  "processing",
  "indexing",
  "wiki_generating",
];

/** Friendly per-status label shown in the floating card. */
const STATUS_LABELS: Record<string, string> = {
  pending: "Queued",
  cloning: "Cloning repository",
  scanning: "Scanning files",
  processing: "Indexing code",
  indexing: "Indexing code",
  wiki_generating: "Generating wiki docs",
};

/**
 * Headless per-repo SSE tracker.
 *
 * Owns the EventSource for a single active repo: pushes live progress into the
 * React Query cache (so repo cards stay in sync) and fires a toast when the
 * job finishes or fails. Renders nothing.
 */
function RepoSseTracker({ repo }: { repo: Repo }) {
  const queryClient = useQueryClient();
  const notified = useRef(false);

  useRepoWsProgress(
    repo.id,
    true,
    (data) => {
      queryClient.setQueryData<Repo[]>(repositoriesKeys.list(), (old) =>
        old?.map((r) =>
          r.id === repo.id
            ? {
                ...r,
                ...(data.percentage !== undefined && {
                  progress: data.percentage,
                }),
                status: (data.status as Repo["status"]) || r.status,
              }
            : r,
        ),
      );
      if (data.type === "error" && !notified.current) {
        notified.current = true;
        showError("Indexing failed", `${repo.name}: ${data.message ?? "unknown error"}`);
      }
    },
    () => {
      if (!notified.current) {
        notified.current = true;
        showSuccess("Indexing complete", repo.name);
      }
      queryClient.invalidateQueries({ queryKey: repositoriesKeys.all });
      queryClient.invalidateQueries({ queryKey: ["wiki-docs"] });
    },
  );

  return null;
}

/** An ingestion job row inside the activity card. Clicking opens the repos page. */
function IngestionRow({ repo, onOpen }: { repo: Repo; onOpen: () => void }) {
  const pct = Math.max(0, Math.min(100, Math.round(repo.progress ?? 0)));
  const label = STATUS_LABELS[repo.status] ?? "Processing…";

  return (
    <div
      role="button"
      onClick={onOpen}
      className="group flex cursor-pointer flex-col gap-1.5 rounded-md -mx-1 px-1 py-0.5 hover:bg-accent/10 transition-colors"
    >
      <div className="flex items-center gap-2">
        <Loader2 className="size-3 shrink-0 animate-spin text-primary" />
        <span className="text-[12px] font-medium truncate flex-1 text-foreground">
          {repo.name}
        </span>
        <ArrowUpRight className="size-3 shrink-0 text-muted-foreground/40 group-hover:text-foreground transition-colors" />
        <span className="text-[10px] tabular-nums text-muted-foreground">{pct}%</span>
      </div>
      <div className="h-1 w-full overflow-hidden rounded-full bg-border/60">
        <div
          className="h-full rounded-full bg-primary transition-[width] duration-500 ease-out"
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-[10px] text-muted-foreground/80">{label}</span>
    </div>
  );
}

/** A chat-generation row inside the activity card. */
function ChatRow({
  streamId,
  sessionId,
  onOpen,
  onDismiss,
}: {
  streamId: string;
  sessionId?: string;
  onOpen?: () => void;
  onDismiss: () => void;
}) {
  return (
    <div
      className="group flex items-center gap-2 rounded-md -mx-1 px-1 py-0.5 hover:bg-accent/10 transition-colors"
      role={onOpen ? "button" : undefined}
      onClick={onOpen}
      style={{ cursor: onOpen ? "pointer" : "default" }}
    >
      <MessageSquare className="size-3 shrink-0 text-primary" />
      <Loader2 className="size-3 shrink-0 animate-spin text-primary" />
      <span className="text-[12px] font-medium flex-1 truncate text-foreground">
        Generating answer…
      </span>
      {onOpen && (
        <ArrowUpRight className="size-3 shrink-0 text-muted-foreground/50 group-hover:text-foreground transition-colors" />
      )}
      <button
        onClick={(e) => {
          e.stopPropagation();
          onDismiss();
        }}
        className="p-0.5 rounded hover:bg-muted/60 transition-colors shrink-0"
        aria-label="Dismiss"
      >
        <X className="size-3 text-muted-foreground/50" />
      </button>
      {/* keep streamId referenced for keying upstream */}
      <span className="hidden">{streamId}</span>
      <span className="hidden">{sessionId}</span>
    </div>
  );
}

/**
 * Global activity dock.
 *
 * Mounted once in the authenticated layout so it survives navigation between
 * tabs. It shows two kinds of in-flight work in one top-right card:
 *   1. Repository ingestion/wiki jobs (SSE per active repo, + completion toast).
 *   2. Chat answer generation streams (from the global active-stream-store),
 *      so an answer streaming in one session stays visible after the user
 *      navigates to another tab.
 *
 * Ingestion rows are hidden on the repositories page (cards already show them);
 * a chat row is hidden while the user is actively viewing that exact session.
 */
export function IngestionDock() {
  const pathname = usePathname();
  const router = useRouter();
  const activeRepo = useActiveRepo();
  const { data: repos } = useRepositories();

  const streams = useActiveStreamStore((s) => s.streams);
  const clearStream = useActiveStreamStore((s) => s.clearStream);

  const activeIngestions = (repos ?? []).filter((r) =>
    ACTIVE_STATUSES.includes(r.status),
  );
  const onReposPage = pathname?.startsWith("/repositories") ?? false;
  const onSearchPage = pathname?.startsWith("/search") ?? false;

  // Show chat streams once the user has navigated away from the search page
  // (while on /search they already see the answer streaming live there).
  const chatStreams = onSearchPage
    ? []
    : Object.values(streams).filter((s) => s.status === "streaming");

  const ingestionRows = onReposPage ? [] : activeIngestions;
  const showCard = ingestionRows.length > 0 || chatStreams.length > 0;
  const totalCount = ingestionRows.length + chatStreams.length;

  return (
    <>
      {/* SSE for ingestion runs on every page so events aren't missed. */}
      {activeIngestions.map((r) => (
        <RepoSseTracker key={r.id} repo={r} />
      ))}

      <AnimatePresence>
        {showCard && (
          <motion.div
            initial={{ opacity: 0, y: -12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -12, scale: 0.98 }}
            transition={{ duration: 0.25, ease: "easeOut" }}
            className="fixed right-4 top-4 z-[60] w-72 rounded-xl border border-border/60 bg-card/95 p-3.5 shadow-lg backdrop-blur-md"
          >
            <div className="mb-2.5 flex items-center gap-2">
              <span className="relative flex size-2">
                <span className="absolute inline-flex size-full animate-ping rounded-full bg-primary/60" />
                <span className="relative inline-flex size-2 rounded-full bg-primary" />
              </span>
              <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                {totalCount > 1 ? `${totalCount} active` : "Active"}
              </span>
            </div>

            <div className="flex flex-col gap-3">
              {ingestionRows.map((r) => (
                <IngestionRow
                  key={r.id}
                  repo={r}
                  onOpen={() => router.push("/repositories")}
                />
              ))}
              {chatStreams.map((s) => {
                // Deep-link back to the chat using the repo stored on the stream
                // (falls back to the currently active repo if unset).
                const repoName = s.repoName ?? activeRepo?.name;
                const onOpen = repoName
                  ? () =>
                      router.push(
                        buildRepoUrl(
                          "/search",
                          repoName,
                          s.sessionId ? { session: s.sessionId } : undefined,
                        ),
                      )
                  : undefined;
                return (
                  <ChatRow
                    key={s.id}
                    streamId={s.id}
                    sessionId={s.sessionId}
                    onOpen={onOpen}
                    onDismiss={() => clearStream(s.sessionId || s.id)}
                  />
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
