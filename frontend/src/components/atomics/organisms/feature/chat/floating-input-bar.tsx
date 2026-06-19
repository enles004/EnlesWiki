"use client";

import { useRef, useCallback, useEffect, useState } from "react";
import { motion, useDragControls } from "framer-motion";
import { ArrowUp, GripVertical, Zap, Brain, Square } from "lucide-react";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/libs/utils";
import { useTranslation } from "@/i18n/use-translation";

interface FloatingInputBarProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (value: string) => void;
  isGenerating: boolean;
  onStop: () => void;
  queryMode?: "fast" | "thinking";
  onModeChange?: (mode: "fast" | "thinking") => void;
  placeholder?: string;
}

const POS_KEY = "enleswiki-input-pos";

function loadPosition(): { x: number; y: number } {
  if (typeof window === "undefined") return { x: 0, y: 0 };
  try {
    const raw = localStorage.getItem(POS_KEY);
    if (raw) return JSON.parse(raw);
  } catch {}
  return { x: 0, y: 0 };
}

function savePosition(x: number, y: number) {
  try {
    localStorage.setItem(POS_KEY, JSON.stringify({ x, y }));
  } catch {}
}

export function FloatingInputBar({
  value,
  onChange,
  onSubmit,
  isGenerating,
  onStop,
  queryMode = "fast",
  onModeChange,
  placeholder,
}: FloatingInputBarProps) {
  const { t } = useTranslation();
  const dragControls = useDragControls();
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [focused, setFocused] = useState(false);
  const posRef = useRef(loadPosition());

  const handleDragEnd = useCallback(() => {
    savePosition(posRef.current.x, posRef.current.y);
  }, []);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        if (value.trim()) {
          onSubmit(value);
        }
      }
    },
    [value, onSubmit],
  );

  const handleTextareaInput = useCallback(
    (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      const el = e.target as HTMLTextAreaElement;
      onChange(el.value);
      if (el.scrollHeight > 120) {
        el.style.height = "120px";
      } else {
        el.style.height = "auto";
        el.style.height = el.scrollHeight + "px";
      }
    },
    [onChange],
  );

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 120) + "px";
  }, [value]);

  const resolvedPlaceholder =
    placeholder ?? t("promptInput.defaultPlaceholder");

  return (
    <motion.div
      drag
      dragControls={dragControls}
      dragListener={false}
      dragConstraints={{ top: -200, left: -400, right: 400, bottom: 100 }}
      dragElastic={0.1}
      onDragEnd={handleDragEnd}
      initial={{ x: posRef.current.x, y: posRef.current.y }}
      onDrag={(_, info) => {
        posRef.current = { x: info.offset.x, y: info.offset.y };
      }}
      className={cn(
        "fixed bottom-6 left-1/2 z-50 flex w-[min(32rem,calc(100vw-120px))] -translate-x-1/2 flex-col rounded-xl border bg-background/90 backdrop-blur-xl transition-shadow",
        focused ? "shadow-2xl" : "shadow-xl",
      )}
    >
      <div
        onPointerDown={(e) => dragControls.start(e)}
        className="flex cursor-grab items-center justify-center py-1.5 active:cursor-grabbing"
      >
        <GripVertical className="h-3.5 w-3.5 text-muted-foreground/50" />
      </div>

      <div className="px-3 pb-1">
        <Textarea
          ref={textareaRef}
          value={value}
          onChange={handleTextareaInput}
          onKeyDown={handleKeyDown}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          placeholder={resolvedPlaceholder}
          rows={1}
          className="max-h-[120px] min-h-[36px] resize-none border-0 bg-transparent p-0 text-sm shadow-none focus-visible:ring-0"
        />
      </div>

      <div className="flex items-center justify-between px-3 pb-2.5">
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="sm"
              onClick={() =>
                onModeChange?.(queryMode === "fast" ? "thinking" : "fast")
              }
              className="h-7 gap-1.5 text-xs text-muted-foreground"
            >
              {queryMode === "fast" ? (
                <>
                  <Zap className="h-3.5 w-3.5" />
                  {t("searchSession.queryMode.fast")}
                </>
              ) : (
                <>
                  <Brain className="h-3.5 w-3.5" />
                  {t("searchSession.queryMode.thinking")}
                </>
              )}
            </Button>
          </TooltipTrigger>
          <TooltipContent>
            {queryMode === "fast"
              ? t("searchSession.queryMode.fast")
              : t("searchSession.queryMode.thinking")}
          </TooltipContent>
        </Tooltip>

        {isGenerating ? (
          <Button
            variant="destructive"
            size="icon-sm"
            onClick={onStop}
            className="h-7 w-7"
          >
            <Square className="h-3.5 w-3.5" />
          </Button>
        ) : (
          <Button
            size="icon-sm"
            onClick={() => {
              if (value.trim()) onSubmit(value);
            }}
            disabled={!value.trim()}
            className="h-7 w-7"
          >
            <ArrowUp className="h-4 w-4" />
          </Button>
        )}
      </div>
    </motion.div>
  );
}
