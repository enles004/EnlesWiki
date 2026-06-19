"use client";
import { useEffect, useState, useRef, useMemo, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { PromptInput } from "@/components/atomics/organisms/layout/prompt-input";
import { useRepoStore } from "@/stores/repo-store";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useRepositories } from "@/hooks/use-repositories";
import { chatService } from "@/services/chat.service";
import { Citation, QueryMode } from "@/types/chat.types";
import { GraphData } from "@/types/graph.types";
import { Loader2, Copy, Check, Bird, Search, Code2, GitBranch, Zap, Brain, ArrowDown } from "lucide-react";
import { showError, showSuccess } from "@/libs/toast";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn } from "@/libs/utils";
import { parseSSEStream } from "@/libs/sse-parser";
import { TokenBatcher } from "@/libs/token-batcher";
import { ThinkingPanel } from "@/components/atomics/organisms/feature/chat/thinking-panel";
import { useAgentPipeline } from "@/hooks/use-agent-pipeline";
import { useAbortController } from "@/hooks/use-abort-controller";
import { useActiveStreamStore } from "@/stores/active-stream-store";
import { useInflightChatStore, findInflightForView } from "@/stores/inflight-chat-store";

import { AGENT_META, PipelineState } from "@/types/pipeline.types";
import { PipelineStep } from "@/types/chat.types";
import { ContextSnippet } from "@/components/atomics/molecules/search/context-snippet";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";
import dynamic from "next/dynamic";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useQueryClient } from "@tanstack/react-query";
import { chatSessionsKeys } from "@/hooks/use-chat-sessions";
import { ArrowRight, FolderGit2 } from "lucide-react";
const CitationGraph = dynamic(
  () =>
    import("@/components/atomics/organisms/feature/chat/citation-graph").then(
      (m) => m.CitationGraph,
    ),
  { ssr: false },
);

const MermaidDiagram = dynamic(
  () =>
    import("@/components/ui/mermaid-diagram").then(
      (m) => m.MermaidDiagram,
    ),
  { ssr: false },
);
import { DiagramEntry } from "@/types/chat.types";
import { useTranslation } from "@/i18n/use-translation";
import { useChatMessages } from "@/hooks/use-chat-messages";



interface SearchSessionFormProps {
  repoName: string;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  context?: Citation[];
  trace?: PipelineStep[];
  duration_ms?: number;
  traceCollapsed?: boolean;
  graph?: GraphData;
  diagrams?: DiagramEntry[];
  diagramLoading?: boolean;
  thinking?: string;
  stopped?: boolean;
}



function CopyButton({ content }: { content: string }) {
  const { t } = useTranslation();
  const [isCopied, setIsCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(content);
    showSuccess(t("toast.copiedToClipboard"));
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), 1000);
  };

  return (
    <Button
      variant="ghost"
      size="icon-sm"
      className="hover:bg-muted dark:hover:bg-white/10"
      title={t("searchSession.copyTitle")}
      onClick={handleCopy}
    >
      {isCopied ? <Check className="size-4 text-green-500" /> : <Copy className="size-4" />}
    </Button>
  );
}

const SEARCH_REMARK_PLUGINS = [remarkGfm];

function MarkdownComponents({ children }: { children: React.ReactNode }) {
  return (
    <ReactMarkdown
      remarkPlugins={SEARCH_REMARK_PLUGINS}
      children={String(children ?? "")}
      components={{
        h1: ({ node: _, ...props }) => (
          <h1 className="text-2xl font-bold tracking-tight mt-6 mb-4 first:mt-0 text-foreground border-b border-border/40 pb-2" {...props} />
        ),
        h2: ({ node: _, ...props }) => (
          <h2 className="text-xl font-semibold tracking-tight mt-6 mb-3 first:mt-0 text-foreground border-b border-border/20 pb-2" {...props} />
        ),
        h3: ({ node: _, ...props }) => (
          <h3 className="text-lg font-semibold tracking-tight mt-4 mb-2 first:mt-0 text-foreground" {...props} />
        ),
        h4: ({ node: _, ...props }) => (
          <h4 className="text-base font-semibold mt-4 mb-2 first:mt-0 text-foreground" {...props} />
        ),
        p: ({ node: _, ...props }) => (
          <p className="leading-relaxed mb-4 last:mb-0 text-foreground/90" {...props} />
        ),
        a: ({ node: _, href, ...props }) => (
          <a
            href={href}
            className="text-primary hover:text-primary/80 underline underline-offset-4 transition-colors"
            target="_blank"
            rel="noopener noreferrer"
            {...props}
          />
        ),
        ul: ({ node: _, ...props }) => (
          <ul className="list-disc list-outside ml-6 mb-4 space-y-1.5 text-foreground/90" {...props} />
        ),
        ol: ({ node: _, ...props }) => (
          <ol className="list-decimal list-outside ml-6 mb-4 space-y-1.5 text-foreground/90" {...props} />
        ),
        li: ({ node: _, ...props }) => (
          <li className="leading-relaxed" {...props} />
        ),
        blockquote: ({ node: _, ...props }) => (
          <blockquote className="border-l-4 border-primary/60 pl-4 ml-0 my-4 italic text-muted-foreground bg-primary/5 rounded-r-lg py-1 pr-2" {...props} />
        ),
        hr: ({ node: _, ...props }) => (
          <hr className="my-6 border-border/40" {...props} />
        ),
        table: ({ node: _, ...props }) => (
          <div className="my-4 overflow-x-auto rounded-xl border border-border/40 shadow-sm">
            <table className="w-full text-sm" {...props} />
          </div>
        ),
        thead: ({ node: _, ...props }) => (
          <thead className="bg-muted/50 border-b border-border/40" {...props} />
        ),
        tbody: ({ node: _, ...props }) => (
          <tbody className="divide-y divide-border/20" {...props} />
        ),
        tr: ({ node: _, ...props }) => (
          <tr className="hover:bg-muted/30 transition-colors" {...props} />
        ),
        th: ({ node: _, ...props }) => (
          <th className="text-left font-semibold px-4 py-3 text-foreground/90 first:rounded-tl-lg [overflow-wrap:normal]" {...props} />
        ),
        td: ({ node: _, ...props }) => (
          <td className="px-4 py-3 text-foreground/80 [overflow-wrap:normal]" {...props} />
        ),
        code: ({ node: _, className, children, ...props }) => {
          const isInline = !className;
          const code = String(children).replace(/\n$/, "");
          if (isInline) {
            return <code className="bg-muted rounded px-1.5 py-0.5 text-sm font-mono text-primary" {...props}>{children}</code>;
          }
          return <CodeBlock code={code} language={className?.replace("language-", "")} maxHeight={300} />;
        },
        pre: ({ node: _, children, ...props }) => {
          return <pre {...props}>{children}</pre>;
        },
        strong: ({ node: _, ...props }) => (
          <strong className="font-semibold text-foreground" {...props} />
        ),
        em: ({ node: _, ...props }) => (
          <em className="italic text-foreground/80" {...props} />
        ),
      }}
    />
  );
}

function AnswerSkeleton({ thinking = false, agentName, agentIcon }: { thinking?: boolean; agentName?: string; agentIcon?: string }) {
  return (
    <div className="w-full space-y-4 py-1">
      {agentName && (
        <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
          <span>{agentIcon}</span>
          <span className="font-medium">{agentName} is working...</span>
        </div>
      )}
      {!agentName && thinking && (
        <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
          <Loader2 className="size-4 animate-spin text-primary" />
          <span className="font-medium">Analyzing codebase...</span>
        </div>
      )}
      <div className="space-y-3">
        <div className="flex items-center gap-2">
          <div className="h-4 w-24 bg-muted/70 rounded-md animate-pulse" />
        </div>
        <div className="space-y-2.5">
          <div className="h-4 bg-muted/60 rounded-md w-full animate-pulse" style={{ animationDelay: "0ms" }} />
          <div className="h-4 bg-muted/60 rounded-md w-[92%] animate-pulse" style={{ animationDelay: "75ms" }} />
          <div className="h-4 bg-muted/60 rounded-md w-[78%] animate-pulse" style={{ animationDelay: "150ms" }} />
        </div>
        <div className="h-px bg-border/40 my-3" />
        <div className="space-y-2.5">
          <div className="h-4 bg-muted/60 rounded-md w-full animate-pulse" style={{ animationDelay: "225ms" }} />
          <div className="h-4 bg-muted/60 rounded-md w-[88%] animate-pulse" style={{ animationDelay: "300ms" }} />
        </div>
        <div className="mt-4 h-[120px] bg-muted/40 rounded-lg animate-pulse border border-border/20" style={{ animationDelay: "400ms" }} />
        <div className="space-y-2.5 mt-3">
          <div className="h-4 bg-muted/60 rounded-md w-[95%] animate-pulse" style={{ animationDelay: "500ms" }} />
          <div className="h-4 bg-muted/60 rounded-md w-[65%] animate-pulse" style={{ animationDelay: "575ms" }} />
        </div>
      </div>
    </div>
  );
}

function CodeSkeleton() {
  return (
    <div className="space-y-3 py-1">
      <div className="flex items-center gap-2">
        <div className="h-3.5 w-20 bg-muted/60 rounded-md animate-pulse" />
      </div>
      <div className="space-y-2">
        <div className="h-4 bg-muted/50 rounded w-full animate-pulse" style={{ animationDelay: "50ms" }} />
        <div className="h-4 bg-muted/50 rounded w-[85%] animate-pulse" style={{ animationDelay: "100ms" }} />
        <div className="h-4 bg-muted/50 rounded w-[70%] animate-pulse" style={{ animationDelay: "150ms" }} />
      </div>
      <div className="flex items-center gap-2 mt-3">
        <div className="h-5 w-5 rounded bg-muted/40 animate-pulse" />
        <div className="h-5 w-5 rounded bg-muted/40 animate-pulse" style={{ animationDelay: "100ms" }} />
        <div className="h-5 w-5 rounded bg-muted/40 animate-pulse" style={{ animationDelay: "200ms" }} />
      </div>
    </div>
  );
}

function SkeletonLoader({ thinking = false, variant = "answer", agentName, agentIcon }: { thinking?: boolean; variant?: "answer" | "code"; agentName?: string; agentIcon?: string }) {
  if (variant === "code") {
    return <CodeSkeleton />;
  }
  return <AnswerSkeleton thinking={thinking} agentName={agentName} agentIcon={agentIcon} />;
}

// Build a static PipelineState from a recorded PipelineStep[] for historical turns.
export default function SearchSessionForm({ repoName }: SearchSessionFormProps) {
  const { t } = useTranslation();
  const { data: repos = [] } = useRepositories();
  const setSelectedRepo = useRepoStore((state) => state.setSelectedRepo);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [showIndexingDialog, setShowIndexingDialog] = useState(false);

  const [currentSessionId, setCurrentSessionId] = useState<string | undefined>();
  const scrollRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  // Whether the view should follow the stream. Unpinned when the user scrolls
  // away from the bottom; re-pinned when they scroll back down (or send/click).
  const pinnedRef = useRef(true);
  const [showScrollBtn, setShowScrollBtn] = useState(false);
  const searchParams = useSearchParams();
  const router = useRouter();
  const sessionIdParam = searchParams.get("session");
  const hasProcessedInitialPrompt = useRef<boolean>(false);

  const [queryMode, setQueryMode] = useState<QueryMode>("fast");
  const [mounted, setMounted] = useState(false);

  // Live pipeline + citation graph hooks for the active streaming turn.
  const pipelineHook = useAgentPipeline();
  const abortCtrl = useAbortController();
  const tokenBatcherRef = useRef<TokenBatcher | null>(null);
  const [thinkingContent, setThinkingContent] = useState("");

  // Retained only so the session-reset effect can clear it; the historical
  // pipeline UI was removed in favour of the inline streaming status.
  const [, setHistoricalPipelineCollapsed] = useState<Record<number, boolean>>({});

  useEffect(() => {
    const saved = localStorage.getItem("queryMode") as QueryMode;
    if (saved) setQueryMode(saved);
    setMounted(true);
  }, []);

  useEffect(() => {
    if (mounted) localStorage.setItem("queryMode", queryMode);
  }, [queryMode, mounted]);

  const queryClient = useQueryClient();
  const { data: historyMessages, isLoading: isHistoryLoading } = useChatMessages(currentSessionId);



  const repo = repos.find(r => r.id === repoName || r.name === decodeURIComponent(repoName));

  useEffect(() => {
    if (repo) {
      setSelectedRepo(repo);
    }
  }, [repo, setSelectedRepo]);

  const doScrollToBottom = useCallback((behavior: ScrollBehavior = "smooth") => {
    const container = scrollContainerRef.current;
    if (!container) return;
    container.scrollTo({ top: container.scrollHeight, behavior });
  }, []);

  useEffect(() => {
    if (!pinnedRef.current) return;
    doScrollToBottom(isGenerating ? "instant" : "smooth");
  }, [messages, doScrollToBottom, isGenerating]);

  useEffect(() => {
    const el = scrollContainerRef.current;
    if (!el) return;
    let ticking = false;
    const onScroll = () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        const distToBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
        pinnedRef.current = distToBottom < 200;
        setShowScrollBtn(distToBottom > 200);
        ticking = false;
      });
    };
    onScroll();
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => el.removeEventListener("scroll", onScroll);
  }, []);

  const scrollToBottom = useCallback(() => {
    pinnedRef.current = true;
    doScrollToBottom("smooth");
  }, [doScrollToBottom]);

  useEffect(() => {
    if (historyMessages) {
      // Don't clobber an answer that is still streaming in the background for
      // this view — the in-flight sync effect owns the messages until it ends.
      const inflightEntry = findInflightForView(
        useInflightChatStore.getState().entries,
        currentSessionId,
        repo?.name,
      );
      if (inflightEntry && inflightEntry.status === "streaming") return;

      const formatted: Message[] = historyMessages.map(m => ({
        role: m.role as "user" | "assistant",
        content: m.content,
        context: m.context,
        diagrams: m.diagrams,
      }));
      setMessages(formatted);
      pinnedRef.current = true;
      requestAnimationFrame(() => {
        doScrollToBottom("instant");
      });
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [historyMessages]);

  // Re-hydrate + live-sync from the in-flight chat store. This is what makes a
  // streaming answer survive navigating to another tab and back: the streaming
  // loop keeps writing to the store even after this component unmounted, and on
  // return we subscribe so tokens continue to appear live. No-op in the normal
  // case (no in-flight entry for this view), so normal chat is unaffected.
  useEffect(() => {
    const sync = () => {
      const entry = findInflightForView(
        useInflightChatStore.getState().entries,
        currentSessionId,
        repo?.name,
      );
      if (!entry) return;
      setMessages(entry.messages as Message[]);
      setIsGenerating(entry.status === "streaming");
    };
    sync();
    const unsub = useInflightChatStore.subscribe(sync);
    return unsub;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentSessionId, repo?.name]);

  useEffect(() => {
    if (sessionIdParam) {
      if (sessionIdParam !== currentSessionId) {
        setCurrentSessionId(sessionIdParam);
      }
    } else if (currentSessionId && !isGenerating) {
      // Keep messages if an answer is still streaming for this session.
      const entry = findInflightForView(
        useInflightChatStore.getState().entries,
        currentSessionId,
        repo?.name,
      );
      if (entry && entry.status === "streaming") return;
      setCurrentSessionId(undefined);
      setMessages([]);
      pipelineHook.reset();
      setHistoricalPipelineCollapsed({});
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionIdParam, currentSessionId, isGenerating]);

  useEffect(() => {
    const initialPrompt = searchParams.get("initialPrompt");
    if (initialPrompt && messages.length === 0 && !isGenerating && !isHistoryLoading && repo && !hasProcessedInitialPrompt.current) {
      hasProcessedInitialPrompt.current = true;
      handleSubmit(initialPrompt);

      const newParams = new URLSearchParams(searchParams.toString());
      newParams.delete("initialPrompt");
      const queryString = newParams.toString();
      const newUrl = `${window.location.pathname}${queryString ? `?${queryString}` : ""}`;
      router.replace(newUrl);
    }
  }, [searchParams, messages.length, isGenerating, isHistoryLoading, repo]);

  const handleSubmit = async (query: string) => {
    if (!query.trim() || !repo) return;

    if (repo.status !== "completed" && repo.status !== "indexed") {
      setShowIndexingDialog(true);
      return;
    }

    const userMsg: Message = { role: "user", content: query };
    const assistantMsg: Message = { role: "assistant", content: "", context: [] };

    const subId = crypto.randomUUID();
    const inflight = useInflightChatStore.getState();
    // liveMessages is tracked outside React so the streaming loop keeps
    // updating the in-flight store even after this component unmounts (the
    // user navigated to another tab). `commit` mirrors to store + local state.
    let liveMessages: Message[] = [...messages, userMsg, assistantMsg];
    const commit = (updater: (prev: Message[]) => Message[]) => {
      liveMessages = updater(liveMessages);
      inflight.update(subId, liveMessages);
      setMessages(liveMessages);
    };

    setMessages(liveMessages);
    setInputValue("");
    // Sending a new message always re-pins the view to the bottom.
    pinnedRef.current = true;
    setIsGenerating(true);
    pipelineHook.reset();
    setThinkingContent("");

    const registerStream = useActiveStreamStore.getState().registerStream;
    const setStreamSessionId = useActiveStreamStore.getState().setStreamSessionId;
    const completeStream = useActiveStreamStore.getState().completeStream;
    const failStream = useActiveStreamStore.getState().failStream;
    registerStream(subId, currentSessionId, repo?.name);
    inflight.start(subId, currentSessionId, repo?.name, liveMessages);

    try {
      const controller = abortCtrl.createController();
      const response = await chatService.answerStream(
        repo.id, query, queryMode, 5, currentSessionId, controller.signal
      );

      let sessionId: string | undefined;

      for await (const event of parseSSEStream(response)) {
        switch (event.type) {
          case "step": {
            const stepData = event.data as Record<string, unknown>;
            const stepName = (stepData.step as string) || "";
            const isHweiStep = stepName.startsWith("hwei_");
            // Feed every step into the live pipeline hook.
            pipelineHook.onStepEvent(stepData);
            // Mark agent as completed once status transitions.
            const stepStatus = stepData.status as string | undefined;
            if (stepStatus === "completed" || stepStatus === "failed") {
              const agentId = stepName.split("_")[0];
              if (agentId) pipelineHook.onAgentComplete(agentId);
            }
            if (queryMode === "thinking" || isHweiStep) {
              commit(prev => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                const steps = [...(last.trace || []), stepData as PipelineStep];
                updated[updated.length - 1] = {
                  ...last,
                  trace: queryMode === "thinking" ? steps : last.trace,
                  diagramLoading: isHweiStep ? true : last.diagramLoading,
                };
                return updated;
              });
            }
            break;
          }
          case "progress": {
            pipelineHook.onProgressEvent(event.data as Record<string, unknown>);
            break;
          }
          case "thinking": {
            const token = (event.data as { content: string }).content;
            setThinkingContent(prev => prev + token);
            break;
          }
          case "token": {
            const tokenContent = (event.data as { content: string }).content;
            if (!tokenBatcherRef.current) {
              tokenBatcherRef.current = new TokenBatcher((accumulated) => {
                commit(prev => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  updated[updated.length - 1] = { ...last, content: last.content + accumulated };
                  return updated;
                });
              }, 50);
            }
            tokenBatcherRef.current.push(tokenContent);
            break;
          }
          case "context": {
            const citations = (event.data as { citations: Citation[] }).citations;
            commit(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = { ...last, context: citations };
              return updated;
            });
            break;
          }
          case "graph": {
            const graphPayload = event.data as { nodes: any[]; edges: any[] };
            const gd: GraphData = { nodes: graphPayload.nodes, edges: graphPayload.edges, stats: { total_nodes: graphPayload.nodes.length, total_edges: graphPayload.edges.length, by_type: {}, by_file: {} } };
            commit(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = { ...last, graph: gd };
              return updated;
            });
            break;
          }
          case "diagram": {
            const diagramData = event.data as { diagrams: DiagramEntry[] };
            commit(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = { ...last, diagrams: diagramData.diagrams, diagramLoading: false };
              return updated;
            });
            break;
          }
          case "done": {
            const doneData = event.data as { session_id?: string; trace?: PipelineStep[]; duration_ms?: number };
            sessionId = doneData.session_id;
            if (sessionId) {
              setStreamSessionId(subId, sessionId);
              inflight.setSession(subId, sessionId);
            }
            completeStream(subId);
            setIsGenerating(false);
            // Mark live pipeline as done (auto-collapse after delay).
            pipelineHook.onPipelineDone();
            if (sessionId && !currentSessionId) {
              setCurrentSessionId(sessionId);
              const params = new URLSearchParams(searchParams.toString());
              params.set("session", sessionId);
              router.replace(`?${params.toString()}`);
            }
            commit(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              const finalTrace = doneData.trace || last.trace;
              updated[updated.length - 1] = {
                ...last,
                trace: finalTrace,
                duration_ms: doneData.duration_ms,
                traceCollapsed: true,
                thinking: thinkingContent || undefined,
                diagramLoading: false,
              };
              return updated;
            });
            tokenBatcherRef.current?.flush();
            tokenBatcherRef.current = null;
            break;
          }
          case "error": {
            const rawMessage = (event.data as { message: string }).message;
            let userMessage = rawMessage;
            if (
              rawMessage.includes("not supported") ||
              rawMessage.includes("model_not_supported") ||
              rawMessage.includes("400") ||
              rawMessage.includes("api_key") ||
              rawMessage.includes("invalid_request_error") ||
              rawMessage.includes("rate_limit") ||
              rawMessage.includes("insufficient_quota")
            ) {
              userMessage = t("searchSession.serviceError");
            }
            failStream(subId, userMessage);
            showError(userMessage);
            tokenBatcherRef.current?.flush();
            tokenBatcherRef.current = null;
            break;
          }
        }
      }

      queryClient.invalidateQueries({ queryKey: chatSessionsKeys.all });
    } catch (error: unknown) {
      if (error instanceof DOMException && error.name === "AbortError") {
        pipelineHook.onCancelled();
        commit(prev => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last.role === "assistant") {
            updated[updated.length - 1] = { ...last, stopped: true };
          }
          return updated;
        });
        tokenBatcherRef.current?.flush();
        tokenBatcherRef.current = null;
        failStream(subId, "Cancelled");
      } else {
        const errorMessage = error instanceof Error ? error.message : t("searchSession.failedToGetAnswer");
        showError(errorMessage);
        commit(prev => prev.slice(0, -1));
        failStream(subId, errorMessage);
      }
      queryClient.invalidateQueries({ queryKey: chatSessionsKeys.all });
    } finally {
      setIsGenerating(false);
      tokenBatcherRef.current?.destroy();
      tokenBatcherRef.current = null;
      // Mark the in-flight entry done so a returning component stops showing a
      // spinner, then drop it shortly after (history now holds the answer).
      inflight.finish(subId);
      setTimeout(() => useInflightChatStore.getState().remove(subId), 5000);
    }
  };

  const turns = useMemo(() => {
    const result = [];
    for (let i = 0; i < messages.length; i++) {
      if (messages[i].role === "user") {
        result.push({
          user: messages[i],
          assistant: messages[i + 1]?.role === "assistant" ? messages[i + 1] : undefined
        });
        if (messages[i + 1]?.role === "assistant") i++;
      }
    }
    return result;
  }, [messages]);

  if (!repo && repos.length > 0) {
    return <div className="p-8 text-center text-red-500">{t("searchSession.repoNotFound", { name: repoName })}</div>;
  }

  return (
    <div className="relative flex h-full w-full flex-1 flex-col text-foreground overflow-hidden selection:bg-primary/20">
      <div ref={scrollContainerRef} className="flex-1 min-h-0 w-full overflow-y-auto">
        <div className="w-full px-3 pb-40 md:px-6">

          {turns.length === 0 && (
            <div className="flex h-full flex-col items-center justify-center space-y-6 pt-24">
              <motion.div
                className="flex flex-col items-center gap-4"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
              >
                <div className="relative">
                  <div className="flex items-center justify-center h-14 w-14 rounded-2xl bg-primary/10 border border-primary/15">
                    <Bird className="size-7 text-primary" />
                  </div>
                  <div className="absolute -inset-2 bg-primary/5 rounded-3xl blur-lg -z-10" />
                </div>
                <div className="text-center space-y-1.5">
                  <h1 className="text-xl font-semibold">{t("searchSession.askAbout", { repoName: repo?.name || "your code" })}</h1>
                  <p className="text-sm text-muted-foreground">{t("searchSession.subtitle")}</p>
                </div>
              </motion.div>

              <motion.div
                className="flex flex-wrap justify-center gap-2 max-w-lg"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.3, duration: 0.4 }}
              >
                {[
                  { icon: Code2, text: t("searchSession.suggestion.entryPoints") },
                  { icon: GitBranch, text: t("searchSession.suggestion.callChain") },
                  { icon: Search, text: t("searchSession.suggestion.rateLimiting") },
                ].map((s) => {
                  const Icon = s.icon;
                  return (
                    <button
                      key={s.text}
                      onClick={() => handleSubmit(s.text)}
                      className="flex items-center gap-1.5 text-xs px-3 py-2 rounded-lg bg-card/60 border border-border/30 hover:border-primary/30 hover:bg-card text-muted-foreground hover:text-foreground transition-all duration-200 cursor-pointer"
                    >
                      <Icon className="h-3 w-3 shrink-0" />
                      {s.text}
                    </button>
                  );
                })}
              </motion.div>
            </div>
          )}

          <AnimatePresence mode="popLayout">
          {turns.map((turn, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3 }}
              className="grid grid-cols-1 lg:grid-cols-2 gap-5 pt-10 border-t border-border/30 pb-12 mt-4 first:border-0 first:mt-0 w-full"
            >
              <div className="flex max-h-fit min-w-0 flex-col lg:sticky lg:top-4 self-start border border-border/30 rounded-xl p-4 bg-card/30">
                <div className={cn(
                  "w-full break-words font-semibold tracking-tight text-foreground whitespace-pre-wrap",
                  turn.user.content.length > 200 ? "text-base lg:text-lg" : "text-lg xl:text-xl"
                )}>
                  <MarkdownComponents>
                    {turn.user.content}
                  </MarkdownComponents>
                </div>

                <div className="mt-2 flex items-center gap-2">
                  {queryMode === "thinking" ? (
                    <span className="inline-flex items-center gap-1 rounded-md bg-amber-500/10 px-2 py-1 text-[10px] font-medium text-amber-600 dark:text-amber-400">
                      <Brain className="size-3" />
                      {t("searchSession.queryMode.thinking")}
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-md bg-blue-500/10 px-2 py-1 text-[10px] font-medium text-blue-600 dark:text-blue-400">
                      <Zap className="size-3" />
                      {t("searchSession.queryMode.fast")}
                    </span>
                  )}
                </div>

                <div className="mt-2 flex items-center gap-2 text-xs text-muted-foreground/50">
                  <Search className="h-3 w-3" />
                  <span>{t("searchSession.searchedAcross", { repoName: repo?.name || "repository" })}</span>
                </div>

                {(turn.assistant || (isGenerating && idx === turns.length - 1)) ? (
                  <div className="mt-4">
                    {/* Agent pipeline/council removed — the live status now
                        shows inline in the response (the SkeletonLoader below,
                        with the running agent), same as fast mode. Thinking mode
                        simply streams through more, more detailed steps. */}
                    {(turn.assistant?.thinking || (isGenerating && idx === turns.length - 1 && thinkingContent)) ? (
                      <ThinkingPanel
                        content={turn.assistant?.thinking || thinkingContent}
                        isStreaming={isGenerating && idx === turns.length - 1}
                      />
                    ) : null}
                    <motion.div layout className="bg-card/60 border border-border/30 relative flex flex-col gap-1 rounded-xl p-5 text-foreground/90 [&_pre]:my-2 min-h-[120px]">
                      <AnimatePresence mode="popLayout">
                      {turn.assistant ? (
                        <motion.div
                          key="content"
                          initial={{ opacity: 0, filter: "blur(4px)" }}
                          animate={{ opacity: 1, filter: "blur(0px)" }}
                          transition={{ duration: 0.4, ease: "easeOut" }}
                        >
                          <MarkdownComponents>
                            {turn.assistant.content}
                          </MarkdownComponents>
                        </motion.div>
                      ) : (
                        <motion.div
                          key="skeleton"
                          exit={{ opacity: 0, scale: 0.97 }}
                          transition={{ duration: 0.2 }}
                        >
                          <SkeletonLoader
                            thinking={isGenerating && idx === turns.length - 1 && queryMode === "thinking"}
                            agentName={pipelineHook.state.steps.find(s => s.status === "running")?.agentName}
                            agentIcon={AGENT_META[pipelineHook.state.steps.find(s => s.status === "running")?.agentId ?? ""]?.icon}
                          />
                        </motion.div>
                      )}
                      </AnimatePresence>
                      {turn.assistant?.diagrams && turn.assistant.diagrams.length > 0 && (
                        <div className="mt-4 space-y-3">
                          {turn.assistant.diagrams.map((d, i) => {
                            const labels: Record<string, string> = {
                              sequence: "Sequence Diagram",
                              architecture: "Architecture Diagram",
                              class_diagram: "Class Diagram",
                              erd: "Entity Relationship Diagram",
                              state_diagram: "State Diagram",
                              activity_diagram: "Activity Diagram",
                              use_case: "Use Case Diagram",
                            };
                            return (
                            <div key={i} className="rounded-lg border border-border/30 overflow-hidden">
                              <div className="px-3 py-1.5 bg-muted/30 border-b border-border/30 text-xs font-medium text-muted-foreground">
                                {labels[d.type] || "Diagram"}
                              </div>
                              {d.mermaid_code ? (
                                <MermaidDiagram chart={d.mermaid_code} title={labels[d.type] || "Diagram"} />
                              ) : null}
                            </div>
                            );
                          })}
                        </div>
                      )}
                      {turn.assistant?.diagramLoading && !(turn.assistant?.diagrams && turn.assistant.diagrams.length > 0) && (
                        <div className="mt-4 rounded-lg border border-border/30 overflow-hidden">
                          <div className="px-3 py-1.5 bg-muted/30 border-b border-border/30 text-xs font-medium text-muted-foreground flex items-center gap-2">
                            <span className="inline-block size-3 animate-spin rounded-full border-2 border-muted-foreground/30 border-t-muted-foreground" />
                            Generating diagram...
                          </div>
                          <div className="p-4 flex items-center justify-center h-48 bg-muted/10">
                            <div className="space-y-3 w-full max-w-md">
                              <div className="h-3 bg-muted/30 rounded w-3/4 animate-pulse" />
                              <div className="h-3 bg-muted/30 rounded w-1/2 animate-pulse" />
                              <div className="h-3 bg-muted/30 rounded w-2/3 animate-pulse" />
                            </div>
                          </div>
                        </div>
                      )}
                    </motion.div>

                    <div className="mt-3 flex items-center gap-1">
                      {turn.assistant && <CopyButton content={turn.assistant?.content || ""} />}
                    </div>
                  </div>
                ) : null}
              </div>

              <div className="min-w-0 mt-4 lg:mt-0 overflow-hidden">
                <div className="lg:sticky lg:top-4 self-start min-w-0 border border-border/30 rounded-xl bg-card/30 overflow-hidden">
                  <div className="px-4 h-10 flex items-center border-b border-border/30">
                    <span className="text-xs font-semibold text-muted-foreground/70 uppercase tracking-wider">Sources</span>
                  </div>
                  <div className="space-y-3 p-3">
                    <div className="min-h-[60px]">
                      <AnimatePresence mode="popLayout">
                      {turn.assistant?.context && turn.assistant.context.length > 0 ? (
                        <motion.div
                          key="context"
                          initial={{ opacity: 0, filter: "blur(4px)" }}
                          animate={{ opacity: 1, filter: "blur(0px)" }}
                          transition={{ duration: 0.4, ease: "easeOut" }}
                        >
                          <div className="flex flex-col gap-2">
                            {turn.assistant.context.map((ctx, i) => (
                              <ContextSnippet key={i} context={ctx} repo={repo} />
                            ))}
                          </div>
                        </motion.div>
                      ) : (
                        (isGenerating && idx === turns.length - 1) ? (
                          <motion.div
                            key="context-skeleton"
                            exit={{ opacity: 0, scale: 0.97 }}
                            transition={{ duration: 0.2 }}
                          >
                            <SkeletonLoader
                              thinking={queryMode === "thinking"}
                              variant="code"
                              agentName={pipelineHook.state.steps.find(s => s.status === "running")?.agentName}
                              agentIcon={AGENT_META[pipelineHook.state.steps.find(s => s.status === "running")?.agentId ?? ""]?.icon}
                            />
                          </motion.div>
                        ) : null
                      )}
                      </AnimatePresence>
                    </div>
                  </div>
                </div>
              </div>

            </motion.div>
          ))}
          </AnimatePresence>
          <div ref={scrollRef} className="h-1" />
        </div>
      </div>

      <div className="absolute bottom-0 left-0 right-0 z-20 pointer-events-none">
        <div className="absolute bottom-0 left-0 right-0 h-48 bg-gradient-to-t from-background via-background/90 to-transparent pointer-events-none" />
        <div className="relative mx-auto max-w-3xl w-full px-3 md:px-6 py-6 pointer-events-auto flex flex-col items-center gap-2">
          <div className="relative z-10 mb-3">
            {showScrollBtn && (
              <button
                onClick={scrollToBottom}
                className="rounded-full bg-card/95 border border-border/40 p-2.5 backdrop-blur-md shadow-[0_4px_20px_-4px_rgba(0,0,0,0.35)] hover:bg-muted hover:shadow-[0_6px_24px_-4px_rgba(0,0,0,0.45)] transition-all cursor-pointer"
              >
                <ArrowDown className="size-4 text-muted-foreground" />
              </button>
            )}
          </div>
          {isGenerating && (
            <button
              onClick={() => { abortCtrl.abort(); setIsGenerating(false); pipelineHook.onCancelled(); }}
              className="flex items-center gap-2 px-4 py-2 rounded-full bg-red-500/10 border border-red-500/20 text-red-400 text-xs font-medium hover:bg-red-500/20 transition-colors cursor-pointer"
            >
              <span className="w-2 h-2 rounded-sm bg-red-400" />
              Stop
            </button>
          )}
          <PromptInput
            value={inputValue}
            onChange={setInputValue}
            onSubmit={handleSubmit}
            placeholder={t("searchSession.followUpPlaceholder")}
            className="mx-auto shadow-2xl shadow-primary/5"
            contentClassName="rounded-3xl backdrop-blur-xl bg-card/80 border border-border/50 shadow-lg shadow-primary/5 ring-4 ring-primary/5"
            queryMode={queryMode}
            onModeChange={setQueryMode}
          />
        </div>
      </div>

      <Dialog open={showIndexingDialog} onOpenChange={setShowIndexingDialog}>
        <DialogContent className="sm:max-w-md border-border/50 backdrop-blur-2xl">
          <DialogHeader className="flex flex-col items-center gap-4 py-4 text-center">
            <div className="relative flex items-center justify-center size-16 bg-primary/10 rounded-full ring-8 ring-primary/5">
              <FolderGit2 className="size-8 text-primary" />
            </div>
            <div className="space-y-2">
              <DialogTitle className="text-xl font-bold tracking-tight">{t("searchSession.indexingRequired.title")}</DialogTitle>
              <DialogDescription className="text-muted-foreground">
                {t("searchSession.indexingRequired.description")}
              </DialogDescription>
            </div>
          </DialogHeader>
          <DialogFooter className="flex-col sm:flex-row gap-3 pt-4 sm:pt-0">
            <Button
              variant="outline"
              className="w-full sm:w-auto"
              onClick={() => setShowIndexingDialog(false)}
            >
              {t("common.cancel")}
            </Button>
            <Button
              className="w-full sm:w-auto"
              onClick={() => {
                setShowIndexingDialog(false);
                router.push("/repositories");
              }}
            >
              {t("searchSession.goToIndexing")}
              <ArrowRight className="ml-2 size-4" />
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
