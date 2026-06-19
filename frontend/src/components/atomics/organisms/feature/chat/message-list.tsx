"use client";

import { useRef, useEffect, useCallback, useImperativeHandle, forwardRef } from "react";
import { MessageBubble } from "./message-bubble";
import type { Citation, DiagramEntry, PipelineStep } from "@/types/chat.types";
import type { PipelineState } from "@/types/pipeline.types";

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

interface MessageListProps {
  messages: Message[];
  isGenerating: boolean;
  pipelineState?: PipelineState;
  onTogglePipeline?: () => void;
  historicalPipelineCollapsed?: Record<number, boolean>;
  onScrollStateChange?: (isAtBottom: boolean) => void;
  onRetry?: (messageIndex: number) => void;
  onOpenSource?: (context: Citation[], index: number) => void;
  activeSourceIndex?: number | null;
  onCitationClick?: (messageIndex: number, citationIndex: number) => void;
  onSuggestionClick?: (question: string) => void;
  onFeedback?: (messageIndex: number, type: "good" | "bad") => void;
}

export interface MessageListHandle {
  scrollToEnd: () => void;
  scrollToMessage: (index: number) => void;
}

export const MessageList = forwardRef<MessageListHandle, MessageListProps>(function MessageList({
  messages,
  isGenerating,
  pipelineState,
  onTogglePipeline,
  historicalPipelineCollapsed,
  onScrollStateChange,
  onRetry,
  onOpenSource,
  activeSourceIndex,
  onCitationClick,
  onSuggestionClick,
  onFeedback,
}, ref) {
  const pinnedRef = useRef(true);
  const scrollRef = useRef<HTMLDivElement>(null);

  const scrollToEnd = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, []);

  const scrollToMessage = useCallback((index: number) => {
    const el = scrollRef.current;
    if (!el) return;
    const target = el.querySelector(`[data-msg-index="${index}"]`);
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, []);

  useImperativeHandle(ref, () => ({ scrollToEnd, scrollToMessage }), [scrollToEnd, scrollToMessage]);

  useEffect(() => {
    if (pinnedRef.current) {
      requestAnimationFrame(() => {
        const el = scrollRef.current;
        if (el) {
          el.scrollTo({ top: el.scrollHeight, behavior: "instant" });
        }
      });
    }
  }, [messages, isGenerating]);

  const onScrollStateChangeRef = useRef(onScrollStateChange);
  // eslint-disable-next-line react-hooks/refs
  onScrollStateChangeRef.current = onScrollStateChange;

  const lastScrollTopRef = useRef<number>(0);

  const handleScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    
    const isScrollingUp = el.scrollTop < lastScrollTopRef.current;
    lastScrollTopRef.current = el.scrollTop;

    const threshold = 50;
    const distanceToBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const atBottom = distanceToBottom <= threshold;

    if (isScrollingUp) {
      pinnedRef.current = false;
    } else if (atBottom) {
      pinnedRef.current = true;
    }
    
    onScrollStateChangeRef.current?.(pinnedRef.current);
  }, []);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    let ticking = false;
    const onScroll = () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        handleScroll();
        ticking = false;
      });
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      el.removeEventListener("scroll", onScroll);
    };
  }, [handleScroll]);

  const lastAssistantIdx = [...messages]
    .map((m, i) => ({ m, i }))
    .filter(({ m }) => m.role === "assistant")
    .pop()?.i;

  return (
    <div ref={scrollRef} className="flex-1 min-h-0 overflow-y-auto slim-scrollbar">
      <div className="flex flex-col gap-6 py-6 pb-32 max-w-3xl mx-auto w-full px-4">
        {messages.map((message, index) => {
          const isLastAssistantStreaming =
            isGenerating &&
            index === lastAssistantIdx &&
            message.role === "assistant";

          return (
            <div key={index} data-msg-index={index}>
              <MessageBubble
                message={message}
                index={index}
                pipelineState={isLastAssistantStreaming ? pipelineState : undefined}
                onTogglePipeline={isLastAssistantStreaming ? onTogglePipeline : undefined}
                historicalPipelineCollapsed={historicalPipelineCollapsed?.[index]}
                onRetry={onRetry ? () => onRetry(index) : undefined}
                onOpenSource={message.context ? () => onOpenSource?.(message.context!, index) : undefined}
                sourceOpen={activeSourceIndex === index}
                onCitationClick={message.role === "assistant" && message.context ? (ci) => onCitationClick?.(index, ci) : undefined}
                onSuggestionClick={onSuggestionClick}
                suggestedQuestions={message.suggestedQuestions}
                onFeedback={(type) => onFeedback?.(index, type)}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
});
