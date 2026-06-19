"use client";

import { useState, useMemo, useRef, useEffect } from "react";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphPaths, useGraphImpact, useGraphCircular } from "@/hooks/use-graph-page";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { NODE_COLORS, NODE_COLOR_DEFAULT } from "@/types/graph.types";
import { Separator } from "@/components/ui/separator";
import { Route, AlertTriangle, RefreshCw, Compass, Search, ArrowRight, Info } from "lucide-react";
import { cn } from "@/libs/utils";

export function PathsTab() {
  const repo = useActiveRepo();
  const selectedNodeId = useGraphPageStore((s) => s.selectedNodeId);
  const graphData = useGraphPageStore((s) => s.graphData);
  const highlightPath = useGraphPageStore((s) => s.highlightPath);
  const clearHighlights = useGraphPageStore((s) => s.clearHighlights);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const [targetInput, setTargetInput] = useState("");
  const [showDropdown, setShowDropdown] = useState(false);
  const [selectedTargetId, setSelectedTargetId] = useState<string | null>(null);
  const [impactDepth, setImpactDepth] = useState(2);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const selectedNode = useMemo(() => {
    if (!selectedNodeId || !graphData) return null;
    return graphData.nodes.find((n) => n.id === selectedNodeId) ?? null;
  }, [selectedNodeId, graphData]);

  const suggestions = useMemo(() => {
    if (!targetInput || !graphData || !selectedNodeId) return [];
    const q = targetInput.toLowerCase();
    return graphData.nodes
      .filter((n) => n.id !== selectedNodeId && n.label.toLowerCase().includes(q))
      .slice(0, 20);
  }, [targetInput, graphData, selectedNodeId]);

  const { data: pathData } = useGraphPaths(repo?.id ?? null, selectedNodeId, selectedTargetId);
  const { data: impactData } = useGraphImpact(repo?.id ?? null, selectedNodeId, impactDepth);
  const { data: circularData } = useGraphCircular(repo?.id ?? null);

  const selectedTargetLabel = useMemo(() => {
    if (!selectedTargetId || !graphData) return "";
    return graphData.nodes.find((n) => n.id === selectedTargetId)?.label ?? "";
  }, [selectedTargetId, graphData]);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node) &&
          inputRef.current && !inputRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelectSuggestion = (nodeId: string) => {
    setSelectedTargetId(nodeId);
    const node = graphData?.nodes.find((n) => n.id === nodeId);
    setTargetInput(node?.label ?? "");
    setShowDropdown(false);
  };

  const handleShowPath = () => {
    if (pathData?.path) {
      highlightPath(pathData.path.map((n) => n.id));
    }
  };

  const handleShowImpact = () => {
    if (impactData?.nodes) {
      highlightPath(impactData.nodes.map((n) => n.id));
    }
  };

  const handleNodeClick = (nodeId: string) => {
    selectNode(nodeId);
  };

  if (!selectedNodeId) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground/85 text-xs p-6 text-center font-medium gap-2">
        <Compass size={24} className="stroke-[1.5] animate-pulse text-[var(--primary)]" />
        Select a node on the map to analyze connection paths
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-5 text-foreground custom-scrollbar select-none">

      {/* ── 1. SHORTEST PATH ── */}
      <div className="space-y-3">
        <div className="flex items-center gap-1.5">
          <Route size={11} className="text-primary" />
          <span className="text-muted-foreground/70 text-[9px] font-bold uppercase tracking-widest">Find Shortest Path</span>
        </div>
        <p className="text-[10.5px] text-muted-foreground/50 leading-relaxed">
          Traces the shortest call chain from <span className="text-foreground/70 font-medium">{selectedNode?.label ?? "current node"}</span> to a target node.
        </p>

        <div className="relative">
          <input
            ref={inputRef}
            value={targetInput}
            onChange={(e) => {
              setTargetInput(e.target.value);
              setShowDropdown(true);
              if (!e.target.value) setSelectedTargetId(null);
            }}
            onFocus={() => targetInput && setShowDropdown(true)}
            placeholder="Search target node..."
            className="h-8.5 w-full text-xs rounded-[var(--radius)] border border-border/60 hover:border-border focus:border-primary/50 bg-card pl-8 pr-3 text-foreground placeholder:text-muted-foreground/50 transition-all focus:ring-0 focus:shadow-[0_0_15px_rgba(139,92,246,0.15)]"
          />
          <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground/40 pointer-events-none" />

          {showDropdown && suggestions.length > 0 && (
            <div
              ref={dropdownRef}
              className="absolute left-0 right-0 top-full mt-1 z-50 rounded-[var(--radius)] border border-border/60 bg-card shadow-lg max-h-[200px] overflow-y-auto custom-scrollbar"
            >
              {suggestions.map((n) => (
                <button
                  key={n.id}
                  onClick={() => handleSelectSuggestion(n.id)}
                  className="w-full flex items-center gap-2 px-3 py-2 text-left text-[11px] hover:bg-muted/50 transition-colors cursor-pointer"
                >
                  <span className="size-1.5 rounded-full shrink-0" style={{ backgroundColor: NODE_COLORS[n.type] ?? NODE_COLOR_DEFAULT }} />
                  <span className="truncate flex-1 text-foreground/80">{n.label}</span>
                  <span className="text-[9px] text-muted-foreground/40 uppercase font-mono">{n.type}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {selectedTargetId && (
          <div className="flex items-center gap-2 px-3 py-2 rounded-[var(--radius)] bg-primary/5 border border-primary/15">
            <span className="text-[11px] text-muted-foreground/60">Target:</span>
            <span className="text-[11.5px] font-medium text-foreground/80">{selectedTargetLabel}</span>
          </div>
        )}

        <button
          type="button"
          disabled={!pathData?.path?.length}
          onClick={handleShowPath}
          className={cn(
            "w-full h-8.5 rounded-[var(--radius)] text-xs font-semibold flex items-center justify-center gap-1.5 transition-all select-none border cursor-pointer",
            pathData?.path?.length
              ? "bg-primary/10 border-primary/30 text-primary hover:bg-primary/20 hover:scale-103 active:scale-97 "
              : "bg-white/[0.01] border-border/60 text-foreground/20 cursor-not-allowed"
          )}
        >
          <Route className="size-3.5" />
          Show Path Flow ({pathData?.path?.length ?? 0} nodes)
        </button>

        {pathData?.path && pathData.path.length > 0 && (
          <div className="relative pl-4.5 pt-2 pb-2 space-y-4 font-sans text-xs">
            <div className="absolute left-1.5 top-3 bottom-3 w-0.5 bg-gradient-to-b from-purple-500 via-cyan-500 to-emerald-500 shadow-[0_0_8px_rgba(139,92,246,0.5)] opacity-60" />
            {pathData.path.map((step, idx) => {
              const color = NODE_COLORS[step.type] ?? NODE_COLOR_DEFAULT;
              return (
                <div key={step.id} className="relative group flex items-start gap-3 cursor-pointer" onClick={() => handleNodeClick(step.id)}>
                  <div
                    className="absolute -left-4.5 top-1 w-3 h-3 rounded-full border-2 border-slate-950 transition-transform group-hover:scale-125 z-10"
                    style={{
                      backgroundColor: color,
                      boxShadow: `0 0 8px ${color}`,
                    }}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="font-semibold text-foreground/85 truncate group-hover:text-primary transition-colors">
                      {step.label}
                    </div>
                    <div className="text-[9.5px] text-muted-foreground/65 font-mono mt-0.5 uppercase tracking-wider flex items-center gap-1.5">
                      <span>Step {idx + 1}</span>
                      <span className="w-1 h-1 rounded-full bg-white/20" />
                      <span>{step.type}</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>



      {/* ── 3. CIRCULAR DEPENDENCIES ── */}
      <div className="space-y-3">
        <div className="flex items-center gap-1.5">
          <RefreshCw size={11} className="text-[var(--chart-4)]" />
          <span className="text-muted-foreground/70 text-[9px] font-bold uppercase tracking-widest">Circular Dependencies</span>
        </div>
        <p className="text-[10.5px] text-muted-foreground/50 leading-relaxed">
          Detected cycles in the call graph &mdash; nodes that indirectly call themselves.
        </p>

        {circularData?.cycles && circularData.cycles.length > 0 ? (
          <div className="space-y-2 max-h-[180px] overflow-y-auto custom-scrollbar">
            {circularData.cycles.map((cycle, i) => (
              <div
                key={i}
                className="rounded-[var(--radius)] border border-amber-500/20 bg-amber-500/5 p-3 text-[11px] shadow-[inset_0_1px_10px_rgba(245,158,11,0.02)]"
              >
                <div className="flex items-center gap-1.5 text-[var(--chart-4)] font-semibold uppercase tracking-wider text-[9.5px]">
                  <AlertTriangle size={11} className="animate-pulse" />
                  Cycle {i + 1}
                </div>
                <div className="mt-2 text-foreground/75 font-mono text-[10px] bg-card p-2 rounded-lg border border-border/60 leading-relaxed overflow-x-auto whitespace-nowrap scrollbar-thin">
                  {cycle.cycle.map((nodeLabel, idx) => (
                    <span key={idx} className="flex items-center inline-block">
                      {idx > 0 && <ArrowRight size={10} className="mx-1 text-foreground/25 inline" />}
                      <span className={cn("font-semibold", idx === 0 ? "text-[var(--chart-4)]" : "text-foreground/75")}>
                        {nodeLabel}
                      </span>
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="bg-card border border-border/60 rounded-[var(--radius)] p-3 text-[11.5px] text-muted-foreground/85 text-center font-medium italic">
            No circular dependencies detected
          </div>
        )}
      </div>

      <Separator className="border-border/60 opacity-40" />

      {/* ── 4. RESET ── */}
      <button
        onClick={clearHighlights}
        className="flex items-center justify-center gap-1.5 w-full h-8.5 rounded-[var(--radius)] border border-border/60 bg-foreground/4 hover:bg-foreground/8 text-muted-foreground hover:text-foreground text-xs font-semibold tracking-wide transition-all hover:scale-103 active:scale-97 cursor-pointer"
      >
        <RefreshCw className="size-3" />
        Clear Active Highlights
      </button>
    </div>
  );
}
