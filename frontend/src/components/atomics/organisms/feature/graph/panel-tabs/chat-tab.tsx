"use client";

import { useRef, useEffect, useMemo } from "react";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useGraphChat } from "@/hooks/use-graph-chat";
import { parseNodeMentions } from "@/lib/graph/node-mention-parser";
import { Send, Square } from "lucide-react";
import { Button } from "@/components/ui/button";

const QUICK_PROMPTS: Record<string, string[]> = {
  class: ["What calls this?", "Show dependencies", "Explain this class"],
  function: ["Where is this used?", "What does it call?", "Side effects?"],
  method: ["Where is this used?", "What does it call?", "Side effects?"],
  module: ["What exports this?", "Import graph", "Circular deps?"],
  interface: ["What implements this?", "Where is it used?"],
};

export function ChatTab() {
  const repo = useActiveRepo();
  const selectedNodeId = useGraphPageStore((s) => s.selectedNodeId);
  const graphData = useGraphPageStore((s) => s.graphData);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const openRightPanel = useGraphUIStore((s) => s.openRightPanel);

  const { messages, isStreaming, sendMessage, stopStreaming } = useGraphChat(repo?.id ?? null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const selectedNode = useMemo(() => {
    if (!selectedNodeId || !graphData) return null;
    return graphData.nodes.find((n) => n.id === selectedNodeId) ?? null;
  }, [selectedNodeId, graphData]);

  const quickPrompts = selectedNode
    ? QUICK_PROMPTS[selectedNode.type] ?? ["Explain this", "What calls it?"]
    : [];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = () => {
    const query = inputRef.current?.value?.trim();
    if (!query || isStreaming) return;
    inputRef.current!.value = "";
    sendMessage(query);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const renderContent = (content: string) => {
    if (!graphData) return content;
    const segments = parseNodeMentions(content, graphData.nodes);
    return segments.map((seg, i) => {
      if (seg.nodeId) {
        return (
          <button
            key={i}
            onClick={() => {
              selectNode(seg.nodeId!);
              openRightPanel("detail");
            }}
            className="text-primary hover:underline"
          >
            {seg.text}
          </button>
        );
      }
      return <span key={i}>{seg.text}</span>;
    });
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.length === 0 && (
          <div className="flex items-center justify-center h-full text-muted-foreground text-xs text-center px-4">
            {selectedNode
              ? `Ask about ${selectedNode.label}`
              : "Select a node and ask questions about it"}
          </div>
        )}
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`rounded-lg p-2.5 text-xs ${
              msg.role === "assistant"
                ? "bg-muted/30"
                : "bg-primary/10"
            }`}
          >
            <div className="text-[10px] text-muted-foreground mb-1">
              {msg.role === "assistant" ? "AI" : "You"}
            </div>
            <div className="whitespace-pre-wrap leading-relaxed">
              {renderContent(msg.content || (isStreaming ? "..." : ""))}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {quickPrompts.length > 0 && messages.length === 0 && (
        <div className="px-3 pb-2 flex flex-wrap gap-1">
          {quickPrompts.map((prompt) => (
            <button
              key={prompt}
              onClick={() => sendMessage(prompt)}
              className="text-[10px] text-primary bg-primary/10 hover:bg-primary/15 rounded-full px-2 py-0.5 transition-colors"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      <div className="p-3 border-t border-border/20">
        <div className="flex gap-2 items-end">
          <textarea
            ref={inputRef}
            onKeyDown={handleKeyDown}
            placeholder={`Ask about ${selectedNode?.label ?? "this node"}...`}
            rows={1}
            className="flex-1 resize-none rounded-md border border-border/30 bg-muted/20 px-2.5 py-1.5 text-xs focus:outline-none focus:ring-1 focus:ring-primary/50"
          />
          {isStreaming ? (
            <Button variant="ghost" size="icon" className="size-7 shrink-0" onClick={stopStreaming}>
              <Square className="size-3.5" />
            </Button>
          ) : (
            <Button variant="ghost" size="icon" className="size-7 shrink-0" onClick={handleSend}>
              <Send className="size-3.5" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
