"use client";

import { useEffect, useMemo, useRef, useState, cloneElement, type ComponentPropsWithoutRef, type ReactNode, type ReactElement } from "react";
import { AnimatePresence, motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { FileCode2, Bird } from "lucide-react";
import { cn } from "@/libs/utils";
import type { Citation } from "@/types/chat.types";
import type { PipelineState } from "@/types/pipeline.types";
import { MermaidDiagram } from "@/components/ui/mermaid-diagram";
import { CodeBlock as SharedCodeBlock } from "@/components/atomics/organisms/shared/code-block";

interface MarkdownRendererProps {
  content: string;
  className?: string;
  citations?: Citation[];
  onCitationClick?: (citationIndex: number) => void;
  isGenerating?: boolean;
  pipelineState?: PipelineState;
}

// Elegant French waiting phrases shown instead of a flat "Working…".
const WORKING_PHRASES = [
  "Réflexion en cours…",
  "Un instant, je vous prie…",
  "Esquisse de la réponse…",
  "Consultation des archives…",
  "Tissage des idées…",
  "Contemplation du code…",
  "Lecture entre les lignes…",
  "Assemblage des fragments…",
  "Recherche de l'élégance…",
  "Méditation algorithmique…",
  "Exploration des profondeurs…",
  "Déchiffrage des mystères…",
  "Composition de la symphonie…",
  "L'inspiration arrive…",
  "Façonnage de la pensée…",
  "Voyage au cœur du code…",
  "Distillation du savoir…",
  "Orchestration des agents…",
  "Murmures de la machine…",
  "Alchimie des données…",
  "Promenade dans les sources…",
  "La plume se prépare…",
];

function useFancyWorkingPhrase(active: boolean): string {
  const [idx, setIdx] = useState(() =>
    Math.floor(Math.random() * WORKING_PHRASES.length)
  );
  useEffect(() => {
    if (!active) return;
    const timer = setInterval(() => {
      setIdx((prev) => {
        const next = Math.floor(Math.random() * WORKING_PHRASES.length);
        return next === prev ? (next + 1) % WORKING_PHRASES.length : next;
      });
    }, 2800);
    return () => clearInterval(timer);
  }, [active]);
  return WORKING_PHRASES[idx];
}

function getGeminiStatus(stepName: string, label: string): string {
  const stepLower = stepName.toLowerCase();
  if (stepLower.includes("understand")) return "Analyzing query…";
  if (stepLower.includes("planning") || stepLower.includes("plan")) return "Planning orchestration…";
  if (stepLower.includes("zed") || stepLower.includes("retrieve")) return "Retrieving codebase context…";
  if (stepLower.includes("gnar") || stepLower.includes("relation") || stepLower.includes("graph")) return "Traversing graph context…";
  if (stepLower.includes("tris") || stepLower.includes("wiki")) return "Reading project documentation…";
  if (stepLower.includes("sett") || stepLower.includes("review")) return "Reviewing answer quality…";
  if (stepLower.includes("shen") || stepLower.includes("verify")) return "Verifying factual claims…";
  if (stepLower.includes("hwei") || stepLower.includes("diagram") || stepLower.includes("illustrate")) return "Designing architecture diagram…";
  if (stepLower.includes("zoe") || stepLower.includes("search")) return "Searching external sources…";
  if (stepLower.includes("synthesiz") || stepLower.includes("draft") || stepLower.includes("compos")) return "Synthesizing response…";
  return label;
}


type PreProps = ComponentPropsWithoutRef<"pre"> & { children?: ReactNode };

function PreBlock({ children }: PreProps) {
  // Intercept ```mermaid blocks and render as visual diagram inline
  const firstChild = Array.isArray(children) ? children[0] : children;
  let language: string | null = null;
  if (
    firstChild &&
    typeof firstChild === "object" &&
    "props" in (firstChild as object)
  ) {
    const childProps = (firstChild as ReactElement<{ className?: string; children?: ReactNode }>).props;
    if (childProps?.className?.includes("language-mermaid")) {
      const code = extractCodeText(childProps.children).trim();
      if (code) return <MermaidDiagram chart={code} />;
    }
    const match = childProps?.className?.match(/language-(\w+)/);
    if (match) language = match[1];
  }

  const codeText = extractCodeText(children);

  return <SharedCodeBlock code={codeText} language={language ?? undefined} />;
}

function extractCodeText(node: ReactNode): string {
  if (typeof node === "string") return node;
  if (typeof node === "number") return String(node);
  if (!node) return "";
  if (Array.isArray(node)) return node.map(extractCodeText).join("");
  if (typeof node === "object" && "props" in node) {
    return extractCodeText((node as { props: { children?: ReactNode } }).props.children);
  }
  return "";
}

type CodeProps = ComponentPropsWithoutRef<"code"> & { children?: ReactNode; className?: string };

function CodeBlock({ className, children, ...props }: CodeProps) {
  const isInline = !className;
  if (isInline) {
    return (
      <code className="rounded bg-muted px-1.5 py-0.5 text-sm font-mono" {...props}>
        {children}
      </code>
    );
  }
  return (
    <code className={className} {...props}>
      {children}
    </code>
  );
}

function CitationBadge({ citation, onClick }: { citation: Citation; onClick?: () => void }) {
  const label = citation.file_path.length > 22
    ? "\u2026" + citation.file_path.slice(-21)
    : citation.file_path;
  return (
    <button
      onClick={onClick}
      className="inline-flex items-center gap-1 px-1.5 py-0.5 mx-0.5 rounded-md bg-muted/80 text-[11px] font-medium text-foreground/70 hover:bg-accent hover:text-foreground transition-colors cursor-pointer align-middle border border-border/30"
    >
      <FileCode2 className="size-3 shrink-0" />
      <span className="truncate max-w-[120px]">{label}</span>
      {citation.start_line != null && (
        <span className="shrink-0 opacity-50">:{citation.start_line}</span>
      )}
    </button>
  );
}

let _globalCitationKey = 0;

function parseTextWithCitations(
  text: string,
  citations: Citation[] | undefined,
  onCitationClick: ((index: number) => void) | undefined,
): ReactNode[] {
  if (!citations || !onCitationClick) return [text];

  const parts: ReactNode[] = [];
  const regex = /\[(\d+)\]/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = regex.exec(text)) !== null) {
    const before = text.slice(lastIndex, match.index);
    if (before) parts.push(before);

    const num = parseInt(match[1], 10);
    const citationIndex = num - 1;

    if (citationIndex >= 0 && citationIndex < citations.length) {
      parts.push(
        <CitationBadge
          key={`cit-${_globalCitationKey++}`}
          citation={citations[citationIndex]}
          onClick={() => onCitationClick(citationIndex)}
        />
      );
    } else {
      parts.push(match[0]);
    }

    lastIndex = regex.lastIndex;
  }

  const remaining = text.slice(lastIndex);
  if (remaining) parts.push(remaining);

  return parts;
}

const REMARK_PLUGINS = [remarkGfm];

function processChildren(
  children: ReactNode,
  citations: Citation[] | undefined,
  onCitationClick: ((index: number) => void) | undefined,
): ReactNode {
  if (!citations || !onCitationClick) return children;

  if (Array.isArray(children)) {
    return children.flatMap((child) => {
      const processed = processChildren(child, citations, onCitationClick);
      return processed ?? [];
    });
  }

  if (typeof children === "string") {
    return parseTextWithCitations(children, citations, onCitationClick);
  }

  if (typeof children === "object" && children !== null && "props" in children) {
    const element = children as ReactElement<{ children?: ReactNode }>;
    if (element.props && element.props.children) {
      return cloneElement(element, {
        ...element.props,
        children: processChildren(element.props.children, citations, onCitationClick),
      });
    }
  }

  return children;
}

const STATIC_COMPONENTS = {
  pre: PreBlock,
  code: CodeBlock,
};

/**
 * During streaming, an incomplete ```mermaid block (no closing ```) renders as
 * raw text and causes a visible flash. This function detects that case and:
 *  - returns the content up to the opening fence (safe to render)
 *  - signals hasPendingMermaid=true so a spinner can be shown instead
 */
function splitOnIncompleteMermaid(
  content: string,
  isGenerating: boolean
): { safe: string; hasPendingMermaid: boolean } {
  if (!isGenerating) return { safe: content, hasPendingMermaid: false };

  // Find the last ```mermaid opening
  const fenceOpen = "\n```mermaid";
  const openIdx = content.lastIndexOf(fenceOpen);
  if (openIdx === -1) return { safe: content, hasPendingMermaid: false };

  // Check if there is a closing ``` after it
  const afterOpen = content.slice(openIdx + fenceOpen.length);
  const isClosed = /\n```(\s|$)/.test(afterOpen);
  if (isClosed) return { safe: content, hasPendingMermaid: false };

  // Incomplete block — cut content here and show spinner
  return { safe: content.slice(0, openIdx), hasPendingMermaid: true };
}

export function MarkdownRenderer({
  content,
  className,
  citations,
  onCitationClick,
  isGenerating,
  pipelineState,
}: MarkdownRendererProps) {
  const hasCitations = !!citations && !!onCitationClick;
  const citationsRef = useRef(citations);
  const onClickRef = useRef(onCitationClick);
  // eslint-disable-next-line react-hooks/refs
  citationsRef.current = citations;
  // eslint-disable-next-line react-hooks/refs
  onClickRef.current = onCitationClick;

  // Prevent raw mermaid code flash during streaming
  const { safe: displayContent, hasPendingMermaid } = useMemo(
    () => splitOnIncompleteMermaid(content, !!isGenerating),
    [content, isGenerating]
  );

  const components = useMemo(() => ({
    ...STATIC_COMPONENTS,
    a: ({ href, children, ...props }: ComponentPropsWithoutRef<"a"> & { children?: ReactNode }) => {
      if (href?.startsWith("#wiki:")) {
        const slug = href.replace("#wiki:", "");
        return (
          <a
            href={`/wiki#${slug}`}
            className="text-primary underline decoration-primary/30 hover:decoration-primary transition-colors inline-flex items-center gap-1"
            {...props}
          >
            📖 {children}
          </a>
        );
      }
      return <a href={href} className="text-primary hover:underline" target="_blank" rel="noopener noreferrer" {...props}>{children}</a>;
    },
    p: ({ children, ...props }: ComponentPropsWithoutRef<"p"> & { children?: ReactNode }) => {
      if (!hasCitations) return <p {...props}>{children}</p>;
      return <p {...props}>{processChildren(children, citationsRef.current, onClickRef.current)}</p>;
    },
    li: ({ children, ...props }: ComponentPropsWithoutRef<"li"> & { children?: ReactNode }) => {
      if (!hasCitations) return <li {...props}>{children}</li>;
      return <li {...props}>{processChildren(children, citationsRef.current, onClickRef.current)}</li>;
    },
  }), [hasCitations]);

  const fancyPhrase = useFancyWorkingPhrase(!content && !!isGenerating);
  const runningStep = pipelineState?.steps.find((s) => s.status === "running");
  const currentStatus =
    (runningStep
      ? getGeminiStatus(runningStep.agentId + "_" + runningStep.label, runningStep.label)
      : "") || fancyPhrase;

  return (
    <div className={cn("prose prose-sm dark:prose-invert max-w-none bg-card/60 backdrop-blur-xl border border-border/30 rounded-xl p-5", className)}>
      {!content && isGenerating ? (
        <div className="flex items-center gap-4 py-1.5 select-none">
          <div className="relative flex items-center justify-center shrink-0">
            <div className="relative z-10 flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 border border-primary/10 shadow-sm">
              <motion.div
                animate={{
                  y: [0, -2, 1, -1, 0],
                  rotate: [0, -8, 8, -5, 0],
                  scale: [1, 1.08, 0.97, 1.04, 1]
                }}
                transition={{
                  duration: 1.8,
                  repeat: Infinity,
                  repeatDelay: 0.6,
                  ease: "easeInOut"
                }}
                className="relative flex items-center justify-center size-full"
              >
                {/* Bird faces right naturally — beak on the right */}
                <Bird className="size-4 text-primary" />

                {/* Sound bars at beak (right side) — 3 vertical bars like equalizer */}
                <div className="absolute -right-3 top-1/2 -translate-y-1/2 flex items-center gap-[2px]">
                  {[0.15, 0.35, 0.55].map((delay, i) => (
                    <motion.span
                      key={i}
                      className="block w-[2px] rounded-full bg-primary/70"
                      animate={{
                        height: ["3px", i === 1 ? "10px" : "7px", "3px"],
                        opacity: [0.4, 1, 0.4],
                      }}
                      transition={{
                        duration: 0.8,
                        repeat: Infinity,
                        delay,
                        ease: "easeInOut",
                      }}
                      style={{ height: "3px" }}
                    />
                  ))}
                </div>
              </motion.div>
            </div>
          </div>
          <AnimatePresence mode="wait">
            <motion.span
              key={currentStatus}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.35, ease: "easeOut" }}
              className="text-xs font-semibold text-muted-foreground/90 font-sans animate-pulse"
            >
              {currentStatus}
            </motion.span>
          </AnimatePresence>
        </div>
      ) : (
        <>
          <ReactMarkdown
            remarkPlugins={REMARK_PLUGINS}
            components={components}
          >
            {displayContent}
          </ReactMarkdown>

          {/* Spinner shown while an incomplete ```mermaid block is streaming */}
          {hasPendingMermaid && (
            <div className="my-4 rounded-xl border border-border/40 bg-[#0d1117] overflow-hidden">
              <div className="flex items-center gap-3 px-5 py-5 text-[12px] text-muted-foreground">
                <svg
                  className="size-4 shrink-0 animate-spin text-primary/60"
                  viewBox="0 0 24 24"
                  fill="none"
                >
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
                </svg>
                <span className="animate-pulse font-mono tracking-wide">Rendering diagram…</span>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
