"use client";

import { useState, useMemo, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { ALL_EDGE_TYPES, EDGE_STYLES, NODE_COLORS } from "@/types/graph.types";
import { cn } from "@/libs/utils";
import { Search, ChevronRight, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { EdgeStyleControls } from "./edge-style-controls";

interface GraphSidebarProps {
  isLoading: boolean;
}

function AccordionSection({
  label,
  open,
  onToggle,
  children,
}: {
  label: string;
  open: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col">
      <button
        onClick={onToggle}
        className="flex items-center justify-between w-full py-2 text-[12px] font-medium text-foreground/70 hover:text-foreground transition-colors cursor-pointer"
      >
        <span>{label}</span>
        <ChevronRight
          size={13}
          className={cn(
            "text-muted-foreground/50 transition-transform duration-200",
            open && "rotate-90"
          )}
        />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2, ease: "easeInOut" }}
            className="overflow-hidden"
          >
            <div className="pb-3">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
      <div className="h-px bg-border/40" />
    </div>
  );
}

export function GraphSidebar({ isLoading }: GraphSidebarProps) {
  const nodeTypeFilter = useGraphPageStore((s) => s.nodeTypeFilter);
  const toggleTypeFilter = useGraphPageStore((s) => s.toggleTypeFilter);
  const visibleEdgeTypes = useGraphPageStore((s) => s.visibleEdgeTypes);
  const setVisibleEdgeTypes = useGraphPageStore((s) => s.setVisibleEdgeTypes);
  const graphData = useGraphPageStore((s) => s.graphData);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const searchQuery = useGraphPageStore((s) => s.searchQuery);
  const setSearchQuery = useGraphPageStore((s) => s.setSearchQuery);
  const inputRef = useRef<HTMLInputElement>(null);

  const [open, setOpen] = useState({
    filters: true,
    styles: false,
    physics: false,
  });

  const toggle = (k: keyof typeof open) =>
    setOpen((prev) => ({ ...prev, [k]: !prev[k] }));

  const toggleEdgeType = (type: string) => {
    if (visibleEdgeTypes.includes(type)) {
      setVisibleEdgeTypes(visibleEdgeTypes.filter((t) => t !== type));
    } else {
      setVisibleEdgeTypes([...visibleEdgeTypes, type]);
    }
  };

  // Compute matching nodes — search across all text fields, no arbitrary limit
  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q || !graphData) return [];
    return graphData.nodes.filter((n) => {
      const filename = n.file_path?.split("/").pop()?.toLowerCase() ?? "";
      return (
        n.label.toLowerCase().includes(q) ||
        n.id.toLowerCase().includes(q) ||
        n.type.toLowerCase().includes(q) ||
        n.file_path?.toLowerCase().includes(q) ||
        filename.includes(q)
      );
    });
  }, [searchQuery, graphData]);

  const handleSelectResult = (nodeId: string) => {
    selectNode(nodeId);
    setSearchQuery("");
    // Fly camera to the node
    window.dispatchEvent(new CustomEvent("graph:focus-node", { detail: { id: nodeId, zoom: true } }));
  };

  return (
    <div className="flex h-full flex-col select-none">
      {/* Header */}
      <div className="px-4 pt-4 pb-3 border-b border-border/40">
        <div className="flex items-center justify-between mb-3">
          <p className="text-[10px] font-bold tracking-[0.18em] uppercase text-muted-foreground/40">
            Graph
          </p>
          {isLoading && (
            <span className="text-[10px] text-muted-foreground/50 font-mono animate-pulse">
              loading...
            </span>
          )}
        </div>
        {/* Search */}
        <div className="search-container relative">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 size-3.5 text-muted-foreground/50 z-10" />
          <Input
            ref={inputRef}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search nodes..."
            className="h-8 pl-8 pr-7 text-[12px] bg-muted/40 border-border/50 focus:border-primary/40 placeholder:text-muted-foreground/40 focus-visible:ring-0"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery("")}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground/50 hover:text-foreground transition-colors z-10"
            >
              <X size={12} />
            </button>
          )}
        </div>
      </div>

      {/* Search results — replaces sections when active */}
      <AnimatePresence mode="wait">
        {searchQuery.trim() ? (
          <motion.div
            key="results"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.12 }}
            className="flex flex-col flex-1 min-h-0"
          >
            {/* count */}
            <div className="px-4 py-2 border-b border-border/30">
              <span className="text-[10px] font-mono text-muted-foreground/40">
                {searchResults.length} result{searchResults.length !== 1 ? "s" : ""} for "{searchQuery}"
              </span>
            </div>
            {/* scrollable list */}
            <div className="flex-1 overflow-y-auto no-scrollbar">
              {searchResults.length === 0 ? (
                <div className="flex items-center justify-center h-24">
                  <p className="text-[11px] text-muted-foreground/40">No nodes found</p>
                </div>
              ) : (
                searchResults.map((node) => (
                  <button
                    key={node.id}
                    type="button"
                    onClick={() => handleSelectResult(node.id)}
                    className="w-full flex items-center gap-2.5 px-4 py-2.5 text-left hover:bg-muted/40 transition-colors cursor-pointer border-b border-border/20 last:border-0"
                  >
                    <span
                      className="size-2 rounded-full shrink-0 mt-0.5"
                      style={{ background: NODE_COLORS[node.type] ?? "#6b7280" }}
                    />
                    <div className="flex-1 min-w-0">
                      <p className="text-[12.5px] font-medium text-foreground/80 truncate leading-tight">
                        {node.label}
                      </p>
                      <p className="text-[10px] text-muted-foreground/45 truncate font-mono mt-0.5">
                        {node.type} · {node.file_path?.split("/").pop() ?? ""}
                      </p>
                    </div>
                  </button>
                ))
              )}
            </div>
          </motion.div>
        ) : (
          <motion.div
            key="sections"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.12 }}
            className="flex flex-col px-4 pt-1 gap-0 flex-1 overflow-y-auto no-scrollbar"
          >
        {/* ── Node Types ── */}
        <AccordionSection label="Node Types" open={open.filters} onToggle={() => toggle("filters")}>
          <div className="grid grid-cols-2 gap-1.5 pt-1">
            {Object.entries(NODE_COLORS).map(([type, color]) => {
              const isHidden = nodeTypeFilter.has(type);
              return (
                <button
                  key={type}
                  onClick={() => toggleTypeFilter(type)}
                  className={cn(
                    "flex items-center gap-2 h-7 rounded-lg px-2.5 text-[11.5px] font-medium transition-all cursor-pointer border",
                    isHidden
                      ? "opacity-35 border-border/30 text-muted-foreground/50 line-through"
                      : "border-border/50 bg-muted/30 hover:bg-muted/60 text-foreground/80 hover:text-foreground"
                  )}
                >
                  <span
                    className="size-2 rounded-full shrink-0"
                    style={{ background: color }}
                  />
                  <span className="capitalize truncate">{type}</span>
                </button>
              );
            })}
          </div>
        </AccordionSection>

        {/* ── Edge Types ── */}
        <AccordionSection label="Edge Types" open={open.styles} onToggle={() => toggle("styles")}>
          <div className="flex flex-col gap-0.5 pt-1">
            {ALL_EDGE_TYPES.map((type) => {
              const style = EDGE_STYLES[type];
              const isVisible = visibleEdgeTypes.includes(type);
              return (
                <button
                  key={type}
                  onClick={() => toggleEdgeType(type)}
                  className={cn(
                    "flex items-center gap-2 w-full rounded-md px-2 py-1.5 text-[11.5px] transition-all cursor-pointer",
                    isVisible
                      ? "text-foreground/80 hover:bg-muted/40 hover:text-foreground"
                      : "opacity-30 text-muted-foreground/50 line-through"
                  )}
                >
                  <span
                    className="size-2 rounded-sm shrink-0"
                    style={{ background: style.color }}
                  />
                  <span className="font-mono text-[11px]">{type}</span>
                </button>
              );
            })}
          </div>
        </AccordionSection>

        {/* ── Visual ── */}
        <AccordionSection label="Visual" open={open.physics} onToggle={() => toggle("physics")}>
          <div className="pt-2 space-y-4">
            <EdgeStyleControls />
          </div>
        </AccordionSection>


          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Stats — fixed bottom ── */}
      {graphData && (
        <div className="px-4 py-3 border-t border-border/40 shrink-0">
          <div className="flex items-center justify-between text-[11px] font-mono text-muted-foreground/50">
            <span>{graphData.nodes.length} nodes</span>
            <span className="w-px h-3 bg-border/50" />
            <span>{graphData.edges.length} edges</span>
            <span className="w-px h-3 bg-border/50" />
            <span>
              {graphData.nodes.length > 0
                ? (graphData.edges.length / (graphData.nodes.length * (graphData.nodes.length - 1))).toFixed(3)
                : "0.000"}{" "}
              density
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
