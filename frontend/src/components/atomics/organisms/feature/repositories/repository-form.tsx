"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { motion, useInView, useMotionValue, animate as motionAnimate } from "framer-motion";
import { useRef } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { ScrollArea } from "@/components/ui/scroll-area";
import { GitHubLinkDialog } from "@/components/atomics/molecules/repositories/github-link-dialog";
import { GitHubImportDialog } from "@/components/atomics/molecules/repositories/github-import-dialog";
import { RepositoryCard } from "@/components/atomics/molecules/repositories/repository-card";
import { GitHubRepo } from "@/services/github.service";
import { useRepoStore } from "@/stores/repo-store";
import { FolderGit, Plus, RefreshCcw, Search, ArrowUpRight } from "lucide-react";
import { Repo } from "@/types/repo.types";
import { useMe } from "@/hooks/use-me";
import { useRepositories, useAddRepoFromGithub, useDeleteRepository, useReindexRepository } from "@/hooks/use-repositories";
import { useTranslation } from "@/i18n/use-translation";
import { cn, buildRepoUrl } from "@/libs/utils";

/* ────────────────────────────────────────────────────────────────────────────
   REPOSITORIES — Swiss-Editorial product page
   Theme tokens (works across default, cafein, dracula, solarized, github, hc).
   ──────────────────────────────────────────────────────────────────────────── */

const BG_ELEV = "var(--card)";
const FG = "var(--foreground)";
const FG_MUTED = "var(--muted-foreground)";
const FG_SUBTLE = "color-mix(in oklab, var(--foreground) 60%, transparent)";
const FG_FAINT = "color-mix(in oklab, var(--foreground) 42%, transparent)";
const HAIRLINE = "var(--border)";
const HAIRLINE_SOFT = "color-mix(in oklab, var(--foreground) 9%, transparent)";
const INV_BG = "var(--foreground)";
const INV_FG = "var(--background)";
const ACCENT = "var(--primary)";
const ACCENT_FG = "var(--primary-foreground)";

const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontEditorial = `"Recursive", system-ui, sans-serif`;
const fontMono = `"Recursive", ui-monospace, monospace`;

const RUNNING_STATUSES = ["cloning", "scanning", "processing", "indexing", "wiki_generating"] as const;



/* ─── Section marker (editorial-style) ────────────────────────────────────── */
function SectionMarker({ number, label, right }: { number: string; label: string; right?: React.ReactNode }) {
    return (
        <div className="flex items-end justify-between mb-6 pb-3 border-b" style={{ borderColor: HAIRLINE, fontFamily: fontMono }}>
            <div className="flex items-baseline gap-4">
                <span className="text-[11px] tracking-[0.2em] uppercase" style={{ color: FG_FAINT }}>§ {number}</span>
                <span className="text-[12px] tracking-[0.18em] uppercase font-medium" style={{ color: FG }}>{label}</span>
            </div>
            {right && (
                <span className="text-[11px] tracking-[0.18em] uppercase hidden sm:inline" style={{ color: FG_FAINT }}>{right}</span>
            )}
        </div>
    );
}

/* ─── Count-up numeral ────────────────────────────────────────────────────── */
function CountUp({ to, duration = 1.0 }: { to: number; duration?: number }) {
    const ref = useRef<HTMLSpanElement>(null);
    const isInView = useInView(ref, { once: true, margin: "-30px" });
    const mv = useMotionValue(0);
    const [val, setVal] = useState(0);

    useEffect(() => {
        if (!isInView) return;
        const controls = motionAnimate(mv, to, {
            duration,
            ease: [0.16, 1, 0.3, 1],
            onUpdate: (v) => setVal(v),
        });
        return controls.stop;
    }, [isInView, to, duration, mv]);

    return <span ref={ref} className="tabular-nums">{Math.round(val).toLocaleString("en-US")}</span>;
}

/* ─── Stat tile ───────────────────────────────────────────────────────────── */
function StatTile({ value, label, accent }: { value: number; label: string; accent?: boolean }) {
    return (
        <div className="flex flex-col py-3">
            <span
                className="text-[clamp(2rem,4.5vw,3.5rem)] leading-none font-bold tabular-nums"
                style={{ fontFamily: fontDisplay, fontStretch: "82%", color: accent ? ACCENT : FG }}
            >
                <CountUp to={value} />
            </span>
            <span className="mt-2 text-[10px] uppercase tracking-[0.22em]" style={{ fontFamily: fontMono, color: FG_SUBTLE }}>
                {label}
            </span>
        </div>
    );
}


export default function RepositoriesForm() {
    const router = useRouter();
    const { t } = useTranslation();
    const { selectedRepoId, setSelectedRepo } = useRepoStore();
    const [showLinkDialog, setShowLinkDialog] = useState(false);
    const [search, setSearch] = useState("");

    const { data: me, isLoading: isLoadingMe } = useMe();
    const { data: repos = [], isLoading: isLoadingRepos } = useRepositories();

    const addRepoFromGithubMutation = useAddRepoFromGithub();
    const reindexRepoMutation = useReindexRepository();
    const deleteRepoMutation = useDeleteRepository();

    const [showImportDialog, setShowImportDialog] = useState(false);

    const handleAddRepo = async (githubRepo: GitHubRepo) => {
        await addRepoFromGithubMutation.mutateAsync({
            payload: {
                name: githubRepo.name,
                git_url: githubRepo.html_url,
                default_branch: githubRepo.default_branch,
            }
        });
    };

    const handleSelectRepo = (repo: Repo) => {
        setSelectedRepo(repo);
        router.push(buildRepoUrl("/search", repo.name));
    };

    const handleLinkSuccess = () => {
        setShowLinkDialog(false);
    };

    const isLoading = isLoadingMe || isLoadingRepos;
    const hasGithubLinked = me?.has_github_linked ?? false;

    const filteredRepos = useMemo(() => {
        if (!search.trim()) return repos;
        const q = search.toLowerCase();
        return repos.filter((r) => r.name.toLowerCase().includes(q));
    }, [repos, search]);

    const indexedCount  = repos.filter((r) => r.status === "indexed" || r.status === "completed").length;
    const failedCount   = repos.filter((r) => r.status === "failed").length;
    /** Repos actively being processed (not just waiting in queue). */
    const runningRepos  = repos.filter((r) => (RUNNING_STATUSES as readonly string[]).includes(r.status));
    /** Repos waiting for the global lock to be released. */
    const queuedRepos   = repos.filter((r) => r.status === "pending");
    const activeCount   = runningRepos.length + queuedRepos.length;


    return (
        <div className="h-full flex flex-col" style={{ color: FG, fontFamily: "\"Recursive\", system-ui, sans-serif" }}>
            {isLoading ? (
                <div className="flex-1 flex items-center justify-center">
                    <div className="flex flex-col items-center gap-3">
                        <Spinner className="size-6" />
                        <p className="text-[11px] tracking-[0.2em] uppercase" style={{ fontFamily: fontMono, color: FG_SUBTLE }}>
                            {t("common.loading")}
                        </p>
                    </div>
                </div>
            ) : repos.length > 0 ? (
                <ScrollArea className="flex-1">
                    <div className="px-6 md:px-10 lg:px-14 pt-8 pb-16 max-w-[1400px] mx-auto w-full">
                        {/* ─── §01 — INVENTORY ──────────────────────────────────── */}
                        <SectionMarker
                            number="01"
                            label="Inventory"
                            right={
                                <>
                                    <span>{repos.length} total</span>
                                    <span className="mx-2">·</span>
                                    <span>indexed nightly</span>
                                </>
                            }
                        />

                        {/* Hero row: oversized title + stats */}
                        <div className="grid grid-cols-12 gap-4 lg:gap-6 mb-12 lg:mb-16">
                            <div className="col-span-12 lg:col-span-7">
                                <motion.h1
                                    initial={{ opacity: 0, y: 12 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                                    className="text-[clamp(2.5rem,5.5vw,4.5rem)] leading-[0.95] tracking-[-0.035em] font-bold"
                                    style={{ fontFamily: fontDisplay, fontStretch: "80%", color: FG }}
                                >
                                    Every repo,
                                    <br />
                                    <span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontWeight: 400, color: "var(--primary)" }}>in one</span> place.
                                </motion.h1>
                            </div>
                            <div className="col-span-12 lg:col-span-5 grid grid-cols-4 gap-4 lg:gap-6 self-end">
                                <StatTile value={repos.length} label="Total" />
                                <StatTile value={indexedCount} label="Indexed" accent />
                                <StatTile value={activeCount} label="Active" accent={activeCount > 0} />
                                <StatTile value={failedCount} label="Failed" />
                            </div>
                        </div>

                        {/* ─── Action bar ──────────────────────────────────────── */}
                        <div className="flex flex-col md:flex-row items-stretch md:items-center gap-3 mb-12 pb-6 border-b" style={{ borderColor: HAIRLINE }}>
                            <div className="flex-1 max-w-md relative">
                                <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-3.5" style={{ color: FG_FAINT }} />
                                <Input
                                    value={search}
                                    onChange={(e) => setSearch(e.target.value)}
                                    placeholder={t("githubImport.searchPlaceholder")}
                                    className="h-10 pl-9 text-[13px] rounded-[var(--radius)] border-[var(--border)] bg-[var(--card)] focus:bg-[var(--background)] focus:border-[var(--ring)]"
                                    style={{ fontFamily: fontMono }}
                                />
                            </div>
                            <div className="flex items-center gap-2 md:ml-auto" style={{ fontFamily: fontMono }}>
                                {hasGithubLinked && (
                                    <Button
                                        variant="outline"
                                        onClick={() => setShowImportDialog(true)}
                                        className="h-10 rounded-[var(--radius)] gap-2 text-[12px] tracking-[0.14em] uppercase border-[var(--border)] hover:bg-[var(--card)]"
                                        style={{ fontFamily: fontMono }}
                                    >
                                        <RefreshCcw className="size-3.5" />
                                        <span className="hidden sm:inline">{t("repositories.syncFromGithub")}</span>
                                    </Button>
                                )}
                                {!hasGithubLinked && (
                                    <Button
                                        onClick={() => setShowLinkDialog(true)}
                                        className="group h-10 rounded-[var(--radius)] gap-2 text-[12px] tracking-[0.14em] uppercase relative"
                                        style={{ background: INV_BG, color: INV_FG, fontFamily: fontMono }}
                                    >
                                        <Plus className="size-3.5" />
                                        <span className="hidden sm:inline">{t("repositories.linkGithubAccount")}</span>
                                        <span className="absolute -top-1 -right-1 h-2 w-2 rounded-sm" style={{ background: ACCENT }} />
                                    </Button>
                                )}
                            </div>
                        </div>

                        {/* ─── §02 — REPOSITORIES GRID ─────────────────────────── */}
                        <SectionMarker
                            number="02"
                            label="Repositories"
                            right={
                                <span>
                                    {filteredRepos.length} {search.trim() ? "matching" : "in index"}
                                </span>
                            }
                        />

                        {filteredRepos.length > 0 ? (
                            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                                {filteredRepos.map((repo, idx) => (
                                    <RepositoryCard
                                        key={repo.id}
                                        repo={repo}
                                        index={idx}
                                        isSelected={selectedRepoId === repo.id}
                                        onSelect={handleSelectRepo}
                                        onIndex={(id) => reindexRepoMutation.mutate(id)}
                                        onDelete={(id) => deleteRepoMutation.mutate(id)}
                                        isDeleting={deleteRepoMutation.isPending}
                                    />
                                ))}
                            </div>
                        ) : (
                            <div className="flex flex-col items-center justify-center py-20 text-center">
                                <div
                                    className="text-[clamp(2rem,4.5vw,3.5rem)] leading-none font-bold mb-4"
                                    style={{ fontFamily: fontDisplay, fontStretch: "82%", color: FG_FAINT }}
                                >
                                    Nothing matches.
                                </div>
                                <p className="text-[13px] max-w-[40ch]" style={{ color: FG_MUTED }}>
                                    No repository name contains{" "}
                                    <span style={{ fontFamily: fontEditorial, fontStyle: "italic" }}>&ldquo;{search}&rdquo;</span>.
                                </p>
                            </div>
                        )}
                    </div>
                </ScrollArea>
            ) : (
                /* ─── EMPTY STATE (editorial) ────────────────────────────────── */
                <div className="flex-1 flex items-center justify-center p-6">
                    <motion.div
                        initial={{ opacity: 0, y: 16 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6 }}
                        className="max-w-[440px] text-center"
                    >
                        <div
                            className="text-[11px] tracking-[0.24em] uppercase mb-6"
                            style={{ fontFamily: fontMono, color: FG_FAINT }}
                        >
                            § 01 — Empty state
                        </div>
                        <h2
                            className="text-[clamp(2.5rem,5vw,4rem)] leading-[0.95] tracking-[-0.035em] font-bold mb-5"
                            style={{ fontFamily: fontDisplay, fontStretch: "80%", color: FG }}
                        >
                            No repos<br />
                            <span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontWeight: 400 }}>yet.</span>
                        </h2>
                        <p className="text-[14px] leading-[1.6] mb-8" style={{ color: FG_MUTED }}>
                            {hasGithubLinked
                                ? t("repositories.empty.linked")
                                : t("repositories.empty.notLinked")}
                        </p>
                        <div className="flex flex-col gap-3 items-center">
                            {hasGithubLinked ? (
                                <Button
                                    onClick={() => setShowImportDialog(true)}
                                    className="group relative w-full max-w-[280px] h-11 px-6 rounded-[var(--radius)] justify-between text-[12px] tracking-[0.16em] uppercase"
                                    style={{ background: INV_BG, color: INV_FG, fontFamily: fontMono }}
                                >
                                    <span className="flex items-center gap-2">
                                        <RefreshCcw className="size-4" />
                                        {t("repositories.syncFromGithub")}
                                    </span>
                                    <ArrowUpRight className="size-4 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
                                    <span className="absolute -top-1.5 -right-1.5 h-3 w-3 rounded-sm" style={{ background: ACCENT }} />
                                </Button>
                            ) : (
                                <Button
                                    onClick={() => setShowLinkDialog(true)}
                                    className="group relative w-full max-w-[280px] h-11 px-6 rounded-[var(--radius)] justify-between text-[12px] tracking-[0.16em] uppercase"
                                    style={{ background: INV_BG, color: INV_FG, fontFamily: fontMono }}
                                >
                                    <span className="flex items-center gap-2">
                                        <Plus className="size-4" />
                                        {t("repositories.linkGithubAccount")}
                                    </span>
                                    <ArrowUpRight className="size-4 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
                                    <span className="absolute -top-1.5 -right-1.5 h-3 w-3 rounded-sm" style={{ background: ACCENT }} />
                                </Button>
                            )}
                            <span className="flex items-center gap-2 text-[10px] tracking-[0.2em] uppercase mt-2" style={{ fontFamily: fontMono, color: FG_FAINT }}>
                                <FolderGit className="size-3" />
                                Tree-sitter · Neo4j · Qdrant
                            </span>
                        </div>
                    </motion.div>
                </div>
            )}

            <GitHubLinkDialog
                open={showLinkDialog}
                onOpenChange={setShowLinkDialog}
                onSuccess={handleLinkSuccess}
            />

            <GitHubImportDialog
                open={showImportDialog}
                onOpenChange={setShowImportDialog}
                onImport={(repo) => handleAddRepo(repo)}
                indexedRepos={repos}
                isImporting={addRepoFromGithubMutation.isPending}
            />
        </div>
    );
}
