"use client";

import { useMemo } from "react";
import { NODE_COLORS } from "@/types/graph.types";
import type { GraphNode, GraphEdge } from "@/types/graph.types";

interface CitationGraphMiniProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  width?: number;
  height?: number;
  onNodeClick?: (nodeId: string) => void;
}

const MAX_NODES = 10;

export function CitationGraphMini({ nodes, edges, width = 320, height = 200, onNodeClick }: CitationGraphMiniProps) {
  const visibleNodes = nodes.slice(0, MAX_NODES);
  const visibleIds = new Set(visibleNodes.map((n) => n.id));
  const visibleEdges = edges.filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target));

  // Simple circular layout — deterministic.
  const positions = useMemo(() => {
    const cx = width / 2;
    const cy = height / 2;
    const radius = Math.min(width, height) * 0.35;
    return new Map(
      visibleNodes.map((n, i) => {
        const angle = (i / visibleNodes.length) * Math.PI * 2 - Math.PI / 2;
        return [n.id, { x: cx + Math.cos(angle) * radius, y: cy + Math.sin(angle) * radius }];
      }),
    );
  }, [visibleNodes, width, height]);

  return (
    <svg width={width} height={height} className="rounded-md border border-[#2a2a3a] bg-[#0f0f17]">
      {visibleEdges.map((edge, i) => {
        const a = positions.get(edge.source);
        const b = positions.get(edge.target);
        if (!a || !b) return null;
        return (
          <line
            key={i}
            x1={a.x}
            y1={a.y}
            x2={b.x}
            y2={b.y}
            stroke="rgba(139, 92, 246, 0.5)"
            strokeWidth={1}
          />
        );
      })}
      {visibleNodes.map((node) => {
        const pos = positions.get(node.id);
        if (!pos) return null;
        const color = NODE_COLORS[node.type] ?? "#888";
        return (
          <g key={node.id} style={{ cursor: onNodeClick ? "pointer" : "default" }} onClick={() => onNodeClick?.(node.id)}>
            <circle cx={pos.x} cy={pos.y} r={8} fill={color} stroke="rgba(255,255,255,0.15)" strokeWidth={1.5} />
            <text x={pos.x} y={pos.y + 22} textAnchor="middle" fill="#a4a4b8" fontSize={9} fontFamily="Inter, sans-serif">
              {node.label.length > 14 ? node.label.slice(0, 13) + "…" : node.label}
            </text>
          </g>
        );
      })}
      {nodes.length > MAX_NODES && (
        <text x={width - 8} y={height - 8} textAnchor="end" fill="#6e6e80" fontSize={10}>
          +{nodes.length - MAX_NODES} more
        </text>
      )}
    </svg>
  );
}
