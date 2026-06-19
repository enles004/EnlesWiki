"use client";

import { useState, useCallback, useRef } from "react";
import { parseSSEStream } from "@/libs/sse-parser";
import { TokenBatcher } from "@/libs/token-batcher";
import { useAbortController } from "@/hooks/use-abort-controller";
import { useSessionGeneration } from "@/hooks/use-session-generation";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { buildGraphChatContext, contextToSystemMessage } from "@/lib/graph/context-builder";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: number;
}

export function useGraphChat(repoId: string | null) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState<string | undefined>();
  const abortCtrl = useAbortController();
  const sessionGen = useSessionGeneration();
  const batcherRef = useRef<TokenBatcher | null>(null);

  const sendMessage = useCallback(
    async (query: string) => {
      if (!repoId) return;

      const gen = sessionGen.bump();
      const controller = abortCtrl.createController();

      const graphData = useGraphPageStore.getState().graphData;
      const selectedNodeId = useGraphPageStore.getState().selectedNodeId;
      const activeView = useGraphPageStore.getState().activeView;

      let contextPrefix = "";
      if (selectedNodeId && graphData) {
        const ctx = buildGraphChatContext(selectedNodeId, graphData, activeView);
        if (ctx) {
          contextPrefix = contextToSystemMessage(ctx) + "\n\nUser question: ";
        }
      }

      const fullQuery = contextPrefix + query;

      const userMsg: ChatMessage = {
        id: `user-${Date.now()}`,
        role: "user",
        content: query,
        timestamp: Date.now(),
      };

      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: "",
        timestamp: Date.now(),
      };

      setMessages((prev) => [...prev, userMsg, assistantMsg]);
      setIsStreaming(true);

      try {
        const response = await fetch("/api/chat/answer", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            project_id: repoId,
            query: fullQuery,
            mode: "fast",
            top_k: 5,
            session_id: sessionId,
          }),
          signal: controller.signal,
        });

        const batcher = new TokenBatcher((accumulated: string) => {
          if (!sessionGen.isCurrent(gen)) return;
          setMessages((prev) => {
            const next = [...prev];
            next[next.length - 1] = {
              ...next[next.length - 1],
              content: (next[next.length - 1].content || "") + accumulated,
            };
            return next;
          });
        }, 50);
        batcherRef.current = batcher;

        for await (const event of parseSSEStream(response)) {
          if (!sessionGen.isCurrent(gen)) return;

          switch (event.type) {
            case "token":
              batcher.push(event.data.content as string);
              break;
            case "done":
              batcher.flush();
              batcher.destroy();
              if (event.data.session_id && !sessionId) {
                setSessionId(event.data.session_id as string);
              }
              setIsStreaming(false);
              break;
            case "error":
              batcher.flush();
              batcher.destroy();
              setIsStreaming(false);
              break;
          }
        }
      } catch (err: unknown) {
        if (err instanceof Error && err.name !== "AbortError") {
          setIsStreaming(false);
        }
      }
    },
    [repoId, sessionId, abortCtrl, sessionGen],
  );

  const stopStreaming = useCallback(() => {
    abortCtrl.abort();
    batcherRef.current?.flush();
    batcherRef.current?.destroy();
    setIsStreaming(false);
  }, [abortCtrl]);

  const clearChat = useCallback(() => {
    setMessages([]);
    setSessionId(undefined);
  }, []);

  return { messages, isStreaming, sendMessage, stopStreaming, clearChat };
}
