"use client";

import { useState, useEffect, useRef, useMemo, useCallback } from "react";
import { Search, FileText, X, ChevronRight } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useWikiDocsContext } from "@/contexts/wiki-docs-context";
import type { WikiDocSectionFull, WikiDocSectionTOC } from "@/types/wiki.types";

const fontMono = '"Recursive", ui-monospace, monospace';

interface SearchResultMeta {
  slug: string;
  title: string;
  excerpt: string;
  matchStart: number;
  matchEnd: number;
}

interface WikiSearchDialogProps {
  open: boolean;
  onClose: () => void;
  onNavigate: (sectionSlug: string) => void;
}

function highlightExcerpt(text: string, matchStart: number, matchEnd: number): { before: string; match: string; after: string } {
  const before = text.slice(0, matchStart);
  const match = text.slice(matchStart, matchEnd);
  const after = text.slice(matchEnd);
  return { before, match, after };
}

function findParentLabels(
  toc: WikiDocSectionTOC[],
  targetSlug: string,
): string[] {
  for (const node of toc) {
    if (node.slug === targetSlug) return [];
    if (node.children) {
      for (const child of node.children) {
        if (child.slug === targetSlug) return [node.title];
        if (child.children) {
          for (const grandchild of child.children) {
            if (grandchild.slug === targetSlug) return [node.title, child.title];
          }
        }
      }
    }
  }
  return [];
}

export default function WikiSearchDialog({
  open,
  onClose,
  onNavigate,
}: WikiSearchDialogProps) {
  const { docs } = useWikiDocsContext();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResultMeta[]>([]);
  const [activeIdx, setActiveIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const itemRefs = useRef<(HTMLButtonElement | null)[]>([]);

  const parentCache = useMemo(() => {
    if (!docs?.toc) return new Map<string, string[]>();
    const map = new Map<string, string[]>();
    const walk = (nodes: WikiDocSectionTOC[]) => {
      for (const node of nodes) {
        if (node.children) {
          for (const child of node.children) {
            map.set(child.slug, [node.title]);
            if (child.children) {
              for (const gc of child.children) {
                map.set(gc.slug, [node.title, child.title]);
              }
            }
          }
        }
      }
    };
    walk(docs.toc);
    return map;
  }, [docs?.toc]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setResults([]);
      setActiveIdx(0);
      requestAnimationFrame(() => inputRef.current?.focus());
    }
  }, [open]);

  useEffect(() => {
    if (!query.trim() || !docs?.sections) {
      setResults([]);
      return;
    }

    const timer = setTimeout(() => {
      const q = query.toLowerCase().trim();
      const terms = q.split(/\s+/).filter(Boolean);
      const found: SearchResultMeta[] = [];

      for (const section of docs.sections) {
        const contentLower = section.content_markdown.toLowerCase();
        const titleLower = section.title.toLowerCase();

        const titleMatch = terms.every((t) => titleLower.includes(t));
        const contentMatch = terms.every((t) => contentLower.includes(t));

        if (!titleMatch && !contentMatch) continue;

        const firstTerm = terms[0];
        let matchIdx = contentLower.indexOf(firstTerm);
        if (matchIdx === -1) matchIdx = 0;

        const context = 70;
        const start = Math.max(0, matchIdx - context);
        const end = Math.min(
          section.content_markdown.length,
          matchIdx + q.length + context,
        );
        let excerpt = section.content_markdown.slice(start, end);
        if (start > 0) excerpt = "..." + excerpt;
        if (end < section.content_markdown.length) excerpt += "...";

        const actualMatchStart = start > 0
          ? matchIdx - start + 3
          : matchIdx - start;
        const actualMatchEnd = actualMatchStart + q.length;

        found.push({
          slug: section.slug,
          title: section.title,
          excerpt,
          matchStart: Math.max(0, actualMatchStart),
          matchEnd: Math.min(excerpt.length, actualMatchEnd),
        });
      }

      found.sort((a, b) => {
        const aTitle = a.title.toLowerCase().includes(q) ? 0 : 1;
        const bTitle = b.title.toLowerCase().includes(q) ? 0 : 1;
        return aTitle - bTitle || a.matchStart - b.matchStart;
      });

      setResults(found);
      setActiveIdx(0);
    }, 200);

    return () => clearTimeout(timer);
  }, [query, docs]);

  itemRefs.current = results.map((_, i) => itemRefs.current[i] ?? null);

  const navigateTo = useCallback(
    (slug: string) => {
      onNavigate(slug);
      onClose();
    },
    [onNavigate, onClose],
  );

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
        return;
      }

      if (results.length === 0) return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIdx((prev) => {
          const next = Math.min(prev + 1, results.length - 1);
          itemRefs.current[next]?.scrollIntoView({ block: "nearest" });
          return next;
        });
      }

      if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIdx((prev) => {
          const next = Math.max(prev - 1, 0);
          itemRefs.current[next]?.scrollIntoView({ block: "nearest" });
          return next;
        });
      }

      if (e.key === "Enter" && results[activeIdx]) {
        e.preventDefault();
        navigateTo(results[activeIdx].slug);
      }
    },
    [results, activeIdx, onClose, navigateTo],
  );

  useEffect(() => {
    if (!open) return;
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, handleKeyDown]);

  if (!open) return null;

  const hasResults = query.trim().length > 0;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[12vh]">
      {/* Frosted backdrop */}
      <motion.div
        className="fixed inset-0"
        style={{ background: "oklch(from var(--background) l c h / 0.6)" }}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
      />

      {/* Dialog */}
      <motion.div
        className="relative w-full max-w-xl rounded-[var(--radius)]"
        style={{
          background: "var(--card)",
          border: "1px solid var(--border)",
        }}
        initial={{ opacity: 0, y: -20, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: -12, scale: 0.97 }}
        transition={{ duration: 0.2, ease: "easeOut" }}
      >
        {/* Search input bar */}
        <div
          className="relative flex items-center gap-3 px-5 py-4 border-b"
          style={{ borderColor: "color-mix(in oklab, var(--foreground) 8%, transparent)" }}
        >
          <Search className="size-4 shrink-0" style={{ color: "var(--muted-foreground)" }} />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search documentation..."
            className="flex-1 bg-transparent text-[14px] outline-none"
            style={{ color: "var(--foreground)", fontFamily: fontMono }}
          />

          {/* Clear button */}
          <AnimatePresence>
            {query.length > 0 && (
              <motion.button
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.8 }}
                transition={{ duration: 0.12 }}
                onClick={() => setQuery("")}
                className="shrink-0 p-1 rounded-sm cursor-pointer"
                style={{ color: "var(--muted-foreground)" }}
              >
                <X className="size-3.5" />
              </motion.button>
            )}
          </AnimatePresence>

          <kbd
            className="hidden sm:inline-flex items-center gap-0.5 px-2 py-0.5 text-[10px] rounded-sm tabular-nums shrink-0"
            style={{
              fontFamily: fontMono,
              color: "var(--muted-foreground)",
              background: "color-mix(in oklab, var(--foreground) 6%, transparent)",
              border: "1px solid color-mix(in oklab, var(--foreground) 10%, transparent)",
            }}
          >
            ESC
          </kbd>
        </div>

        {/* Results */}
        <AnimatePresence mode="wait">
          {hasResults && (
            <motion.div
              key="results-panel"
              ref={listRef}
              className="max-h-80 overflow-y-auto overflow-x-hidden"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.15, ease: "easeOut" }}
            >
              {/* Results count */}
              <div
                className="sticky top-0 z-10 flex items-center justify-between px-5 py-2 text-[10px] uppercase tracking-[0.18em]"
                style={{
                  color: "var(--muted-foreground)",
                  fontFamily: fontMono,
                  background: "color-mix(in oklab, var(--card) 92%, var(--background))",
                  borderBottom: "1px solid color-mix(in oklab, var(--foreground) 6%, transparent)",
                }}
              >
                <span>
                  {results.length} result{results.length !== 1 ? "s" : ""}
                </span>
                <span>use ↑↓ to navigate</span>
              </div>

              {results.length === 0 ? (
                <div className="px-5 py-10 text-center">
                  <p
                    className="text-[13px]"
                    style={{ color: "var(--muted-foreground)", fontFamily: fontMono }}
                  >
                    No results for{" "}
                    <span className="font-medium" style={{ color: "var(--foreground)" }}>
                      &ldquo;{query}&rdquo;
                    </span>
                  </p>
                  <p
                    className="mt-1.5 text-[11px]"
                    style={{ color: "color-mix(in oklab, var(--foreground) 35%, transparent)", fontFamily: fontMono }}
                  >
                    Try different keywords or browse the sidebar
                  </p>
                </div>
              ) : (
                <div className="py-2">
                  {results.map((result, i) => {
                    const hl = highlightExcerpt(
                      result.excerpt,
                      result.matchStart,
                      result.matchEnd,
                    );
                    const isActive = i === activeIdx;
                    const parents = parentCache.get(result.slug) ?? findParentLabels(docs?.toc ?? [], result.slug);

                    return (
                      <motion.button
                        key={result.slug}
                        ref={(el) => { itemRefs.current[i] = el; }}
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.15, delay: i * 0.03 }}
                        onClick={() => navigateTo(result.slug)}
                        onMouseEnter={() => setActiveIdx(i)}
                        className="relative w-full text-left px-5 py-3.5 cursor-pointer transition-colors"
                        style={{
                          background: isActive
                            ? "color-mix(in oklab, var(--primary) 8%, transparent)"
                            : "transparent",
                        }}
                      >
                        {/* Active indicator */}
                        <AnimatePresence>
                          {isActive && (
                            <motion.div
                              className="absolute left-0 top-[10%] bottom-[10%] w-[2.5px] rounded-r-full"
                              style={{ background: "var(--primary)" }}
                              layoutId="activeIndicator"
                              initial={{ scaleY: 0 }}
                              animate={{ scaleY: 1 }}
                              exit={{ scaleY: 0 }}
                              transition={{ duration: 0.12 }}
                            />
                          )}
                        </AnimatePresence>

                        {/* Title row */}
                        <div className="flex items-center gap-2 mb-1">
                          <FileText
                            className="size-3 shrink-0"
                            style={{ color: isActive ? "var(--primary)" : "var(--muted-foreground)" }}
                          />
                          <span
                            className="text-[13px] font-medium truncate"
                            style={{
                              color: "var(--foreground)",
                              fontFamily: fontMono,
                            }}
                          >
                            {result.title}
                          </span>
                        </div>

                        {/* Parent breadcrumb */}
                        {parents.length > 0 && (
                          <div className="flex items-center gap-1 mb-1.5 ml-5">
                            {parents.map((p, pi) => (
                              <span
                                key={pi}
                                className="flex items-center gap-1 text-[10px] uppercase tracking-[0.12em]"
                                style={{
                                  color: "color-mix(in oklab, var(--foreground) 35%, transparent)",
                                  fontFamily: fontMono,
                                }}
                              >
                                {pi > 0 && (
                                  <ChevronRight className="size-2.5" style={{ color: "color-mix(in oklab, var(--foreground) 20%, transparent)" }} />
                                )}
                                {p}
                              </span>
                            ))}
                          </div>
                        )}

                        {/* Excerpt with highlight */}
                        <p className="ml-5 text-[12px] leading-relaxed line-clamp-2">
                          <span style={{ color: "color-mix(in oklab, var(--foreground) 55%, transparent)" }}>
                            {hl.before}
                          </span>
                          <mark
                            className="rounded-sm px-0.5"
                            style={{
                              background: isActive
                                ? "color-mix(in oklab, var(--primary) 30%, transparent)"
                                : "color-mix(in oklab, var(--primary) 18%, transparent)",
                              color: isActive ? "var(--primary)" : "var(--foreground)",
                            }}
                          >
                            {hl.match}
                          </mark>
                          <span style={{ color: "color-mix(in oklab, var(--foreground) 55%, transparent)" }}>
                            {hl.after}
                          </span>
                        </p>
                      </motion.button>
                    );
                  })}
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {/* Empty state (no query) */}
        {!hasResults && (
          <motion.div
            key="empty-hint"
            className="px-5 py-10 text-center"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ delay: 0.08 }}
          >
            <div className="inline-flex items-center justify-center size-10 rounded-full mb-3"
              style={{
                background: "color-mix(in oklab, var(--foreground) 4%, transparent)",
              }}
            >
              <Search className="size-4" style={{ color: "var(--muted-foreground)" }} />
            </div>
            <p
              className="text-[12px] tracking-[0.12em]"
              style={{ color: "color-mix(in oklab, var(--foreground) 35%, transparent)", fontFamily: fontMono }}
            >
              Type to search through all documentation sections
            </p>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
}
