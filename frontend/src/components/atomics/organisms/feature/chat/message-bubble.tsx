"use client";

import type { Citation, DiagramEntry } from "@/types/chat.types";
import type { PipelineState } from "@/types/pipeline.types";
import { MarkdownRenderer } from "./shared/markdown-renderer";
import { AnswerActions } from "./answer-actions";
import type { PipelineStep } from "@/types/chat.types";
import { ArrowUpRight, Zap, Brain } from "lucide-react";
import { motion } from "framer-motion";
import { getCardLabel } from "@/components/atomics/organisms/layout/prompt-input";
import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";

function BubbleAttachmentCard({ att }: { att: { id: string; content: string } }) {
  const [open, setOpen] = useState(false);
  const lines = att.content.split("\n").length;
  const chars = att.content.length;
  return (
    <>
      <div
        className="flex flex-col justify-between w-[140px] h-[80px] shrink-0 rounded-xl cursor-pointer transition-all duration-150"
        style={{
          background: "color-mix(in oklab, var(--foreground) 4%, transparent)",
          border: "1px solid color-mix(in oklab, var(--foreground) 9%, transparent)",
        }}
        onMouseEnter={e => (e.currentTarget.style.background = "color-mix(in oklab, var(--foreground) 7%, transparent)")}
        onMouseLeave={e => (e.currentTarget.style.background = "color-mix(in oklab, var(--foreground) 4%, transparent)")}
        onClick={() => setOpen(true)}
      >
        <div className="px-2.5 pt-2.5">
          <span className="text-[9.5px] font-bold tracking-[0.1em] uppercase font-mono"
            style={{ color: "color-mix(in oklab, var(--foreground) 30%, transparent)" }}>
            snippet
          </span>
        </div>
        <div className="px-2.5">
          <p className="text-[12px] font-medium truncate leading-snug"
            style={{ color: "color-mix(in oklab, var(--foreground) 72%, transparent)" }}>
            {getCardLabel(att.content)}
          </p>
        </div>
        <div className="px-2.5 pb-2.5">
          <p className="text-[10px] font-mono"
            style={{ color: "color-mix(in oklab, var(--foreground) 24%, transparent)" }}>
            {lines} ln · {chars.toLocaleString()} ch
          </p>
        </div>
      </div>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-2xl max-h-[80vh] flex flex-col">
          <DialogHeader>
            <DialogTitle className="text-sm font-medium">{getCardLabel(att.content)}</DialogTitle>
          </DialogHeader>
          <div className="flex-1 overflow-auto custom-scrollbar">
            <CodeBlock code={att.content} wrap maxHeight={480} className="my-0" />
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}

const FG = "var(--foreground)";
const FG_MUTED = "var(--muted-foreground)";
const FG_SUBTLE = "color-mix(in oklab, var(--foreground) 60%, transparent)";
const FG_FAINT = "color-mix(in oklab, var(--foreground) 42%, transparent)";
const HAIRLINE = "var(--border)";
const BG_ELEV = "var(--card)";
const ACCENT = "var(--primary)";
const ACCENT_FG = "var(--primary-foreground)";

const fontMono = `"Recursive", ui-monospace, monospace`;

interface Message {
  role: "user" | "assistant";
  content: string;
  context?: Citation[];
  trace?: PipelineStep[];
  duration_ms?: number;
  traceCollapsed?: boolean;
  thinking?: string;
  stopped?: boolean;
  suggestedQuestions?: string[];
  diagrams?: DiagramEntry[];
  diagramLoading?: boolean;
  queryMode?: "fast" | "thinking";
  attachments?: { id: string; content: string }[];
  questionText?: string;
}

interface MessageBubbleProps {
  message: Message;
  index: number;
  pipelineState?: PipelineState;
  onTogglePipeline?: () => void;
  historicalPipelineCollapsed?: boolean;
  onRetry?: () => void;
  onOpenSource?: () => void;
  sourceOpen?: boolean;
  onCitationClick?: (citationIndex: number) => void;
  onSuggestionClick?: (question: string) => void;
  suggestedQuestions?: string[];
  onFeedback?: (type: "good" | "bad") => void;
}

export function MessageBubble({
  message,
  pipelineState,
  onTogglePipeline,
  historicalPipelineCollapsed,
  onRetry,
  onOpenSource,
  sourceOpen,
  onCitationClick,
  onSuggestionClick,
  suggestedQuestions,
  onFeedback,
}: MessageBubbleProps) {
  if (message.role === "user") {
    const isFast = !message.queryMode || message.queryMode === "fast";
    const hasAtts = message.attachments && message.attachments.length > 0;

    return (
      <div className="flex flex-col items-end gap-1.5">
        {/* Mode badge */}
        {message.queryMode && (
          <div
            className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold border"
            style={isFast ? {
              background: "oklch(from var(--foreground) l c h / 0.05)",
              color: "color-mix(in oklab, #f59e0b 80%, var(--foreground))",
              borderColor: "oklch(from #f59e0b l c h / 0.25)",
            } : {
              background: "oklch(from var(--foreground) l c h / 0.05)",
              color: "color-mix(in oklab, #8b5cf6 80%, var(--foreground))",
              borderColor: "oklch(from #8b5cf6 l c h / 0.25)",
            }}
          >
            {isFast ? <Zap className="size-2.5 fill-current" /> : <Brain className="size-2.5" />}
            {isFast ? "Fast" : "Think"}
          </div>
        )}

        {/* Attachment cards (read-only, no edit/remove) */}
        {hasAtts && (
          <div className="flex flex-row flex-wrap gap-2 justify-end max-w-[80%]">
            {message.attachments!.map((att) => (
              <BubbleAttachmentCard key={att.id} att={att} />
            ))}
          </div>
        )}

        {/* Question bubble — show questionText if has attachments, else full content */}
        {(message.questionText || !hasAtts) && (
          <div
            className="max-w-[80%] relative rounded-[var(--radius)] px-4 py-2.5 text-[14px] leading-[1.5]"
            style={{ background: ACCENT, color: ACCENT_FG }}
          >
            {hasAtts ? message.questionText : message.content}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="w-full space-y-3">
        {/* Pipeline trace removed — live status is shown inline in the response
            (see MarkdownRenderer's getGeminiStatus) for both fast and thinking
            modes; thinking mode simply streams through more detailed steps. */}

        {/* Thinking — editorial expandable */}
        {message.thinking && (
          <details
            className="group rounded-[var(--radius)] border overflow-hidden"
            style={{ borderColor: HAIRLINE, background: BG_ELEV }}
          >
            <summary
              className="cursor-pointer select-none px-4 py-2.5 text-[10px] tracking-[0.18em] uppercase flex items-center justify-between hover:opacity-80 transition-opacity"
              style={{ fontFamily: fontMono, color: FG_SUBTLE }}
            >
              <span><span style={{ fontFamily: '"Instrument Serif", serif', fontStyle: "italic" }}>Thinking</span> · expand to read</span>
              <span className="group-open:rotate-180 transition-transform">▾</span>
            </summary>
            <div className="border-t px-4 py-3" style={{ borderColor: HAIRLINE }}>
              <pre className="whitespace-pre-wrap break-words text-[11px] leading-[1.55]" style={{ fontFamily: fontMono, color: FG_MUTED }}>
                {message.thinking}
              </pre>
            </div>
          </details>
        )}

        <MarkdownRenderer
          content={message.content}
          citations={message.context}
          onCitationClick={onCitationClick}
          isGenerating={!!pipelineState}
          pipelineState={pipelineState}
        />

        <AnswerActions
          content={message.content}
          hasContext={!!message.context && message.context.length > 0}
          onRetry={onRetry}
          onToggleSource={onOpenSource}
          sourceOpen={sourceOpen}
          onFeedback={onFeedback}
        />

        {/* Suggested questions — editorial chips, eased in so they never "pop" */}
        {suggestedQuestions && suggestedQuestions.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
            className="pt-4 mt-3 border-t overflow-hidden"
            style={{ borderColor: HAIRLINE }}
          >
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.3, delay: 0.15 }}
              className="text-[10px] tracking-[0.22em] uppercase mb-2.5"
              style={{ fontFamily: fontMono, color: FG_FAINT }}
            >
              ─── Suggested follow-ups
            </motion.div>
            <div className="flex flex-col gap-2">
              {suggestedQuestions.map((q, i) => (
                <motion.button
                  key={i}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{
                    duration: 0.4,
                    delay: 0.2 + i * 0.12,
                    ease: [0.22, 1, 0.36, 1],
                  }}
                  type="button"
                  onClick={() => onSuggestionClick?.(q)}
                  className="group/sg flex items-center justify-between gap-3 text-left px-3 py-2 border rounded-[var(--radius)] transition-colors cursor-pointer hover:border-[var(--ring)]"
                  style={{ borderColor: HAIRLINE, background: BG_ELEV, color: FG }}
                >
                  <span className="flex items-baseline gap-3 min-w-0">
                    <span
                      className="text-[10px] tracking-[0.18em] uppercase shrink-0"
                      style={{ fontFamily: fontMono, color: FG_FAINT }}
                    >
                      N° {String(i + 1).padStart(2, "0")}
                    </span>
                    <span className="text-[13px] leading-snug truncate">{q}</span>
                  </span>
                  <ArrowUpRight
                    className="size-3.5 shrink-0 transition-transform group-hover/sg:translate-x-0.5 group-hover/sg:-translate-y-0.5"
                    style={{ color: FG_SUBTLE }}
                  />
                </motion.button>
              ))}
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
