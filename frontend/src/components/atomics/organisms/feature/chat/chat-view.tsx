"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { chatService } from "@/services/chat.service";
import { parseSSEStream } from "@/libs/sse-parser";
import { TokenBatcher } from "@/libs/token-batcher";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useChatMessages, chatKeys } from "@/hooks/use-chat-messages";
import { useAgentPipeline } from "@/hooks/use-agent-pipeline";
import { useAbortController } from "@/hooks/use-abort-controller";
import { useSessionGeneration } from "@/hooks/use-session-generation";
import { initSSECacheBridge, drainInvalidations, invalidateChatSessions } from "@/libs/sse-cache-bridge";
import { showError } from "@/libs/toast";
import { loadSessionMeta, saveSessionMeta } from "@/libs/chat-meta-store";
import { chatSessionsKeys } from "@/hooks/use-chat-sessions";
import type { Citation, QueryMode, PipelineStep, DiagramEntry } from "@/types/chat.types";
import type { GraphData } from "@/types/graph.types";
import { useTranslation } from "@/i18n/use-translation";
import { useRepoStore } from "@/stores/repo-store";
import { useActiveStreamStore } from "@/stores/active-stream-store";
import { useInflightChatStore, findInflightForView } from "@/stores/inflight-chat-store";

import { ArrowDown } from "lucide-react";
import { MessageList, type MessageListHandle } from "./message-list";
import { PromptInput, AttachmentsCarousel, type Attachment, makeAttachmentId } from "@/components/atomics/organisms/layout/prompt-input";
import { StreamingCursor } from "./streaming-cursor";
import { ChatErrorBoundary } from "@/components/atomics/organisms/layout/chat-error-boundary";
import { Button } from "@/components/ui/button";
import { useSourcePanel } from "@/contexts/source-panel-context";

interface ChatViewProps {
  repoName: string;
  initialPromptValue?: string;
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
  suggestedQuestions?: string[];
  queryMode?: "fast" | "thinking";
  // Attachment metadata for displaying cards in bubble (not re-sent)
  attachments?: { id: string; content: string }[];
  questionText?: string;
}

export function ChatView({ repoName: _repoName, initialPromptValue }: ChatViewProps) {
  void _repoName;
  const { t } = useTranslation();
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const setSelectedRepo = useRepoStore((state) => state.setSelectedRepo);

  const registerStream = useActiveStreamStore((s) => s.registerStream);
  const setStreamSessionId = useActiveStreamStore((s) => s.setStreamSessionId);
  const completeStream = useActiveStreamStore((s) => s.completeStream);
  const failStream = useActiveStreamStore((s) => s.failStream);

  const sessionIdParam = searchParams.get("session");
  const initialPrompt = initialPromptValue ?? searchParams.get("initialPrompt");

  const repo = useActiveRepo();

  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [queryMode, setQueryMode] = useState<QueryMode>("fast");
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [historicalPipelineCollapsed, setHistoricalPipelineCollapsed] = useState<Record<number, boolean>>({});
  const [currentSessionId, setCurrentSessionId] = useState<string | undefined>();
  const [mounted, setMounted] = useState(false);

  const pipelineHook = useAgentPipeline();
  const abortCtrl = useAbortController();
  const sessionGen = useSessionGeneration();
  const hasProcessedInitialPrompt = useRef(false);
  const tokenBatcherRef = useRef<TokenBatcher | null>(null);

  const { data: historyMessages, isLoading: isHistoryLoading } = useChatMessages(currentSessionId);

  useEffect(() => {
    initSSECacheBridge(queryClient);
  }, [queryClient]);

  useEffect(() => {
    const saved = localStorage.getItem("queryMode") as QueryMode;
    if (saved) setQueryMode(saved);
    setMounted(true);
  }, []);

  useEffect(() => {
    if (mounted) localStorage.setItem("queryMode", queryMode);
  }, [queryMode, mounted]);

  useEffect(() => {
    if (repo) {
      setSelectedRepo(repo);
    }
  }, [repo, setSelectedRepo]);

  useEffect(() => {
    if (sessionIdParam) {
      if (sessionIdParam !== currentSessionId) {
        setCurrentSessionId(sessionIdParam);
        closeSourcePanel(); // close stale sources when switching sessions
      }
    } else if (currentSessionId && !isGenerating) {
      setCurrentSessionId(undefined);
      setMessages([]);
      pipelineHook.reset();
      setHistoricalPipelineCollapsed({});
      closeSourcePanel(); // close when session is deleted/cleared
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionIdParam, currentSessionId, isGenerating]);

  useEffect(() => {
    if (historyMessages && currentSessionId) {
      const inflightEntry = findInflightForView(
        useInflightChatStore.getState().entries,
        currentSessionId,
        repo?.name,
      );
      if (inflightEntry && inflightEntry.status === "streaming") return;

      const meta = loadSessionMeta(currentSessionId);
      setMessages(
        historyMessages.map((m, i) => ({
          role: m.role as "user" | "assistant",
          content: m.content,
          context: m.context,
          diagrams: m.diagrams,
          // Restore ephemeral fields from localStorage
          queryMode: meta[i]?.queryMode,
          suggestedQuestions: meta[i]?.suggestedQuestions,
          attachments: meta[i]?.attachments,
          questionText: meta[i]?.questionText,
        }))
      );
    }
  }, [historyMessages, currentSessionId, repo?.name]);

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
  }, [currentSessionId, repo?.name]);

  useEffect(() => {
    if (
      initialPrompt &&
      messages.length === 0 &&
      !isGenerating &&
      !isHistoryLoading &&
      repo &&
      !hasProcessedInitialPrompt.current
    ) {
      hasProcessedInitialPrompt.current = true;
      handleSubmit(initialPrompt);

      if (!initialPromptValue) {
        const newParams = new URLSearchParams(searchParams.toString());
        newParams.delete("initialPrompt");
        const qs = newParams.toString();
        const pathname = window.location.pathname;
        router.replace(qs ? `${pathname}?${qs}` : pathname);
      }
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams, messages.length, isGenerating, isHistoryLoading, repo]);

  const handleSubmit = async (
    query: string,
    msgAttachments?: { id: string; content: string }[],
    msgQuestion?: string
  ) => {
    if (!query.trim() || !repo) return;

    const gen = sessionGen.bump();
    const topK = 5;

    const userMsg: Message = {
      role: "user",
      content: query,
      queryMode,
      attachments: msgAttachments,
      questionText: msgQuestion,
    };
    const assistantMsg: Message = { role: "assistant", content: "", context: [] };
    let liveMessages = [...messages, userMsg, assistantMsg];
    setMessages(liveMessages);
    setInputValue("");
    setAttachments([]);
    setIsGenerating(true);
    pipelineHook.reset();

    const commit = (updater: (prev: Message[]) => Message[]) => {
      liveMessages = updater(liveMessages);
      setMessages(liveMessages);
      useInflightChatStore.getState().update(streamId, liveMessages);
    };

    let capturedThinking = "";
    let streamDone = false;
    const streamId = crypto.randomUUID();
    
    useInflightChatStore.getState().start(streamId, currentSessionId, repo.name, liveMessages);

    try {
      registerStream(streamId, currentSessionId, repo.name);
      const controller = abortCtrl.createController();
      const response = await chatService.answerStream(
        repo.id,
        query,
        queryMode,
        topK,
        currentSessionId,
        controller.signal,
      );

      let streamSessionId: string | undefined;

      for await (const event of parseSSEStream(response)) {
        if (!sessionGen.isCurrent(gen)) return;

        switch (event.type) {
          case "step": {
            const stepData = event.data as Record<string, unknown>;
            const stepName = (stepData.step as string) || "";
            const isHweiStep = stepName.startsWith("hwei_");
            pipelineHook.onStepEvent(stepData);
            const stepStatus = stepData.status as string | undefined;
            if (stepStatus === "completed" || stepStatus === "failed") {
              const agentId = stepName.split("_")[0];
              if (agentId) pipelineHook.onAgentComplete(agentId);
            }
            if (queryMode === "thinking" || isHweiStep) {
              commit((prev) => {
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
            capturedThinking += token;
            break;
          }
          case "token": {
            const tokenContent = (event.data as { content: string }).content;
            commit((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              const raw = last.content + tokenContent;
              const display = raw.replace(/##\s*SUGGESTED_QUESTIONS[\s\S]*$/, "");
              updated[updated.length - 1] = { ...last, content: display };
              return updated;
            });
            break;
          }
          case "context": {
            const citations = (event.data as { citations: Citation[] }).citations;
            commit((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = { ...last, context: citations };
              return updated;
            });
            break;
          }
          case "graph": {
            const graphPayload = event.data as { nodes: unknown[]; edges: unknown[] };
            const gd: GraphData = {
              nodes: graphPayload.nodes as GraphData["nodes"],
              edges: graphPayload.edges as GraphData["edges"],
              stats: {
                total_nodes: graphPayload.nodes.length,
                total_edges: graphPayload.edges.length,
                by_type: {},
                by_file: {},
              },
            };
            commit((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = { ...last, graph: gd };
              return updated;
            });
            break;
          }
          case "diagram": {
            const diagramData = event.data as { diagrams: DiagramEntry[] };
            commit((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = { ...last, diagrams: diagramData.diagrams, diagramLoading: false };
              return updated;
            });
            break;
          }
          case "done": {
            const doneData = event.data as {
              session_id?: string;
              trace?: PipelineStep[];
              duration_ms?: number;
              suggested_questions?: string[];
            };
            streamSessionId = doneData.session_id;
            pipelineHook.onPipelineDone();

            if (streamSessionId) {
              setStreamSessionId(streamId, streamSessionId);
              useInflightChatStore.getState().setSession(streamId, streamSessionId);
            }
            completeStream(streamId);
            useInflightChatStore.getState().finish(streamId);

            if (streamSessionId && !currentSessionId) {
              setCurrentSessionId(streamSessionId);
              const params = new URLSearchParams(searchParams.toString());
              params.set("session", streamSessionId);
              router.replace(`?${params.toString()}`);
            }

            commit((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              const finalTrace = doneData.trace || last.trace;
              updated[updated.length - 1] = {
                ...last,
                trace: finalTrace,
                duration_ms: doneData.duration_ms,
                traceCollapsed: true,
                thinking: capturedThinking || undefined,
                diagramLoading: false,
                suggestedQuestions: doneData.suggested_questions,
              };
              return updated;
            });
            tokenBatcherRef.current?.flush();
            tokenBatcherRef.current = null;

            streamDone = true;

            // Persist ephemeral metadata to localStorage so it survives reload
            const sid = streamSessionId || currentSessionId;
            if (sid) {
              // Wait for React to apply commit so we grab the final state
              const assistantIdx = liveMessages.length - 1;
              const userIdx = liveMessages.length - 2;
              const userMsg = liveMessages[userIdx];
              const assistantMsg = liveMessages[assistantIdx];
              // Save queryMode + attachments from user message
              if (userMsg?.role === "user") {
                saveSessionMeta(sid, userIdx, {
                  queryMode: userMsg.queryMode,
                  attachments: userMsg.attachments,
                  questionText: userMsg.questionText,
                });
              }
              // Save suggestedQuestions from assistant message
              if (assistantMsg?.role === "assistant" && doneData.suggested_questions?.length) {
                saveSessionMeta(sid, assistantIdx, {
                  suggestedQuestions: doneData.suggested_questions,
                });
              }
            }

            invalidateChatSessions();
            drainInvalidations();
            if (streamSessionId) {
              queryClient.invalidateQueries({ queryKey: chatKeys.messages(streamSessionId) });
            }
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
            showError(userMessage);
            tokenBatcherRef.current?.flush();
            tokenBatcherRef.current = null;
            break;
          }
        }
      }

      // Only invalidate here if the stream ended without a "done" event
      // (unexpected disconnect). The done case already handled it above.
      if (!streamDone) {
        // Mark the inflight entry finished too — leaving it "streaming" would
        // make the store sync below pin isGenerating back to true forever.
        completeStream(streamId);
        useInflightChatStore.getState().finish(streamId);
        queryClient.invalidateQueries({ queryKey: chatSessionsKeys.all });
      }
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === "AbortError") {
        completeStream(streamId);
        useInflightChatStore.getState().finish(streamId);
        pipelineHook.onCancelled();
        commit((prev) => {
          const updated = [...prev];
          const last = updated[updated.length - 1];
          if (last.role === "assistant") {
            updated[updated.length - 1] = { ...last, stopped: true };
          }
          return updated;
        });
        tokenBatcherRef.current?.flush();
        tokenBatcherRef.current = null;
      } else {
        failStream(streamId, err instanceof Error ? err.message : "Unknown error");
        useInflightChatStore.getState().finish(streamId);
        console.error(err);
        const errorMessage = err instanceof Error ? err.message : t("searchSession.failedToGetAnswer");
        showError(errorMessage);
        commit((prev) => prev.slice(0, -1));
      }
      queryClient.invalidateQueries({ queryKey: chatSessionsKeys.all });
    } finally {
      setIsGenerating(false);
      tokenBatcherRef.current?.destroy();
      tokenBatcherRef.current = null;
    }
  };

  const handleStop = useCallback(() => {
    abortCtrl.abort();
  }, [abortCtrl]);

  const handleSuggestionClick = useCallback((question: string) => {
    handleSubmit(question);
  }, [handleSubmit]);

  const handleRetry = useCallback((messageIndex: number) => {
    const userMsg = [...messages].slice(0, messageIndex).reverse().find((m) => m.role === "user");
    if (!userMsg) return;
    setMessages((prev) => prev.slice(0, messageIndex - 1)); // We slice to messageIndex - 1 so the old userMsg is removed as well! Wait!
    // No, messageIndex is the index of the ASSISTANT message. The user message is before it.
    // So we slice up to the user message index. Let's fix this:
    const actualUserIdx = messages.findLastIndex((m, idx) => m.role === "user" && idx < messageIndex);
    if (actualUserIdx === -1) return;
    
    setMessages((prev) => prev.slice(0, actualUserIdx));
    handleSubmit(userMsg.content, userMsg.attachments, userMsg.questionText);
  }, [messages, handleSubmit]);

  const handleFeedback = useCallback(async (messageIndex: number, type: "good" | "bad") => {
    if (!repo || !currentSessionId) return;
    
    const answerMsg = messages[messageIndex];
    const userMsg = [...messages].slice(0, messageIndex).reverse().find((m) => m.role === "user");
    
    if (!answerMsg || !userMsg) return;

    try {
      await chatService.submitFeedback({
        repo_id: repo.id,
        session_id: currentSessionId,
        query: userMsg.content,
        answer: answerMsg.content,
        feedback: type === "good" ? "upvote" : "downvote",
      });
      // Could show a toast here if desired
    } catch (e) {
      console.error("Failed to submit feedback", e);
    }
  }, [repo, currentSessionId, messages]);

  const lastMessage = messages[messages.length - 1];
  const [isAtBottom, setIsAtBottom] = useState(true);
  const [promptHeight, setPromptHeight] = useState(72);
  const promptRef = useRef<HTMLDivElement>(null);
  const { toggleSourcePanel, sourcePanel, registerScrollToMessage, highlightCitation, closeSourcePanel } = useSourcePanel();
  const messageListRef = useRef<MessageListHandle>(null);

  useEffect(() => {
    registerScrollToMessage((index: number) => {
      const userIndex = index > 0 ? index - 1 : index;
      messageListRef.current?.scrollToMessage(userIndex);
    });
  }, [registerScrollToMessage]);

  // Always close source panel when leaving this chat view
  useEffect(() => {
    return () => { closeSourcePanel(); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const el = promptRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setPromptHeight(el.offsetHeight));
    ro.observe(el);
    setPromptHeight(el.offsetHeight);
    return () => ro.disconnect();
  }, []);

  const handleCitationClick = useCallback((messageIndex: number, citationIndex: number) => {
    const msg = messages[messageIndex];
    if (!msg?.context) return;
    const userMsg = [...messages].slice(0, messageIndex).reverse().find((m) => m.role === "user");
    highlightCitation(msg.context, messageIndex, citationIndex, userMsg?.content);
  }, [messages, highlightCitation]);

  return (
    <ChatErrorBoundary>
      <div className="flex flex-col h-full relative">
        <MessageList
          ref={messageListRef}
          messages={messages}
          isGenerating={isGenerating}
          pipelineState={pipelineHook.state}
          onTogglePipeline={pipelineHook.toggle}
          historicalPipelineCollapsed={historicalPipelineCollapsed}
          onScrollStateChange={setIsAtBottom}
          onRetry={handleRetry}
          onOpenSource={(ctx, idx) => {
            const userMsg = [...messages].slice(0, idx).reverse().find((m) => m.role === "user");
            toggleSourcePanel(ctx, idx, userMsg?.content);
          }}
          onCitationClick={handleCitationClick}
          onSuggestionClick={handleSuggestionClick}
          onFeedback={handleFeedback}
          activeSourceIndex={sourcePanel.sourceIndex}
        />
        {isGenerating && lastMessage?.role === "assistant" && !lastMessage.content && <StreamingCursor />}
        {!isAtBottom && (
          <Button
            variant="outline"
            size="icon"
            className="absolute left-1/2 -translate-x-1/2 z-20 size-8 rounded-[var(--radius)] bg-card/90 backdrop-blur-sm border-border hover:bg-card text-foreground"
            style={{ bottom: `${promptHeight + 12}px` }}
            onClick={() => messageListRef.current?.scrollToEnd()}
          >
            <ArrowDown className="size-3.5" />
          </Button>
        )}
        <div
          ref={promptRef}
          className="shrink-0 w-full max-w-3xl mx-auto px-[14px] -translate-x-1 flex flex-col items-center"
        >
            {/* Attachments carousel — fixed height, no layout shift */}
            <AttachmentsCarousel
              attachments={attachments}
              onRemove={(id) => setAttachments((prev) => prev.filter((a) => a.id !== id))}
              onUpdate={(id, content) => {
                const totalChars = attachments.reduce((sum, a) => sum + (a.id === id ? content.length : a.content.length), 0);
                if (totalChars > 6000) {
                  showError("Total content too long", `All attachments combined cannot exceed 6,000 characters.`);
                  return;
                }
                setAttachments((prev) => prev.map((a) => a.id === id ? { ...a, content } : a));
              }}
            />
            <PromptInput
              value={inputValue}
              onChange={setInputValue}
              onSubmit={(q) => {
                const parts = [...attachments.map((a) => a.content), q.trim()].filter(Boolean);
                const snapshotAtts = attachments.length > 0 ? [...attachments] : undefined;
                const snapshotQ = q.trim() || undefined;
                handleSubmit(parts.join("\n\n"), snapshotAtts, snapshotQ);
              }}
              onAttachmentAdd={(att) => {
                const totalChars = attachments.reduce((sum, a) => sum + a.content.length, 0) + att.content.length;
                if (totalChars > 6000) {
                  showError("Total content too long", `All attachments combined cannot exceed 6,000 characters (currently ${totalChars.toLocaleString()}).`);
                  return;
                }
                setAttachments((prev) => [...prev, att]);
              }}
              hasAttachments={attachments.length > 0}
              queryMode={queryMode}
              onModeChange={setQueryMode}
              disabled={isGenerating}
              onStop={handleStop}
            />
          <p
            className="text-center text-[10px] tracking-[0.22em] uppercase my-2.5 text-muted-foreground/60"
            style={{ fontFamily: '"Recursive", ui-monospace, monospace' }}
          >
            ─── EnlesWiki can make mistakes — verify before shipping
          </p>
        </div>
      </div>
    </ChatErrorBoundary>
  );
}
