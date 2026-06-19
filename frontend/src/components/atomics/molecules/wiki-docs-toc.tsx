"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { cn } from "@/libs/utils";
import { useTranslation } from "@/i18n/use-translation";
import { useWikiDocsContext } from "@/contexts/wiki-docs-context";
import { RefreshCw } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface TocItem {
  id: string;
  text: string;
  level: number;
}

export default function WikiDocsToc({
  contentRef,
  scrollRef,
}: {
  contentRef: React.RefObject<HTMLDivElement | null>;
  scrollRef: React.RefObject<HTMLDivElement | null>;
}) {
  const { t } = useTranslation();
  const { repoId, isHistoricalVersion } = useWikiDocsContext();
  const [regeneratingSlug, setRegeneratingSlug] = useState<string | null>(null);
  const [items, setItems] = useState<TocItem[]>([]);
  const [activeId, setActiveId] = useState("");
  // Suppress IntersectionObserver updates while a click-scroll is in progress
  const isScrollingRef = useRef(false);
  const scrollTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const extractHeadings = useCallback(() => {
    const container = contentRef.current;
    if (!container) return [];
    const headings = container.querySelectorAll("h1, h2, h3, h4");
    const tocItems: TocItem[] = [];
    headings.forEach((h) => {
      const el = h as HTMLElement;
      const id = el.id;
      if (!id) return;
      const level = id.split(".").length - 1;
      // Only keep top 2 levels
      if (level <= 1) tocItems.push({ id, text: el.textContent || "", level });
    });
    return tocItems;
  }, [contentRef]);

  useEffect(() => {
    const container = contentRef.current;
    if (!container) return;
    setItems(extractHeadings());
    const observer = new MutationObserver(() => setItems(extractHeadings()));
    observer.observe(container, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, [contentRef, extractHeadings]);

  useEffect(() => {
    if (items.length === 0) return;
    const container = contentRef.current;
    const scrollContainer = scrollRef.current;
    if (!container || !scrollContainer) return;
    const headings = Array.from(
      container.querySelectorAll("h1, h2, h3, h4") as NodeListOf<HTMLElement>,
    ).filter((h) => h.id);
    if (!headings.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        // Skip updates triggered by a programmatic click-scroll
        if (isScrollingRef.current) return;
        let closest: { id: string; top: number } | null = null;
        for (const entry of entries) {
          if (entry.isIntersecting) {
            const top = entry.target.getBoundingClientRect().top - 80;
            if (!closest || top < closest.top) {
              closest = { id: entry.target.id, top };
            }
          }
        }
        if (closest) setActiveId(closest.id);
      },
      { root: scrollContainer, rootMargin: "-80px 0px -65% 0px", threshold: 0 },
    );
    headings.forEach((h) => observer.observe(h));
    return () => observer.disconnect();
  }, [contentRef, items, scrollRef]);

  const handleClick = (e: React.MouseEvent<HTMLAnchorElement>, id: string) => {
    e.preventDefault();

    // Immediately set active and lock observer
    setActiveId(id);
    isScrollingRef.current = true;
    if (scrollTimerRef.current) clearTimeout(scrollTimerRef.current);

    history.replaceState(null, "", `#${id}`);
    const container = contentRef.current;
    const scrollContainer = scrollRef.current;
    if (!container || !scrollContainer) {
      isScrollingRef.current = false;
      return;
    }
    const target = container.querySelector(`#${CSS.escape(id)}`) as HTMLElement;
    if (!target) {
      isScrollingRef.current = false;
      return;
    }
    const offset =
      scrollContainer.scrollTop +
      target.getBoundingClientRect().top -
      scrollContainer.getBoundingClientRect().top -
      80;
    scrollContainer.scrollTo({ top: offset, behavior: "smooth" });

    // Unlock observer after scroll completes (~600ms)
    scrollTimerRef.current = setTimeout(() => {
      isScrollingRef.current = false;
    }, 650);
  };

  if (items.length === 0) return null;

  return (
    <div className="px-4 py-6">
      <p className="text-[10px] font-bold tracking-[0.18em] uppercase mb-4 px-1 text-muted-foreground/40">
        {t("wikiDocs.onThisPage")}
      </p>

      <nav className="flex flex-col gap-0.5 max-h-[60vh] overflow-y-auto no-scrollbar">
        {items.map((item) => {
          const isActive = activeId === item.id;
          const isH1 = item.level === 0;

          return (
            <div
              key={item.id}
              className={cn("group relative flex items-center", !isH1 && "pl-3")}
            >
              {/* Active indicator bar */}
              <AnimatePresence>
                {isActive && (
                  <motion.div
                    className="absolute left-0 top-[10%] bottom-[10%] w-[2px] rounded-full"
                    style={{ background: "var(--primary)" }}
                    initial={{ scaleY: 0, opacity: 0 }}
                    animate={{ scaleY: 1, opacity: 1 }}
                    exit={{ scaleY: 0, opacity: 0 }}
                    transition={{ duration: 0.18, ease: "easeOut" }}
                  />
                )}
              </AnimatePresence>

              <motion.a
                href={`#${item.id}`}
                data-toc-id={item.id}
                onClick={(e) => handleClick(e, item.id)}
                className={cn(
                  "flex-1 min-w-0 leading-6 py-[5px] px-2 rounded-md cursor-pointer",
                  isH1 ? "text-[13px]" : "text-[12px]",
                )}
                animate={{
                  color: isActive ? "var(--primary)" : "var(--foreground)",
                  backgroundColor: isActive
                    ? "oklch(from var(--primary) l c h / 0.07)"
                    : "transparent",
                  fontWeight: isActive ? 500 : 400,
                  opacity: 1,
                }}
                whileHover={{
                  backgroundColor: isActive
                    ? "oklch(from var(--primary) l c h / 0.1)"
                    : "oklch(from var(--foreground) l c h / 0.04)",
                  opacity: 1,
                }}
                transition={{ duration: 0.15 }}
              >
                <span className="truncate block">{item.text}</span>
              </motion.a>

            </div>
          );
        })}
      </nav>
    </div>
  );
}
