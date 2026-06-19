"use client";

import { useMemo } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { NODE_COLORS, NODE_COLOR_DEFAULT } from "@/types/graph.types";
import { RightPanelTab } from "@/types/graph-layout.types";
import { X } from "lucide-react";
import { DetailTab } from "./panel-tabs/detail-tab";
import { PathsTab } from "./panel-tabs/paths-tab";
import { cn } from "@/libs/utils";

interface GraphRightPanelProps {
  repoName: string;
}

const TABS: { value: RightPanelTab; label: string }[] = [
  { value: "detail", label: "Detail" },
  { value: "paths", label: "Paths" },
];

export function GraphRightPanel({ repoName }: GraphRightPanelProps) {
  const selectedNodeId = useGraphPageStore((s) => s.selectedNodeId);
  const graphData = useGraphPageStore((s) => s.graphData);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const rightPanelOpen = useGraphUIStore((s) => s.rightPanelOpen);
  const rightPanelTab = useGraphUIStore((s) => s.rightPanelTab);
  const closeRightPanel = useGraphUIStore((s) => s.closeRightPanel);
  const openRightPanel = useGraphUIStore((s) => s.openRightPanel);

  const selectedNode = useMemo(() => {
    if (!selectedNodeId || !graphData) return null;
    return graphData.nodes.find((n) => n.id === selectedNodeId) ?? null;
  }, [selectedNodeId, graphData]);

  const connections = useMemo(() => {
    if (!selectedNodeId || !graphData) return { inbound: 0, outbound: 0 };
    return {
      inbound: graphData.edges.filter((e) => e.target === selectedNodeId).length,
      outbound: graphData.edges.filter((e) => e.source === selectedNodeId).length,
    };
  }, [selectedNodeId, graphData]);

  const handleClose = () => {
    selectNode(null);
    closeRightPanel();
  };

  const nodeColor = selectedNode
    ? (NODE_COLORS[selectedNode.type] ?? NODE_COLOR_DEFAULT)
    : NODE_COLOR_DEFAULT;

  return (
    <AnimatePresence>
      {rightPanelOpen && selectedNode && (
        <motion.div
          initial={{ x: 320, opacity: 0, scale: 0.97 }}
          animate={{ x: 0, opacity: 1, scale: 1 }}
          exit={{ x: 320, opacity: 0, scale: 0.97 }}
          transition={{ type: "spring", damping: 28, stiffness: 240 }}
          className="w-[288px] h-full flex flex-col overflow-hidden select-none rounded-2xl"
          style={{
            background: "var(--card)",
            border: "1px solid var(--border)",
            boxShadow: "0 8px 32px -8px oklch(from var(--foreground) l c h / 0.12)",
          }}
        >
          {/* ── Header ── */}
          <div className="px-5 pt-5 pb-4 shrink-0">
            {/* Close + type row */}
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <span className="size-2 rounded-full shrink-0" style={{ background: nodeColor }} />
                <span
                  className="text-[10px] font-bold tracking-[0.1em] uppercase font-mono"
                  style={{ color: nodeColor }}
                >
                  {selectedNode.type}
                </span>
              </div>
              <button
                type="button"
                onClick={handleClose}
                className="size-6 rounded-lg flex items-center justify-center text-muted-foreground/50 hover:text-foreground hover:bg-muted/60 transition-colors cursor-pointer"
              >
                <X size={12} />
              </button>
            </div>

            {/* Node name */}
            <h3 className="text-[16px] font-semibold text-foreground leading-tight truncate mb-1.5">
              {selectedNode.label}
            </h3>

            {/* File + connections row */}
            <div className="flex items-center gap-2">
              <p className="text-[10.5px] font-mono text-muted-foreground/45 truncate flex-1">
                {selectedNode.file_path?.split("/").pop()}
                {selectedNode.start_line ? `:${selectedNode.start_line}` : ""}
              </p>
              <div className="flex items-center gap-1 shrink-0">
                <span className="text-[10px] font-mono text-muted-foreground/40 bg-muted/40 px-1.5 py-0.5 rounded-md">
                  {connections.inbound}↓
                </span>
                <span className="text-[10px] font-mono text-muted-foreground/40 bg-muted/40 px-1.5 py-0.5 rounded-md">
                  {connections.outbound}↑
                </span>
              </div>
            </div>
          </div>

          {/* ── Tabs ── */}
          <div className="flex mx-5 mb-1 bg-muted/40 rounded-xl p-0.5 shrink-0">
            {TABS.map((tab) => {
              const isActive = rightPanelTab === tab.value;
              return (
                <button
                  key={tab.value}
                  type="button"
                  onClick={() => openRightPanel(tab.value)}
                  className={cn(
                    "flex-1 py-1.5 text-[12px] font-medium rounded-[10px] transition-all cursor-pointer",
                    isActive
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  )}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          {/* ── Divider ── */}
          <div className="mx-5 h-px bg-border/40 mb-0 shrink-0" />

          {/* ── Content ── */}
          <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
            <AnimatePresence mode="wait">
              {rightPanelTab === "detail" && (
                <motion.div key="detail" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }} className="flex-1 min-h-0 flex flex-col overflow-hidden">
                  <DetailTab repoName={repoName} onExpand={() => { if (selectedNodeId) useGraphPageStore.getState().expandNode(selectedNodeId); }} />
                </motion.div>
              )}
              {rightPanelTab === "paths" && (
                <motion.div key="paths" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.12 }} className="flex-1 min-h-0 flex flex-col overflow-hidden">
                  <PathsTab />
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
