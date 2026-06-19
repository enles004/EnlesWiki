"use client";

import { cn } from "@/libs/utils";
import { useWikiDocsContext } from "@/contexts/wiki-docs-context";
import { WikiDocSectionTOC } from "@/types/wiki.types";
import { motion, AnimatePresence } from "framer-motion";

interface WikiSectionNavProps {
  activeSlug: string | null;
  onSectionClick: (slug: string) => void;
}

export default function WikiSectionNav({
  activeSlug,
  onSectionClick,
}: WikiSectionNavProps) {
  const { docs } = useWikiDocsContext();
  if (!docs?.toc?.length) return null;

  const toc = docs.toc;
  const activeParentIdx = toc.findIndex(
    (s) => s.slug === activeSlug || s.children?.some((c) => c.slug === activeSlug),
  );

  return (
    <nav className="py-4 px-3">
      <p className="text-[10px] font-bold tracking-[0.18em] uppercase mb-4 px-2 text-muted-foreground/40">
        Contents
      </p>

      <div className="flex flex-col gap-0.5">
        {toc.map((section, idx) => (
          <ChapterItem
            key={section.id}
            section={section}
            sectionNum={idx + 1}
            isActiveParent={idx === activeParentIdx}
            activeSlug={activeSlug}
            onSectionClick={onSectionClick}
          />
        ))}
      </div>
    </nav>
  );
}

function ChapterItem({
  section,
  sectionNum,
  isActiveParent,
  activeSlug,
  onSectionClick,
}: {
  section: WikiDocSectionTOC;
  sectionNum: number;
  isActiveParent: boolean;
  activeSlug: string | null;
  onSectionClick: (slug: string) => void;
}) {
  const isSectionDirectlyActive = activeSlug === section.slug;
  const numLabel = String(sectionNum).padStart(2, "0");

  return (
    <div className="relative">

      {/* Section row */}
      <motion.button
        type="button"
        onClick={() => onSectionClick(section.slug)}
        className="w-full text-left flex items-center gap-3 pl-4 pr-3 py-2.5 rounded-md text-[13.5px] cursor-pointer"
        animate={{
          color: isActiveParent
            ? "var(--primary)"
            : "var(--foreground)",
          backgroundColor: isSectionDirectlyActive
            ? "oklch(from var(--primary) l c h / 0.07)"
            : "transparent",
        }}
        transition={{ duration: 0.15 }}
        whileHover={{
          backgroundColor: isSectionDirectlyActive
            ? "oklch(from var(--primary) l c h / 0.1)"
            : "oklch(from var(--foreground) l c h / 0.04)",
        }}
      >
        {/* Chapter number */}
        <motion.span
          className="shrink-0 tabular-nums font-mono text-[12px] font-bold"
          animate={{
            color: isActiveParent
              ? "var(--primary)"
              : "var(--foreground)",
          }}
          transition={{ duration: 0.15 }}
        >
          {numLabel}
        </motion.span>

        <span className={cn("truncate flex-1", isActiveParent && "font-medium")}>
          {section.title}
        </span>

        {/* Dot indicator */}
        <motion.span
          className="shrink-0 w-1.5 h-1.5 rounded-full"
          animate={{
            backgroundColor: isActiveParent
              ? "var(--primary)"
              : "var(--foreground)",
            scale: isActiveParent ? 1.2 : 1,
          }}
          transition={{ duration: 0.2 }}
        />
      </motion.button>

      {/* Subsections — animate height + fade */}
      <AnimatePresence initial={false}>
        {isActiveParent && section.children?.length ? (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.22, ease: [0.4, 0, 0.2, 1] }}
            className="overflow-hidden"
          >
            <div
              className="ml-4 pl-3 mt-0.5 mb-2 flex flex-col gap-0.5 border-l-2"
              style={{ borderColor: "var(--primary)" }}
            >
              {section.children.map((child, childIdx) => {
                const isChildActive = activeSlug === child.slug;
                return (
                  <motion.button
                    key={child.id}
                    type="button"
                    onClick={() => onSectionClick(child.slug)}
                    className="w-full text-left flex items-center gap-2 px-2 py-[6px] rounded text-[12.5px] cursor-pointer"
                    initial={{ x: -6, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    transition={{
                      duration: 0.18,
                      delay: childIdx * 0.04,
                      ease: "easeOut",
                    }}
                    style={{
                      color: isChildActive
                        ? "var(--primary)"
                        : "var(--foreground)",
                      background: isChildActive
                        ? "oklch(from var(--primary) l c h / 0.07)"
                        : "transparent",
                      fontWeight: isChildActive ? 500 : 400,
                    }}
                    whileHover={{
                      backgroundColor: isChildActive
                        ? "oklch(from var(--primary) l c h / 0.1)"
                        : "oklch(from var(--foreground) l c h / 0.04)",
                    }}
                  >
                    <motion.span
                      className="shrink-0 tabular-nums font-mono text-[11px]"
                      animate={{
                        color: isChildActive
                          ? "var(--primary)"
                          : "var(--foreground)",
                      }}
                      transition={{ duration: 0.15 }}
                    >
                      {sectionNum}.{childIdx + 1}
                    </motion.span>
                    <span className="truncate">{child.title}</span>
                  </motion.button>
                );
              })}
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
