"use client";

import WikiDocsToc from "@/components/atomics/molecules/wiki-docs-toc";
import WikiSectionNav from "@/components/atomics/organisms/wiki-section-nav";
import WikiSearchDialog from "@/components/atomics/organisms/wiki-search-dialog";
import { useWikiDocsFull } from "@/hooks/use-wiki";
import { useRepositories } from "@/hooks/use-repositories";
import { Spinner } from "@/components/ui/spinner";
import { Progress } from "@/components/ui/progress";
import { useRef, useState, useEffect, useCallback } from "react";
import { BookOpen, History, Search, ArrowUp, Loader2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { WikiDocsProvider } from "@/contexts/wiki-docs-context";
import { WikiDocsFullResponse, WikiVersionItem, WikiDocSectionTOC } from "@/types/wiki.types";
import { navigateToSection, registerSlugNav, unregisterSlugNav } from "@/stores/wiki-navigation-store";
import { useRouter } from "next/navigation";

export default function WikiDocsLayout({
  children,
  repoName,
}: {
  children: React.ReactNode;
  repoName: string;
}) {
  const router = useRouter();
  const contentRef = useRef<HTMLDivElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const [scrollProgress, setScrollProgress] = useState(0);
  const [showBackTop, setShowBackTop] = useState(false);

  const { data: repos, isLoading: isLoadingRepos } = useRepositories();
  const repo = repos?.find(
    (r) =>
      r.name.toLowerCase().replace(/\s+/g, "-") ===
      repoName.toLowerCase().replace(/\s+/g, "-"),
  );
  const { data: docsData, isLoading } = useWikiDocsFull(repo?.id ?? null);

  const isRunning = repo && ["pending", "cloning", "scanning", "processing", "indexing", "wiki_generating"].includes(repo.status);
  const displayPercentage = repo?.progress ?? 0;
  const [animatedProgress, setAnimatedProgress] = useState(displayPercentage);

  useEffect(() => {
    if (!isRunning) return;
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
  }, [displayPercentage, animatedProgress, isRunning]);

  const [versions, setVersions] = useState<WikiVersionItem[]>([]);
  const [selectedVersion, setSelectedVersion] = useState<number | null>(null);
  const [versionDocs, setVersionDocs] = useState<WikiDocsFullResponse | null>(null);
  const [versionsOpen, setVersionsOpen] = useState(false);
  const versionsRef = useRef<HTMLDivElement>(null);
  const [activeSlug, setActiveSlug] = useState<string | null>(null);

  const [searchOpen, setSearchOpen] = useState(false);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!repo?.id) return;
    const { wikiService } = require("@/services/wiki.service");
    wikiService.getDocVersions(repo.id)
      .then((data: any) => {
        if (data && Array.isArray(data.versions)) {
          setVersions(data.versions);
        } else if (Array.isArray(data)) {
          setVersions(data);
        }
      })
      .catch(() => {});
  }, [repo?.id]);

  const handleVersionSelect = useCallback(async (version: number | null) => {
    setSelectedVersion(version);
    setVersionsOpen(false);
    if (version === null) {
      setVersionDocs(null);
      return;
    }
    if (!repo?.id) return;
    const { wikiService } = require("@/services/wiki.service");
    const data = await wikiService.getDocVersion(repo.id, version);
    setVersionDocs(data);
  }, [repo?.id]);

  useEffect(() => {
    if (!versionsOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (versionsRef.current && !versionsRef.current.contains(e.target as Node)) {
        setVersionsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [versionsOpen]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setSearchOpen(true);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const activeDocs = versionDocs || docsData;
  const isHistorical = selectedVersion !== null;

  // Auto-activate first section on initial load
  useEffect(() => {
    if (activeSlug === null && activeDocs?.toc?.length) {
      setActiveSlug(activeDocs.toc[0].slug);
    }
  }, [activeDocs, activeSlug]);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    const handleScroll = () => {
      const progress = el.scrollTop / (el.scrollHeight - el.clientHeight);
      setScrollProgress(Math.min(Math.max(progress, 0), 1));
      setShowBackTop(el.scrollTop > 300);
    };
    el.addEventListener("scroll", handleScroll);
    return () => el.removeEventListener("scroll", handleScroll);
  }, [repo?.id, activeDocs]);

  type SectionResult = { section: WikiDocSectionTOC; parent: WikiDocSectionTOC | null };
  const findSection = useCallback((toc: WikiDocSectionTOC[], slug: string, parent: WikiDocSectionTOC | null = null): SectionResult | null => {
    for (const s of toc) {
      if (s.slug === slug) return { section: s, parent };
      if (s.children?.length) {
        const found = findSection(s.children, slug, s);
        if (found) return found;
      }
    }
    return null;
  }, []);

  const handleSectionClick = useCallback((slug: string) => {
    setActiveSlug(slug);
    const data = activeDocs;
    if (data?.toc) {
      const result = findSection(data.toc, slug);
      if (result) {
        const { section, parent } = result;
        const parentSection = parent ?? section;
        const sectionNum = parentSection.order + 1;

        // Scroll the main content to top before navigating so the new
        // section doesn't inherit the previous scroll position.
        scrollRef.current?.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });

        if (parent) {
          // Subsection: URL uses dot notation — e.g. #1.1, #1.2
          const childIndex = parent.children?.findIndex((c) => c.slug === slug) ?? 0;
          const hash = `${sectionNum}.${childIndex + 1}`;
          window.history.replaceState(null, "", `#${hash}`);
          navigateToSection(sectionNum);
          setTimeout(() => {
            const contentEl = contentRef.current;
            if (!contentEl) return;
            const el = contentEl.querySelector(`[id="${slug}"], [id$="-${slug}"]`);
            if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
          }, 150);
        } else {
          // Parent section: plain number — e.g. #1, #2
          window.history.replaceState(null, "", `#${sectionNum}`);
          navigateToSection(sectionNum);
        }
        return;
      }
    }
    // Fallback — scroll to heading if already rendered
    scrollRef.current?.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
    const contentEl = contentRef.current;
    if (!contentEl) return;
    const headings = contentEl.querySelectorAll("h1, h2, h3, h4");
    for (const h of headings) {
      if ((h as HTMLElement).id.includes(slug) || (h as HTMLElement).id.startsWith(slug.replace(/-/g, "."))) {
        (h as HTMLElement).scrollIntoView({ behavior: "smooth", block: "start" });
        window.history.replaceState(null, "", `#${slug}`);
        return;
      }
    }
  }, [activeDocs, findSection, navigateToSection, contentRef, scrollRef]);

  // Register slug-based navigation so WikiDocPage's prev/next buttons
  // go through the same handleSectionClick flow (scroll to top, activate
  // sidebar section, update URL hash).
  useEffect(() => {
    registerSlugNav(handleSectionClick);
    return () => unregisterSlugNav();
  }, [handleSectionClick]);

  const fontDisplay = '"Recursive", system-ui, sans-serif';
  const fontEditorial = '"Recursive", system-ui, sans-serif';
  const fontMono = '"Recursive", ui-monospace, monospace';

  if (!mounted) {
    return (
      <div className="wiki-page flex h-full items-center justify-center">
        <Spinner className="size-8" />
      </div>
    );
  }

  if (!repo) {
    return (
      <div className="wiki-page flex h-full items-center justify-center">
        <p style={{ color: "var(--muted-foreground)", fontFamily: fontMono, fontSize: 12, letterSpacing: "0.18em", textTransform: "uppercase" }}>
          Repository not found
        </p>
      </div>
    );
  }

  if (isLoading || isLoadingRepos) {
    return (
      <div className="wiki-page flex h-full items-center justify-center">
        <Spinner className="size-8" />
      </div>
    );
  }

  const sections = activeDocs?.sections ?? [];

  if (sections.length === 0 && !isHistorical) {
    if (isRunning) {
      const statusDetails = (
        {
          pending: { label: "In Queue", desc: "Waiting for other repositories to finish indexing..." },
          cloning: { label: "Cloning Repository", desc: "Downloading source files from GitHub..." },
          scanning: { label: "Scanning Files", desc: "Analyzing project structure and file types..." },
          processing: { label: "Indexing Code", desc: "Extracting syntax trees and class/function structures..." },
          indexing: { label: "Indexing Code", desc: "Extracting syntax trees and class/function structures..." },
          wiki_generating: { label: "Generating Wiki Docs", desc: "Writing comprehensive docs with agent council..." },
        } as Record<string, { label: string; desc: string }>
      )[repo.status] ?? { label: "Processing", desc: "Preparing repository documentation..." };

      return (
        <div className="wiki-page flex h-full items-center justify-center p-6">
          <div className="max-w-[480px] w-full text-center">
            <div
              className="text-[10px] tracking-[0.24em] uppercase mb-5 animate-pulse"
              style={{ color: "var(--primary)", fontFamily: fontMono }}
            >
              § 01 — Processing
            </div>
            <h2
              className="text-[clamp(2.5rem,5vw,3.5rem)] leading-[0.95] tracking-[-0.035em] font-bold mb-4"
              style={{ fontFamily: fontDisplay, fontStretch: "80%", color: "var(--foreground)" }}
            >
              {statusDetails.label}
            </h2>
            <p
              className="text-[14px] leading-[1.6] mb-7 max-w-[36ch] mx-auto"
              style={{ color: "var(--muted-foreground)" }}
            >
              {statusDetails.desc}
            </p>
            
            <div className="mt-8 space-y-3 w-full max-w-[320px] mx-auto text-left">
              <Progress value={animatedProgress} className="h-[3px]" />
              <div
                className="flex items-center justify-between text-[10px] tracking-[0.16em] uppercase"
                style={{ fontFamily: fontMono, color: "color-mix(in oklab, var(--foreground) 60%, transparent)" }}
              >
                <span className="flex items-center gap-1.5">
                  <Loader2 className="size-3 animate-spin text-primary" />
                  Running
                </span>
                <span className="tabular-nums" style={{ color: "var(--foreground)" }}>
                  {Math.round(animatedProgress)}%
                </span>
              </div>
            </div>
          </div>
        </div>
      );
    }

    return (
      <div className="wiki-page flex h-full items-center justify-center p-6">
        <div className="max-w-[480px] text-center">
          <div
            className="text-[10px] tracking-[0.24em] uppercase mb-5"
            style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)", fontFamily: fontMono }}
          >
            § 01 — No docs yet
          </div>
          <h2
            className="text-[clamp(2.5rem,5vw,3.5rem)] leading-[0.95] tracking-[-0.035em] font-bold mb-4"
            style={{ fontFamily: fontDisplay, fontStretch: "80%", color: "var(--foreground)" }}
          >
            Nothing
            <br />
            <span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontWeight: 400 }}>generated</span> yet.
          </h2>
          <p
            className="text-[14px] leading-[1.6] mb-7 max-w-[36ch] mx-auto"
            style={{ color: "var(--muted-foreground)" }}
          >
            {repo.status === "not_indexed" || repo.status === "failed"
              ? "This repository has not been indexed yet. Go to the repositories page to start indexing."
              : "Wiki documentation for this repository has not been generated. Start the LLM pipeline to build it."}
          </p>
          <button
            onClick={async () => {
              if (repo.status === "not_indexed" || repo.status === "failed") {
                router.push("/repositories");
                return;
              }
              const { wikiService } = await import("@/services/wiki.service");
              await wikiService.generateDocs(repo.id);
            }}
            className="group relative inline-flex items-center gap-3 px-5 py-3 rounded-[var(--radius)] text-[12px] tracking-[0.16em] uppercase"
            style={{
              background: "var(--foreground)",
              color: "var(--background)",
              fontFamily: fontMono,
            }}
          >
            <BookOpen className="size-4" />
            <span>
              {repo.status === "not_indexed" || repo.status === "failed"
                ? "Go to Repositories"
                : "Generate Documentation"}
            </span>
            <span
              className="absolute -top-1.5 -right-1.5 h-3 w-3 rounded-sm"
              style={{ background: "var(--primary)" }}
            />
          </button>
        </div>
      </div>
    );
  }

  return (
    <WikiDocsProvider
      docs={activeDocs ?? null}
      repoName={repoName}
      repoId={repo.id}
      isHistoricalVersion={isHistorical}
      selectedVersion={selectedVersion}
    >
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.25, ease: "easeOut" }}
        className="wiki-page flex h-full min-w-0"
      >
        {/* Section nav */}
        <div className="hidden lg:flex flex-col w-[240px] shrink-0 border-r border-wiki-border/30">
          <div className="sticky top-0 h-screen overflow-y-auto no-scrollbar">
            <WikiSectionNav
              activeSlug={activeSlug}
              onSectionClick={handleSectionClick}
            />
          </div>
        </div>
        <div className="flex-1 min-w-0 flex flex-col px-8">
          {activeDocs && (
            <div
              className="flex items-center justify-between gap-2 px-12 pt-6 pb-3 mx-12 border-b"
              style={{ borderColor: "var(--border)", fontFamily: fontMono }}
            >
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setSearchOpen(true)}
                  className="group inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[10px] tracking-[0.18em] uppercase rounded-[var(--radius)] border transition-colors cursor-pointer"
                  style={{
                    borderColor: "var(--border)",
                    color: "var(--muted-foreground)",
                    background: "transparent",
                  }}
                >
                  <Search className="size-3" />
                  <span>Search</span>
                  <kbd
                    className="hidden sm:inline-flex items-center px-1.5 py-0.5 text-[9px] rounded-sm tabular-nums"
                    style={{
                      background: "color-mix(in oklab, var(--foreground) 8%, transparent)",
                      color: "var(--muted-foreground)",
                    }}
                  >
                    ⌘K
                  </kbd>
                </button>
                {versions.length > 0 && (
                  <div className="relative" ref={versionsRef}>
                    <button
                      onClick={() => setVersionsOpen(!versionsOpen)}
                      className="group inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[10px] tracking-[0.18em] uppercase rounded-[var(--radius)] border transition-colors cursor-pointer"
                      style={{
                        borderColor: "var(--border)",
                        color: "var(--muted-foreground)",
                        background: "transparent",
                      }}
                    >
                      <History className="size-3" />
                      <span>{selectedVersion ? `v${selectedVersion}` : "Latest"}</span>
                      {selectedVersion === null && (
                        <span
                          className="inline-flex items-center text-[9px] tracking-[0.16em] px-1.5 py-0.5 rounded-sm"
                          style={{ background: "var(--primary)", color: "var(--primary-foreground)" }}
                        >
                          LIVE
                        </span>
                      )}
                    </button>
                    <AnimatePresence>
                      {versionsOpen && (
                        <motion.div
                          initial={{ opacity: 0, scale: 0.95, y: -4 }}
                          animate={{ opacity: 1, scale: 1, y: 0 }}
                          exit={{ opacity: 0, scale: 0.95, y: -4 }}
                          transition={{ duration: 0.15, ease: "easeOut" }}
                          className="absolute top-full left-0 mt-1 w-64 rounded-[var(--radius)] border shadow-lg z-50 overflow-hidden"
                          style={{
                            background: "var(--card)",
                            borderColor: "var(--border)",
                          }}
                        >
                        <div
                          className="px-3 py-2 text-[10px] tracking-[0.22em] uppercase border-b"
                          style={{
                            borderColor: "var(--border)",
                            color: "color-mix(in oklab, var(--foreground) 42%, transparent)",
                          }}
                        >
                          ─── Versions
                        </div>
                        <button
                          onClick={() => handleVersionSelect(null)}
                          className="w-full text-left px-3 py-2.5 text-[12px] flex items-center justify-between transition-colors hover:bg-[color-mix(in_oklab,var(--foreground)_6%,transparent)]"
                          style={{ color: "var(--foreground)" }}
                        >
                          <span className="font-medium">Latest</span>
                          {!selectedVersion && (
                            <span
                              className="inline-flex items-center text-[9px] tracking-[0.16em] px-1.5 py-0.5 rounded-sm"
                              style={{ background: "var(--primary)", color: "var(--primary-foreground)" }}
                            >
                              LIVE
                            </span>
                          )}
                        </button>
                        {versions.map((v) => (
                          <button
                            key={v.version}
                            onClick={() => handleVersionSelect(v.version)}
                            className="w-full text-left px-3 py-2 text-[11px] flex items-center justify-between transition-colors hover:bg-[color-mix(in_oklab,var(--foreground)_6%,transparent)]"
                            style={{ color: "var(--foreground)", fontFamily: fontMono }}
                          >
                            <span className="tabular-nums">
                              v{v.version} · {new Date(v.generated_at).toLocaleDateString()}
                            </span>
                            <span className="tabular-nums" style={{ color: "var(--muted-foreground)" }}>
                              {v.section_count}§
                            </span>
                          </button>
                        ))}
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                )}
              </div>
              <div
                className="text-[10px] tracking-[0.18em] uppercase hidden md:block"
                style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)" }}
              >
                {repoName} · Wiki
              </div>
            </div>
          )}
          {/* Reading progress bar */}
          <div className="relative h-0.5 shrink-0">
            <div
              className="h-full transition-[width] duration-150 ease-out rounded-full"
              style={{
                width: `${scrollProgress * 100}%`,
                background: "var(--primary)",
              }}
            />
          </div>

          <div
            ref={scrollRef}
            className="flex-1 min-w-0 overflow-y-auto no-scrollbar"
          >
            <div
              className="max-w-[720px] mx-auto px-12 py-14 wiki-prose"
              ref={contentRef}
            >
              {children}
            </div>
          </div>

          {/* Back to top */}
          <AnimatePresence>
            {showBackTop && (
              <motion.button
                initial={{ opacity: 0, scale: 0.8, y: 10 }}
                animate={{ opacity: 1, scale: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.8, y: 10 }}
                transition={{ duration: 0.15, ease: "easeOut" }}
                onClick={() => scrollRef.current?.scrollTo({ top: 0, behavior: "smooth" })}
                className="fixed bottom-6 right-6 z-50 flex items-center justify-center size-9 rounded-full border shadow-lg transition-all hover:scale-105 hover:shadow-xl"
                style={{
                  background: "var(--card)",
                  borderColor: "var(--border)",
                  color: "var(--foreground)",
                }}
              >
                <ArrowUp className="size-4" />
              </motion.button>
            )}
          </AnimatePresence>
        </div>
        <div className="hidden xl:flex flex-col w-[240px] shrink-0">
          <div className="sticky top-0 h-screen overflow-y-auto border-l border-wiki-border/40">
            <WikiDocsToc contentRef={contentRef} scrollRef={scrollRef} />
          </div>
        </div>
      </motion.div>
      <WikiSearchDialog
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
        onNavigate={handleSectionClick}
      />
    </WikiDocsProvider>
  );
}
