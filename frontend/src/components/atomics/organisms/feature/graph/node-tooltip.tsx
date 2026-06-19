"use client";

import { useMemo } from "react";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { NODE_COLORS, NODE_COLOR_DEFAULT } from "@/types/graph.types";

export function NodeTooltip() {
  const tooltipState = useGraphUIStore((s) => s.tooltipState);
  const graphData = useGraphPageStore((s) => s.graphData);

  const node = useMemo(() => {
    if (!tooltipState.nodeId || !graphData) return null;
    return graphData.nodes.find((n) => n.id === tooltipState.nodeId) ?? null;
  }, [tooltipState.nodeId, graphData]);

  if (!node) return null;

  const connections = graphData
    ? {
        inbound: graphData.edges.filter((e) => e.target === node.id).length,
        outbound: graphData.edges.filter((e) => e.source === node.id).length,
      }
    : { inbound: 0, outbound: 0 };

  const nodeColor = NODE_COLORS[node.type] ?? NODE_COLOR_DEFAULT;

  return (
    <div
      className="pointer-events-none fixed z-50 rounded-[var(--radius)] border px-4 py-3 select-none min-w-[240px]"
      style={{
        left: tooltipState.x,
        top: tooltipState.y,
        background: "color-mix(in oklab, var(--background) 92%, transparent)",
        borderColor: "var(--border)",
        backdropFilter: "blur(8px)",
        WebkitBackdropFilter: "blur(8px)",
        boxShadow: "0 12px 32px -16px color-mix(in oklab, var(--foreground) 35%, transparent)",
        borderLeft: `3px solid ${nodeColor}`,
        fontFamily: '"Recursive", system-ui, sans-serif',
      }}
    >
      <div className="flex items-center gap-2 mb-2">
        <span
          className="w-2 h-2 rounded-full shrink-0 animate-heartbeat"
          style={{ backgroundColor: nodeColor }}
        />
        <span
          className="text-[13px] font-semibold truncate max-w-[200px]"
          style={{ color: "var(--foreground)" }}
        >
          {node.label}
        </span>
      </div>

      <div
        className="space-y-1.5"
        style={{
          fontFamily: '"Recursive", ui-monospace, monospace',
          fontVariationSettings: '"MONO" 1, "CASL" 0, "wght" 500',
        }}
      >
        <div
          className="uppercase tracking-[0.22em] text-[9px]"
          style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)" }}
        >
          ─── {node.type}
        </div>
        <div
          className="text-[10px] truncate max-w-[220px] px-2 py-1 rounded-sm border"
          style={{
            color: "var(--muted-foreground)",
            background: "color-mix(in oklab, var(--foreground) 5%, transparent)",
            borderColor: "var(--border)",
          }}
        >
          {node.file_path}
        </div>
        <div
          className="flex items-center gap-3 pt-1 text-[10px] tabular-nums"
          style={{ color: "var(--muted-foreground)" }}
        >
          <span className="inline-flex items-center gap-1">
            <span style={{ color: "var(--primary)" }}>↓</span>
            <span style={{ color: "var(--foreground)" }}>{connections.inbound}</span>
            <span>in</span>
          </span>
          <span style={{ color: "color-mix(in oklab, var(--foreground) 24%, transparent)" }}>·</span>
          <span className="inline-flex items-center gap-1">
            <span style={{ color: "var(--chart-2)" }}>↑</span>
            <span style={{ color: "var(--foreground)" }}>{connections.outbound}</span>
            <span>out</span>
          </span>
        </div>
      </div>
    </div>
  );
}
