"use client";

import * as React from "react";
import { ArrowUp, ChevronDown, Zap, Brain, Square, X, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import {
      Dialog,
      DialogContent,
      DialogHeader,
      DialogTitle,
      DialogFooter,
} from "@/components/ui/dialog";
import {
      DropdownMenu,
      DropdownMenuContent,
      DropdownMenuItem,
      DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { cn } from "@/libs/utils";
import { showError } from "@/libs/toast";
import {
  Carousel,
  CarouselContent,
  CarouselItem,
} from "@/components/ui/carousel";

export const ATTACHMENT_THRESHOLD = 200;
export const MAX_ATTACHMENT_CHARS = 6000;

export interface Attachment {
  id: string;
  content: string;
}

export function makeAttachmentId() {
  return Math.random().toString(36).slice(2, 8);
}

function isLong(text: string) {
  return text.length > ATTACHMENT_THRESHOLD || text.split("\n").length > 3;
}

export function getCardLabel(text: string): string {
  const first = text.trim().split("\n")[0].replace(/^[#/*\s`]+/, "").trim();
  return first.length > 40 ? first.slice(0, 37) + "…" : first || "Pasted content";
}

function detectType(text: string): string {
  const t = text.trim();
  if (/^(\{|\[)/.test(t)) return "json";
  if (/^(import|from|def |class |async def|if __name__)/.test(t)) return "python";
  if (/^(import |export |const |let |var |function |class |interface )/.test(t)) return "js/ts";
  if (/^(SELECT|INSERT|UPDATE|DELETE|CREATE)/i.test(t)) return "sql";
  if (/^<[a-zA-Z]/.test(t)) return "html";
  if (/^#/.test(t)) return "markdown";
  if (t.includes("\n")) return "snippet";
  return "text";
}

// ── Edit dialog ───────────────────────────────────────────────────────────────
function EditDialog({
  attachment,
  open,
  onClose,
  onSave,
}: {
  attachment: Attachment;
  open: boolean;
  onClose: () => void;
  onSave: (content: string) => void;
}) {
  const [draft, setDraft] = React.useState(attachment.content);

  React.useEffect(() => {
    if (open) setDraft(attachment.content);
  }, [open, attachment.content]);

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-2xl max-h-[80vh] flex flex-col">
        <DialogHeader>
          <DialogTitle className="text-sm font-medium">Edit attachment</DialogTitle>
        </DialogHeader>
        <Textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          className="flex-1 min-h-[320px] max-h-[480px] font-mono text-[12.5px] resize-none custom-scrollbar"
        />
        <div className="text-[11px] text-muted-foreground/50 -mt-1">
          {draft.length.toLocaleString()} / {MAX_ATTACHMENT_CHARS.toLocaleString()} chars
        </div>
        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={onClose}>Cancel</Button>
          <Button
            size="sm"
            onClick={() => { onSave(draft); onClose(); }}
            disabled={!draft.trim() || draft.length > MAX_ATTACHMENT_CHARS}
          >
            <Check className="size-3.5 mr-1" /> Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Attachment card ───────────────────────────────────────────────────────────
export function AttachmentCard({
  attachment,
  onRemove,
  onUpdate,
}: {
  attachment: Attachment;
  onRemove: () => void;
  onUpdate: (content: string) => void;
}) {
  const [editOpen, setEditOpen] = React.useState(false);
  const type = detectType(attachment.content);
  const lines = attachment.content.split("\n").length;
  const chars = attachment.content.length;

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
        onClick={() => setEditOpen(true)}
      >
        {/* Top: type label + delete */}
        <div className="flex items-center justify-between px-2.5 pt-2.5">
          <span
            className="text-[9.5px] font-bold tracking-[0.1em] uppercase font-mono select-none"
            style={{ color: "color-mix(in oklab, var(--foreground) 30%, transparent)" }}
          >
            {type}
          </span>
          <button
            onClick={(e) => { e.stopPropagation(); onRemove(); }}
            className="size-4 flex items-center justify-center rounded transition-colors"
            style={{ color: "color-mix(in oklab, var(--foreground) 20%, transparent)" }}
            onMouseEnter={e => (e.currentTarget.style.color = "color-mix(in oklab, var(--foreground) 55%, transparent)")}
            onMouseLeave={e => (e.currentTarget.style.color = "color-mix(in oklab, var(--foreground) 20%, transparent)")}
          >
            <X className="size-3" />
          </button>
        </div>
        {/* Middle: title */}
        <div className="px-2.5">
          <p
            className="text-[12px] font-medium truncate leading-snug select-none"
            style={{ color: "color-mix(in oklab, var(--foreground) 72%, transparent)" }}
          >
            {getCardLabel(attachment.content)}
          </p>
        </div>
        {/* Bottom: meta */}
        <div className="px-2.5 pb-2.5">
          <p
            className="text-[10px] font-mono select-none"
            style={{ color: "color-mix(in oklab, var(--foreground) 24%, transparent)" }}
          >
            {lines} ln · {chars.toLocaleString()} ch
          </p>
        </div>
      </div>

      <EditDialog
        attachment={attachment}
        open={editOpen}
        onClose={() => setEditOpen(false)}
        onSave={onUpdate}
      />
    </>
  );
}

// ── Attachment carousel (shadcn Carousel, no layout shift) ───────────────────
export function AttachmentsCarousel({
  attachments,
  onRemove,
  onUpdate,
}: {
  attachments: Attachment[];
  onRemove: (id: string) => void;
  onUpdate: (id: string, content: string) => void;
}) {
  if (!attachments.length) return null;
  return (
    <Carousel
      opts={{ align: "start", dragFree: true }}
      className="w-full mb-2"
    >
      <CarouselContent className="-ml-2 px-1">
        {attachments.map((att) => (
          <CarouselItem key={att.id} className="pl-2 basis-auto">
            <AttachmentCard
              attachment={att}
              onRemove={() => onRemove(att.id)}
              onUpdate={(content) => onUpdate(att.id, content)}
            />
          </CarouselItem>
        ))}
      </CarouselContent>
    </Carousel>
  );
}

// ── Main PromptInput ──────────────────────────────────────────────────────────
interface PromptInputProps {
      value: string;
      onChange: (value: string) => void;
      onSubmit: (value: string) => void;
      onAttachmentAdd?: (att: Attachment) => void;
      hasAttachments?: boolean;
      placeholder?: string;
      className?: string;
      contentClassName?: string;
      queryMode?: "fast" | "thinking";
      onModeChange?: (mode: "fast" | "thinking") => void;
      disabled?: boolean;
      onStop?: () => void;
}

export function PromptInput({
      value,
      onChange,
      onSubmit,
      onAttachmentAdd,
      hasAttachments = false,
      placeholder = "Ask a question...",
      className,
      contentClassName,
      queryMode = "fast",
      onModeChange,
      disabled = false,
      onStop,
}: PromptInputProps) {
      const textareaRef = React.useRef<HTMLTextAreaElement>(null);
      const [modeOpen, setModeOpen] = React.useState(false);

      const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
            if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  if (value.trim() && !disabled) onSubmit(value);
            }
      };

      const handlePaste = (e: React.ClipboardEvent<HTMLTextAreaElement>) => {
            if (!onAttachmentAdd) return;
            const text = e.clipboardData.getData("text");
            if (!isLong(text)) return; // short → paste normally
            // Long content: always prevent default paste into textarea
            e.preventDefault();
            onAttachmentAdd({ id: makeAttachmentId(), content: text });
      };

      React.useEffect(() => {
            const el = textareaRef.current;
            if (!el) return;
            el.style.height = "auto";
            el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
      }, [value]);

      return (
            <div className={cn(
                  "group/assistant-bar relative z-10 w-full transition-all duration-500 ease-[cubic-bezier(0.4,0,0.2,1)] rounded-3xl",
                  "hover:scale-[1.01] sm:hover:scale-[1.02] focus-within:hover:scale-100",
                  className
            )}>
                  <div className={cn(
                        "flex flex-col w-full rounded-3xl bg-card/95 backdrop-blur-xl border-2 border-border shadow-sm overflow-hidden transition-all duration-200 focus-within:border-primary/70",
                        contentClassName
                  )}>
                        <Textarea
                              ref={textareaRef}
                              value={value}
                              onChange={(e) => onChange(e.target.value)}
                              onKeyDown={handleKeyDown}
                              onPaste={handlePaste}
                              placeholder={hasAttachments ? "Ask about the pasted content…" : placeholder}
                              readOnly={disabled}
                              className="w-full bg-transparent border-none focus-visible:ring-0 resize-none text-sm px-3.5 py-2 min-h-[36px] max-h-[120px] placeholder:text-muted-foreground custom-scrollbar"
                              rows={1}
                        />
                        <div className="flex items-center justify-between px-2 py-1 border-t border-border/40 bg-muted/30">
                              <DropdownMenu open={modeOpen} onOpenChange={setModeOpen}>
                                    <DropdownMenuTrigger asChild>
                                          <Button variant="ghost" size="sm" className={cn(
                                                "h-7 gap-1.5 px-2.5 rounded-full text-[11px] font-semibold transition-all border",
                                                queryMode === "fast"
                                                      ? "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20 hover:bg-amber-500/15"
                                                      : "bg-violet-500/10 text-violet-600 dark:text-violet-400 border-violet-500/20 hover:bg-violet-500/15"
                                          )}>
                                                {queryMode === "fast" ? <Zap className="size-3 fill-current" /> : <Brain className="size-3" />}
                                                <span>{queryMode === "fast" ? "Fast" : "Think"}</span>
                                                <ChevronDown className="size-3 opacity-60" />
                                          </Button>
                                    </DropdownMenuTrigger>
                                    <DropdownMenuContent className="w-[260px] rounded-xl p-1.5 shadow-lg" align="start">
                                          <DropdownMenuItem onClick={() => { onModeChange?.("fast"); setModeOpen(false); }}
                                                className={cn("cursor-pointer rounded-lg px-3 py-2.5 my-1 gap-2", queryMode === "fast" && "bg-accent")}>
                                                <Zap className="size-4 shrink-0 mt-0.5 self-start text-primary/60" />
                                                <div className="flex flex-col min-w-0">
                                                      <span className="text-sm font-medium">Fast</span>
                                                      <p className="text-xs text-muted-foreground/70 leading-snug">Quick responses for simple questions</p>
                                                </div>
                                          </DropdownMenuItem>
                                          <DropdownMenuItem onClick={() => { onModeChange?.("thinking"); setModeOpen(false); }}
                                                className={cn("cursor-pointer rounded-lg px-3 py-2.5 my-1 gap-2", queryMode === "thinking" && "bg-accent")}>
                                                <Brain className="size-4 shrink-0 mt-0.5 self-start text-primary/60" />
                                                <div className="flex flex-col min-w-0">
                                                      <span className="text-sm font-medium">Think</span>
                                                      <p className="text-xs text-muted-foreground/70 leading-snug">Deep analysis for complex questions</p>
                                                </div>
                                          </DropdownMenuItem>
                                    </DropdownMenuContent>
                              </DropdownMenu>

                              <div className="flex items-center gap-2 pr-1">
                                    {disabled && onStop ? (
                                          <Button size="icon" onClick={onStop}
                                                className="h-6 w-6 rounded-full bg-destructive text-destructive-foreground hover:scale-105 transition-all duration-200">
                                                <Square className="size-3 fill-current" />
                                          </Button>
                                    ) : (
                                          <Button size="icon" onClick={() => onSubmit(value)}
                                                disabled={!value.trim() && !hasAttachments}
                                                className="h-6 w-6 rounded-full bg-primary text-primary-foreground hover:shadow-lg hover:shadow-primary/25 hover:scale-105 disabled:opacity-50 disabled:hover:scale-100 transition-all duration-200">
                                                <ArrowUp className="size-3 stroke-[3px]" />
                                          </Button>
                                    )}
                              </div>
                        </div>
                  </div>
            </div>
      );
}
