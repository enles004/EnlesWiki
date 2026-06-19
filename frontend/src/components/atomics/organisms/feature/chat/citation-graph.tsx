"use client";

import { motion, AnimatePresence } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { Filter, Maximize2, Minimize2, Network } from "lucide-react";
import { CitationGraphMini } from "./citation-graph-mini";
import { cn } from "@/libs/utils";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  EDGE_STYLES,
  NODE_COLORS,
  NODE_COLOR_DEFAULT,
} from "@/types/graph.types";
import type { GraphData } from "@/types/graph.types";

interface CitationGraphProps {
  data: GraphData | null;
  onToggleExpand: () => void;
  sessionId: string;
  isExpanded?: boolean;
}

export function CitationGraph({
  data,
  onToggleExpand,
  sessionId,
  isExpanded = false,
}: CitationGraphProps) {
  const [visibleEdgeTypes, setVisibleEdgeTypes] = useState<string[]>([]);

  const availableEdgeTypes = useMemo(() => {
    if (!data) return [];
    const types = new Set<string>();
    data.edges.forEach((e) => types.add(e.type.toUpperCase()));
    return Array.from(types).sort();
  }, [data]);

  useEffect(() => {
    if (availableEdgeTypes.length > 0) {
      setVisibleEdgeTypes(availableEdgeTypes);
    } else {
      setVisibleEdgeTypes([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data]);

  const [isMobile, setIsMobile] = useState(false);
  useEffect(() => {
    if (typeof window === "undefined") return;
    const mq = window.matchMedia("(max-width: 640px)");
    const update = () => setIsMobile(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, []);

  if (!data || data.nodes.length === 0) return null;

  if (data.nodes.length < 3) {
    return (
      <div className="mt-3 flex flex-wrap gap-1.5">
        {data.nodes.map((n) => (
          <div
            key={n.id}
            className="rounded-md border border-white/10 bg-white/[0.03] px-2 py-1"
          >
            <span className="text-[10px] font-mono text-violet-300">
              {n.type}
            </span>
            <span className="ml-1.5 text-[11px] text-white/70">{n.label}</span>
            {n.file_path && (
              <span className="ml-1.5 text-[10px] text-white/40">
                {n.file_path}
              </span>
            )}
          </div>
        ))}
      </div>
    );
  }

  const collapsedHeight = isMobile ? 180 : 240;
  const expandedHeight = isMobile ? 360 : 480;
  const canvasHeight = isExpanded ? expandedHeight - 48 : collapsedHeight - 48;

  const filteredEdges = data.edges.filter((e) =>
    visibleEdgeTypes.includes(e.type.toUpperCase()),
  );

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, height: 0 }}
        animate={{
          opacity: 1,
          height: isExpanded ? expandedHeight : collapsedHeight,
        }}
        exit={{ opacity: 0, height: 0 }}
        transition={{ duration: 0.3, ease: "easeOut" }}
        className={cn(
          "mt-3 rounded-xl border border-white/10 bg-[#0d0d14] overflow-hidden",
        )}
        data-session-id={sessionId}
        role="img"
        aria-label={`Citation graph: ${data.nodes.length} nodes, ${data.edges.length} edges`}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-3 py-2 border-b border-white/[0.06]">
          <div className="flex items-center gap-2">
            <Network className="h-3.5 w-3.5 text-violet-400" />
            <span className="text-[11px] text-white/50 font-mono">
              {data.nodes.length} nodes · {data.edges.length} edges
            </span>
            {(() => {
              const nodeTypeSet = new Set(data.nodes.map((n) => n.type));
              const types = Array.from(nodeTypeSet);
              if (types.length <= 1) return null;
              return (
                <div className="hidden sm:flex items-center gap-1.5 ml-3">
                  {types.map((t) => {
                    const color = NODE_COLORS[t] ?? NODE_COLOR_DEFAULT;
                    return (
                      <div key={t} className="flex items-center gap-1">
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{ backgroundColor: color }}
                        />
                        <span className="text-[10px] text-white/40 font-mono">
                          {t}
                        </span>
                      </div>
                    );
                  })}
                </div>
              );
            })()}
          </div>
          <div className="flex items-center gap-1">
            {availableEdgeTypes.length > 1 && (
              <Popover>
                <PopoverTrigger asChild>
                  <button
                    className="relative p-1 hover:bg-white/10 rounded text-white/40 hover:text-white/70"
                    aria-label="Filter edge types"
                  >
                    <Filter className="h-3 w-3" />
                    {visibleEdgeTypes.length < availableEdgeTypes.length && (
                      <span className="absolute -top-0.5 -right-0.5 h-1.5 w-1.5 rounded-full bg-violet-500" />
                    )}
                  </button>
                </PopoverTrigger>
                <PopoverContent
                  side="bottom"
                  align="end"
                  className="w-52 p-2 bg-[#0d0d14] border-white/10"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center justify-between px-2 py-1">
                      <span className="text-[10px] uppercase tracking-wide text-white/40 font-mono">
                        Edge types
                      </span>
                      <button
                        onClick={() => {
                          if (
                            visibleEdgeTypes.length ===
                            availableEdgeTypes.length
                          ) {
                            setVisibleEdgeTypes([]);
                          } else {
                            setVisibleEdgeTypes(availableEdgeTypes);
                          }
                        }}
                        className="text-[10px] text-violet-400 hover:text-violet-300"
                      >
                        {visibleEdgeTypes.length === availableEdgeTypes.length
                          ? "Hide all"
                          : "Show all"}
                      </button>
                    </div>
                    {availableEdgeTypes.map((t) => {
                      const style =
                        EDGE_STYLES[t] || {
                          color: "#4a4a5a",
                          sizeMultiplier: 0.5,
                        };
                      const checked = visibleEdgeTypes.includes(t);
                      return (
                        <label
                          key={t}
                          className="flex items-center gap-2 px-2 py-1.5 rounded hover:bg-white/5 cursor-pointer"
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={(e) => {
                              if (e.target.checked) {
                                setVisibleEdgeTypes((prev) => [...prev, t]);
                              } else {
                                setVisibleEdgeTypes((prev) =>
                                  prev.filter((x) => x !== t),
                                );
                              }
                            }}
                            className="h-3 w-3 accent-violet-500"
                          />
                          <span
                            className="h-2 w-3 rounded-sm"
                            style={{ backgroundColor: style.color }}
                          />
                          <span className="text-[11px] text-white/70 font-mono">
                            {t}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </PopoverContent>
              </Popover>
            )}
            <button
              onClick={onToggleExpand}
              className="p-1 hover:bg-white/10 rounded text-white/40 hover:text-white/70"
            >
              {isExpanded ? (
                <Minimize2 className="h-3 w-3" />
              ) : (
                <Maximize2 className="h-3 w-3" />
              )}
            </button>
          </div>
        </div>

        {/* Graph canvas */}
        <div
          className="w-full flex items-center justify-center"
          style={{
            height: canvasHeight,
            background:
              "radial-gradient(ellipse at center, rgba(124, 58, 237, 0.06) 0%, rgba(13, 13, 20, 0) 70%)",
          }}
        >
          <CitationGraphMini
            nodes={data.nodes}
            edges={filteredEdges}
            width={Math.min(canvasHeight * 1.6, 600)}
            height={canvasHeight}
          />
        </div>
      </motion.div>
    </AnimatePresence>
  );
}
