"use client";

import { useEffect, useRef } from "react";
import { X, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/libs/utils";
import { useSourcePanel } from "@/contexts/source-panel-context";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";
import type { Citation } from "@/types/chat.types";
import type { Repo } from "@/types/repo.types";

interface SourcePanelProps {
  context: Citation[];
  open: boolean;
  onClose: () => void;
  repo: Repo | null;
  query?: string;
  sourceIndex?: number | null;
  highlightCitationIndex?: number | null;
  clearHighlight?: () => void;
}

function buildGitHubUrl(repo: Repo, filePath: string, startLine: number, endLine: number): string | null {
  if (!repo.git_url) return null;
  const baseUrl = repo.git_url.replace(/\.git$/, "");
  const branch = repo.default_branch || "main";
  return `${baseUrl}/blob/${branch}/${filePath}#L${startLine}-L${endLine}`;
}

function CitationCodeBlock({ citation, repo }: { citation: Citation; repo: Repo | null }) {
  const githubUrl = repo ? buildGitHubUrl(repo, citation.file_path, citation.start_line, citation.end_line) : null;

  const githubAction = githubUrl && (
    <a
      href={githubUrl}
      target="_blank"
      rel="noopener noreferrer"
      title="View on GitHub"
      className="text-muted-foreground/40 hover:text-foreground transition-colors p-1.5 rounded"
    >
      <ExternalLink className="size-3" />
    </a>
  );

  if (!citation.code_text) {
    return (
      <div className="rounded-lg border border-border/30 bg-muted/30 px-3 py-2.5">
        <div className="flex items-center justify-between">
          <p className="text-[11px] text-muted-foreground/40 italic">No code preview available</p>
          <div className="flex items-center gap-1">{githubAction}</div>
        </div>
      </div>
    );
  }

  const language = citation.file_path?.split(".").pop();
  const startLine = citation.start_line || 1;

  return (
    <CodeBlock
      code={citation.code_text}
      language={language}
      filename={citation.file_path}
      meta={`${startLine}:${citation.end_line}`}
      actions={githubAction}
      showLineNumbers
      startLine={startLine}
      collapsedLines={6}
      maxHeight={null}
      className="my-0"
    />
  );
}

export function SourcePanel({ context, open, onClose, repo, query, sourceIndex, highlightCitationIndex, clearHighlight }: SourcePanelProps) {
  const { scrollToMessage } = useSourcePanel();
  const panelRef = useRef<HTMLDivElement>(null);

  const handleQueryClick = () => {
    if (sourceIndex != null) {
      scrollToMessage?.(sourceIndex);
    }
  };

  useEffect(() => {
    if (highlightCitationIndex == null || !open) return;
    const el = panelRef.current?.querySelector(`[data-citation-index="${highlightCitationIndex}"]`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      el.classList.add("ring-2", "ring-primary", "bg-primary/5");
      const timer = setTimeout(() => {
        el.classList.remove("ring-2", "ring-primary", "bg-primary/5");
        clearHighlight?.();
      }, 2500);
      return () => clearTimeout(timer);
    }
  }, [highlightCitationIndex, open, clearHighlight]);

  return (
    <div
      className={cn(
        "shrink-0 flex flex-col border-l border-border/40 bg-background/95 backdrop-blur-xl overflow-hidden transition-[width] duration-300 ease-[cubic-bezier(0.25,0.1,0.25,1)]",
        open ? "w-[520px]" : "w-0"
      )}
    >
      <div className="px-4 h-12 shrink-0 border-b border-border/30 min-w-[520px]">
        <div className="flex items-center justify-between h-full">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="text-sm font-semibold shrink-0">Sources</span>
            <span className="text-[10px] font-medium text-muted-foreground/60 bg-muted/60 px-2 py-0.5 rounded-full tabular-nums shrink-0">
              {context.length}
            </span>
            {query && (
              <button
                onClick={handleQueryClick}
                className="text-[11px] text-muted-foreground/50 hover:text-foreground truncate min-w-0 cursor-pointer text-left transition-colors"
              >
                for &ldquo;{query}&rdquo;
              </button>
            )}
          </div>
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={onClose}
            className="text-muted-foreground hover:text-foreground shrink-0"
          >
            <X className="size-4" />
          </Button>
        </div>
      </div>
      <div ref={panelRef} className="flex-1 min-h-0 overflow-y-auto min-w-[520px] slim-scrollbar">
        <div className="p-3 space-y-3">
          {context.map((citation, i) => (
            <div key={`${citation.node_id ?? ""}_${i}`} data-citation-index={i} className="space-y-1 transition-all duration-300">
              <div className="flex items-center justify-between px-0.5">
                <span className="text-[12px] font-medium text-foreground/90 truncate min-w-0 flex-1">
                  {citation.file_path}
                </span>
                <div className="flex items-center gap-1.5 shrink-0 ml-2">
                  <div className="h-1.5 w-1.5 rounded-full bg-primary/60" />
                  <span className="text-[10px] text-muted-foreground/40 tabular-nums">
                    {(citation.score * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
              <CitationCodeBlock citation={citation} repo={repo} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
