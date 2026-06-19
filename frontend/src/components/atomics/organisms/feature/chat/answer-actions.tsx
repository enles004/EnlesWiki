"use client";

import { useState, useCallback } from "react";
import { Copy, ThumbsUp, ThumbsDown, RefreshCw, PanelRightOpen } from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/libs/utils";

interface AnswerActionsProps {
  content: string;
  hasContext?: boolean;
  onRetry?: () => void;
  onToggleSource?: () => void;
  sourceOpen?: boolean;
  onFeedback?: (type: "good" | "bad") => void;
}

export function AnswerActions({
  content,
  hasContext,
  onRetry,
  onToggleSource,
  sourceOpen,
  onFeedback,
}: AnswerActionsProps) {
  const [copied, setCopied] = useState(false);
  const [liked, setLiked] = useState<"up" | "down" | null>(null);

  const handleCopy = useCallback(() => {
    navigator.clipboard.writeText(content).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  }, [content]);

  return (
    <TooltipProvider>
    <div className="flex items-center gap-0.5 mt-2 -ml-1.5">
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            onClick={handleCopy}
            className="flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground/50 hover:text-foreground hover:bg-accent transition-colors cursor-pointer"
          >
            <Copy className="size-3.5" />
          </button>
        </TooltipTrigger>
        <TooltipContent side="bottom" sideOffset={4}>
          {copied ? "Copied!" : "Copy response"}
        </TooltipContent>
      </Tooltip>

      <Tooltip>
        <TooltipTrigger asChild>
          <button
            onClick={() => {
              if (liked !== "up") {
                setLiked("up");
                onFeedback?.("good");
              }
            }}
            className={cn(
              "flex h-7 w-7 items-center justify-center rounded-md transition-colors cursor-pointer",
              liked === "up"
                ? "text-emerald-500 bg-emerald-500/10"
                : "text-muted-foreground/50 hover:text-foreground hover:bg-accent"
            )}
          >
            <ThumbsUp className="size-3.5" />
          </button>
        </TooltipTrigger>
        <TooltipContent side="bottom" sideOffset={4}>Good response</TooltipContent>
      </Tooltip>

      <Tooltip>
        <TooltipTrigger asChild>
          <button
            onClick={() => {
              if (liked !== "down") {
                setLiked("down");
                onFeedback?.("bad");
              }
            }}
            className={cn(
              "flex h-7 w-7 items-center justify-center rounded-md transition-colors cursor-pointer",
              liked === "down"
                ? "text-destructive bg-destructive/10"
                : "text-muted-foreground/50 hover:text-foreground hover:bg-accent"
            )}
          >
            <ThumbsDown className="size-3.5" />
          </button>
        </TooltipTrigger>
        <TooltipContent side="bottom" sideOffset={4}>Bad response</TooltipContent>
      </Tooltip>

      {onRetry && (
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              onClick={onRetry}
              className="flex h-7 w-7 items-center justify-center rounded-md text-muted-foreground/50 hover:text-foreground hover:bg-accent transition-colors cursor-pointer"
            >
              <RefreshCw className="size-3.5" />
            </button>
          </TooltipTrigger>
          <TooltipContent side="bottom" sideOffset={4}>Try again</TooltipContent>
        </Tooltip>
      )}

      {hasContext && onToggleSource && (
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              onClick={onToggleSource}
              className={cn(
                "flex h-7 items-center justify-center rounded-md px-2 gap-1 transition-colors cursor-pointer",
                sourceOpen
                  ? "text-primary bg-primary/10"
                  : "text-muted-foreground/50 hover:text-foreground hover:bg-accent"
              )}
            >
              <PanelRightOpen className="size-3.5" />
              <span className="text-[11px]">Sources</span>
            </button>
          </TooltipTrigger>
          <TooltipContent side="bottom" sideOffset={4}>View sources</TooltipContent>
        </Tooltip>
      )}
    </div>
    </TooltipProvider>
  );
}
