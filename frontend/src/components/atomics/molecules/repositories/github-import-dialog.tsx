"use client";

import { useMemo, useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type { GitHubRepo } from "@/services/github.service";
import { useGithubRepos, useSyncGithubRepos } from "@/hooks/use-github-repositories";
import type { Repo } from "@/types/repo.types";
import {
  FolderGit,
  Search,
  Plus,
  RefreshCcw,
  Check,
  Globe,
  Lock,
  Star,
  Github,
  BookOpen,
} from "lucide-react";
import { useTranslation } from "@/i18n/use-translation";
import { cn } from "@/libs/utils";

type GitHubImportDialogProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onImport: (repo: GitHubRepo) => Promise<void>;
  indexedRepos: Repo[];
  isImporting: boolean;
};

const LANGUAGE_COLORS: Record<string, string> = {
  TypeScript: "bg-blue-500/10 text-blue-600 dark:text-blue-400",
  JavaScript: "bg-yellow-500/10 text-yellow-600 dark:text-yellow-400",
  Python: "bg-green-500/10 text-green-600 dark:text-green-400",
  Rust: "bg-orange-500/10 text-orange-600 dark:text-orange-400",
  Go: "bg-cyan-500/10 text-cyan-600 dark:text-cyan-400",
  Java: "bg-red-500/10 text-red-600 dark:text-red-400",
  Ruby: "bg-rose-500/10 text-rose-600 dark:text-rose-400",
  "C++": "bg-indigo-500/10 text-indigo-600 dark:text-indigo-400",
  "C#": "bg-purple-500/10 text-purple-600 dark:text-purple-400",
  PHP: "bg-violet-500/10 text-violet-600 dark:text-violet-400",
  Swift: "bg-orange-500/10 text-orange-600 dark:text-orange-400",
  Kotlin: "bg-teal-500/10 text-teal-600 dark:text-teal-400",
  Dart: "bg-sky-500/10 text-sky-600 dark:text-sky-400",
};

function getLangColor(lang: string | null): string {
  if (!lang) return "bg-muted/60 text-muted-foreground";
  return LANGUAGE_COLORS[lang] || "bg-muted/60 text-muted-foreground";
}

function formatStars(count: number): string {
  if (count >= 1000) return `${(count / 1000).toFixed(1)}k`;
  return String(count);
}

export function GitHubImportDialog({
  open,
  onOpenChange,
  onImport,
  indexedRepos,
  isImporting,
}: GitHubImportDialogProps) {
  const [search, setSearch] = useState("");
  const { t } = useTranslation();
  const { data: githubRepos, isLoading } = useGithubRepos(open);
  const syncMutation = useSyncGithubRepos();
  const repoCount = githubRepos?.length ?? 0;

  const indexedUrls = useMemo(() => {
    return new Set(indexedRepos.map((r) => r.git_url));
  }, [indexedRepos]);

  const filteredRepos = useMemo(() => {
    if (!githubRepos) return [];
    return githubRepos.filter(
      (repo) =>
        repo.name.toLowerCase().includes(search.toLowerCase()) ||
        repo.full_name.toLowerCase().includes(search.toLowerCase())
    );
  }, [githubRepos, search]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[640px] h-[68vh] flex flex-col p-0 gap-0 overflow-hidden rounded-xl">
        <div className="relative bg-gradient-to-b from-accent/5 to-background border-b border-border/40">
          <div className="p-5 pb-4">
            <div className="flex items-start justify-between gap-4 pr-8">
              <div className="flex items-center gap-3 min-w-0">
                <div className="size-9 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
                  <Github className="size-4.5 text-primary" />
                </div>
                <div className="min-w-0">
                  <DialogTitle className="text-[15px] font-semibold">
                    {t("repositories.syncFromGithub")}
                  </DialogTitle>
                  <DialogDescription className="text-[12px] mt-0.5">
                    {t("githubImport.description")}
                  </DialogDescription>
                </div>
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => syncMutation.mutate()}
                disabled={syncMutation.isPending}
                className="shrink-0 h-7 text-[12px] gap-1.5 rounded-lg cursor-pointer"
              >
                <RefreshCcw
                  className={cn(
                    "size-3",
                    syncMutation.isPending && "animate-spin"
                  )}
                />
                {syncMutation.isPending
                  ? "Syncing..."
                  : `Sync${repoCount > 0 ? ` (${repoCount})` : ""}`}
              </Button>
            </div>
            <div className="relative mt-3">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-3.5 text-muted-foreground" />
              <Input
                placeholder={t("githubImport.searchPlaceholder")}
                className="h-8 pl-9 text-[13px] rounded-lg bg-muted/30"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-5 pb-4 slim-scrollbar">
          {isLoading ? (
            <div className="space-y-1.5 pt-3">
              {[1, 2, 3, 4, 5].map((i) => (
                <div
                  key={i}
                  className="flex items-center gap-3 rounded-lg border border-border/20 p-3.5"
                  style={{ animationDelay: `${i * 0.08}s` }}
                >
                  <div className="size-8 rounded-md bg-accent/50 shrink-0 shimmer" />
                  <div className="flex-1 min-w-0 space-y-2">
                    <div className="flex items-center gap-2">
                      <div className="h-3.5 w-40 rounded shimmer" />
                      <div className="h-4 w-14 rounded-full shimmer" />
                      <div className="h-4 w-16 rounded-full shimmer" />
                    </div>
                    <div className="h-3 w-56 rounded shimmer" />
                    <div className="flex items-center gap-3">
                      <div className="h-3 w-32 rounded shimmer" />
                      <div className="h-3 w-16 rounded shimmer" />
                    </div>
                  </div>
                  <div className="h-7 w-16 rounded-md shimmer shrink-0" />
                </div>
              ))}
            </div>
          ) : filteredRepos.length > 0 ? (
            <div className="space-y-1.5 pt-3">
              {filteredRepos.map((repo) => {
                const isIndexed = indexedUrls.has(repo.html_url);
                return (
                  <div
                    key={repo.id}
                    className={cn(
                      "group flex items-center gap-3 rounded-lg border px-3.5 py-3 transition-all",
                      isIndexed
                        ? "border-border/20 bg-muted/20 opacity-70"
                        : "border-border/30 bg-card hover:border-border/60 hover:shadow-sm hover:bg-accent/20"
                    )}
                  >
                    <div className="size-8 rounded-md bg-muted/60 flex items-center justify-center shrink-0">
                      <FolderGit className="size-4 text-muted-foreground" />
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-[13px] font-medium truncate">
                          {repo.name}
                        </span>
                        <span
                          className={cn(
                            "inline-flex items-center gap-0.5 rounded-full px-1.5 py-0.5 text-[10px] font-medium leading-none shrink-0",
                            repo.private
                              ? "bg-amber-500/10 text-amber-600 dark:text-amber-400"
                              : "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
                          )}
                        >
                          {repo.private ? (
                            <Lock className="size-2.5" />
                          ) : (
                            <Globe className="size-2.5" />
                          )}
                          {repo.private ? "Private" : "Public"}
                        </span>
                        {repo.language && (
                          <span
                            className={cn(
                              "inline-flex items-center rounded-full px-1.5 py-0.5 text-[10px] font-medium leading-none shrink-0",
                              getLangColor(repo.language)
                            )}
                          >
                            <BookOpen className="size-2.5 mr-0.5" />
                            {repo.language}
                          </span>
                        )}
                      </div>
                      {repo.description && (
                        <p className="text-[12px] text-muted-foreground mt-0.5 truncate">
                          {repo.description}
                        </p>
                      )}
                      <div className="flex items-center gap-3 mt-1">
                        <span className="text-[11px] text-muted-foreground/60">
                          {repo.full_name}
                        </span>
                        {repo.stargazers_count > 0 && (
                          <span className="flex items-center gap-0.5 text-[11px] text-muted-foreground/60">
                            <Star className="size-3" />
                            {formatStars(repo.stargazers_count)}
                          </span>
                        )}
                      </div>
                    </div>

                    <Button
                      size="sm"
                      variant={isIndexed ? "ghost" : "default"}
                      disabled={isIndexed || isImporting}
                      onClick={() => onImport(repo)}
                      className={cn(
                        "shrink-0 h-7 text-[12px] gap-1.5 rounded-lg cursor-pointer transition-all",
                        isIndexed && "opacity-50"
                      )}
                    >
                      {isIndexed ? (
                        <>
                          <Check className="size-3" />
                          {t("githubImport.imported")}
                        </>
                      ) : (
                        <>
                          <Plus className="size-3" />
                          {t("githubImport.import")}
                        </>
                      )}
                    </Button>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-center pt-12">
              <div className="size-12 rounded-full bg-muted/50 flex items-center justify-center mb-4">
                <FolderGit className="size-5 text-muted-foreground/60" />
              </div>
              <p className="text-[14px] font-medium">{t("githubImport.noResults")}</p>
              <p className="text-[13px] text-muted-foreground mt-1">
                {t("githubImport.noResultsHint")}
              </p>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
