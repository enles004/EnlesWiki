"use client";

import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { PipelineState, AGENT_META } from "@/types/pipeline.types";
import { ChevronDown, ChevronRight } from "lucide-react";
import { cn } from "@/libs/utils";

interface AgentPipelineProps {
  state: PipelineState;
  onToggle: () => void;
}

export function AgentPipeline({ state, onToggle }: AgentPipelineProps) {
  const { steps, isRunning, isCollapsed } = state;
  const [expandedStep, setExpandedStep] = useState<string | null>(null);

  if (steps.length === 0) return null;

  const completedCount = steps.filter((s) => s.status === "completed").length;

  function toggleStep(agentId: string) {
    setExpandedStep((prev) => (prev === agentId ? null : agentId));
  }

  function getStepElapsed(step: (typeof steps)[number]): string | null {
    if (!step.startedAt) return null;
    const end = step.completedAt ?? Date.now();
    return ((end - step.startedAt) / 1000).toFixed(1);
  }

  function getSegmentColor(step: (typeof steps)[number]): string {
    if (step.status === "completed") return "bg-emerald-500";
    if (step.status === "running") return "bg-violet-500";
    if (step.status === "failed") return "bg-red-500";
    return "bg-muted/60";
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className="mb-3 rounded-lg border border-border/50 bg-muted/30 overflow-hidden"
    >
      <button
        onClick={onToggle}
        aria-label="Toggle agent pipeline"
        aria-expanded={!isCollapsed}
        className="flex w-full items-center gap-2 px-3 py-2 text-left hover:bg-muted/50 transition-colors"
      >
        <span className="relative flex h-2 w-2 shrink-0">
          {isRunning && (
            <motion.span
              className="absolute inline-flex h-full w-full rounded-full bg-violet-400"
              animate={{ scale: [1, 1.8, 1], opacity: [0.75, 0, 0.75] }}
              transition={{ duration: 1.2, repeat: Infinity }}
            />
          )}
          <span
            className={cn(
              "relative inline-flex h-2 w-2 rounded-full",
              isRunning ? "bg-violet-500" : "bg-emerald-500"
            )}
          />
        </span>

        <span className="text-xs text-muted-foreground font-mono whitespace-nowrap">
          {isRunning
            ? `${completedCount}/${steps.length} steps…`
            : `${completedCount} agents done`}
        </span>

        <div className="flex flex-1 items-center gap-0.5 mx-2 overflow-hidden">
          {steps.map((step, idx) => (
            <motion.div
              key={idx}
              className={cn(
                "h-1 flex-1 min-w-[4px] rounded-full transition-colors duration-300",
                getSegmentColor(step)
              )}
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ delay: idx * 0.04, duration: 0.25 }}
              style={{ transformOrigin: "left" }}
            />
          ))}
        </div>

        {isCollapsed ? (
          <ChevronRight className="h-3 w-3 text-muted-foreground/50 shrink-0" />
        ) : (
          <ChevronDown className="h-3 w-3 text-muted-foreground/50 shrink-0" />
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
            <div className="px-3 pb-3 space-y-0.5">
              {steps.map((step, idx) => {
                const meta = AGENT_META[step.agentId];
                const elapsed = getStepElapsed(step);
                const isExpanded = expandedStep === step.agentId;

                return (
                  <div key={`${step.agentId}-${idx}`}>
                    <button
                      onClick={() => toggleStep(step.agentId)}
                      className="flex w-full items-center gap-2 rounded px-1.5 py-1 text-left hover:bg-muted/50 transition-colors"
                    >
                      <div className="flex h-3.5 w-3.5 shrink-0 items-center justify-center">
                        {step.status === "running" ? (
                          <motion.div
                            className="h-1.5 w-1.5 rounded-full"
                            style={{ backgroundColor: meta?.color ?? "#666" }}
                            animate={{ scale: [1, 1.5, 1] }}
                            transition={{ duration: 0.8, repeat: Infinity }}
                          />
                        ) : step.status === "completed" ? (
                          <span className="text-[10px] text-emerald-400">✓</span>
                        ) : step.status === "failed" ? (
                          <span className="text-[10px] text-red-400">✗</span>
                        ) : (
                          <span className="h-1.5 w-1.5 rounded-full bg-muted-foreground/30" />
                        )}
                      </div>

                      <span
                        className="text-[11px] font-semibold truncate"
                        style={{ color: meta?.color ?? "#aaa" }}
                      >
                        {meta?.icon} {step.agentName}
                      </span>

                       <span className="text-[10px] text-muted-foreground/60 truncate flex-1 min-w-0">
                        {step.label}
                      </span>

                      {elapsed && (
                         <span className="text-[10px] text-muted-foreground/40 tabular-nums shrink-0">
                          {elapsed}s
                        </span>
                      )}

                      <ChevronRight
                        className={cn(
                           "h-3 w-3 text-muted-foreground/40 shrink-0 transition-transform duration-200",
                          isExpanded && "rotate-90"
                        )}
                      />
                    </button>

                    <AnimatePresence>
                      {isExpanded && (
                        <motion.div
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: "auto", opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          transition={{ duration: 0.15 }}
                          className="overflow-hidden"
                        >
                          <div className="ml-5.5 mb-1.5 space-y-1.5 border-l border-border/50 pl-3">
                            {step.progressMessage && (
                              <div className="rounded bg-muted/50 px-2 py-1.5 font-mono text-[10px] leading-relaxed text-muted-foreground whitespace-pre-wrap">
                                {step.progressMessage}
                              </div>
                            )}

                            {(() => {
                              const tc = step.meta?.toolCalls;
                              if (!Array.isArray(tc) || tc.length === 0) return null;
                              return (
                                <div className="flex flex-wrap gap-1">
                                  {tc.map((tool: unknown, i: number) => (
                                    <span
                                      key={i}
                                      className="inline-flex items-center rounded-full bg-muted/60 px-1.5 py-0.5 text-[9px] font-mono text-muted-foreground"
                                    >
                                      {String(tool)}
                                    </span>
                                  ))}
                                </div>
                              );
                            })()}

                            {step.outputPreview && (
                              <p className="text-[10px] text-muted-foreground/70 leading-relaxed">
                                {step.outputPreview}
                              </p>
                            )}

                            {!step.progressMessage &&
                              !step.meta?.toolCalls &&
                              !step.outputPreview && (
                                <span className="text-[10px] text-muted-foreground/30 italic">
                                  No details available
                                </span>
                              )}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
