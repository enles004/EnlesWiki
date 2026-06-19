"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface ThinkingPanelProps {
  content: string;
  isStreaming: boolean;
}

export function ThinkingPanel({ content, isStreaming }: ThinkingPanelProps) {
  const [isCollapsed, setIsCollapsed] = useState(false);

  if (!content) return null;

  return (
    <div className="mb-2 rounded-lg border border-white/5 bg-white/[0.02] overflow-hidden">
      <button
        onClick={() => setIsCollapsed(!isCollapsed)}
        className="flex w-full items-center gap-2 px-3 py-1.5 text-left hover:bg-white/[0.03] transition-colors"
      >
        <span className="text-xs text-white/40">
          {isStreaming ? "🧠 Reasoning" : "🧠 Reasoned"}
        </span>
        {isStreaming && (
          <span className="flex gap-0.5">
            <span className="w-1 h-1 rounded-full bg-violet-400 animate-bounce" style={{ animationDelay: "0ms" }} />
            <span className="w-1 h-1 rounded-full bg-violet-400 animate-bounce" style={{ animationDelay: "150ms" }} />
            <span className="w-1 h-1 rounded-full bg-violet-400 animate-bounce" style={{ animationDelay: "300ms" }} />
          </span>
        )}
        <div className="flex-1" />
        {isCollapsed ? (
          <ChevronDown className="h-3 w-3 text-white/30" />
        ) : (
          <ChevronUp className="h-3 w-3 text-white/30" />
        )}
      </button>
      <AnimatePresence>
        {!isCollapsed && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <pre className="px-3 pb-2 text-[11px] text-white/35 font-mono whitespace-pre-wrap break-words max-h-40 overflow-y-auto">
              {content}
            </pre>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
