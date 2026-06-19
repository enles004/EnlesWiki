export type NodeType = "class" | "function" | "method" | "interface" | "module" | "variable" | "chunk";

export interface GraphNode {
  id: string;
  label: string;
  type: NodeType;
  file_path: string;
  start_line: number | null;
  end_line?: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: string;
}

export interface GraphStats {
  total_nodes: number;
  total_edges: number;
  by_type: Record<string, number>;
  by_file: Record<string, number>;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: GraphStats;
}

export interface PathData {
  path: GraphNode[];
  edges: GraphEdge[];
}

export interface ImpactNode extends GraphNode {
  distance: number;
}

export interface ImpactData {
  nodes: ImpactNode[];
  edges: GraphEdge[];
}

export interface CircularData {
  cycles: Array<{
    cycle: string[];
    files: string[];
  }>;
}

export type GraphViewMode = "force" | "tree" | "dependency" | "explorer";

export type DependencyGranularity = "file" | "package";

export const NODE_COLORS: Record<string, string> = {
  class:     "#f97316",    // orange      — structural container
  function:  "#22c55e",    // green       — active behavior
  method:    "#ef4444",    // red         — clearly distinct from function
  interface: "#c084fc",    // light purple — contract/shape
  module:    "#3b82f6",    // blue        — namespace container
  variable:  "#facc15",    // yellow      — data/value
  chunk:     "#94a3b8",    // slate gray  — passive/misc
};
export const NODE_COLOR_DEFAULT = "#6b7280";

export function getNodeColor(type: string): string {
  return NODE_COLORS[type] ?? NODE_COLOR_DEFAULT;
}

export const NODE_SIZES: Record<string, number> = {
  class: 8,
  function: 4,
  method: 3,
  interface: 7,
  module: 9,
  variable: 3,
  chunk: 4,
};

export const NODE_MASS: Record<string, number> = {
  class: 5,
  function: 2,
  method: 2,
  interface: 4,
  module: 6,
  variable: 1,
  chunk: 2,
};

export const EDGE_STYLES: Record<string, { color: string; sizeMultiplier: number }> = {
  CALLS: { color: "#7c3aed", sizeMultiplier: 0.8 },
  IMPORTS: { color: "#1d4ed8", sizeMultiplier: 0.6 },
  EXTENDS: { color: "#c2410c", sizeMultiplier: 1.0 },
  IMPLEMENTS: { color: "#be185d", sizeMultiplier: 0.9 },
  CONTAINS: { color: "#2d5a3d", sizeMultiplier: 0.4 },
  DEFINES: { color: "#0e7490", sizeMultiplier: 0.5 },
};

export const ALL_EDGE_TYPES = ["CALLS", "IMPORTS", "EXTENDS", "IMPLEMENTS", "CONTAINS", "DEFINES"];

export const BG = {
  void: "#06060a",
  deep: "#0a0a10",
  surface: "#101018",
  elevated: "#16161f",
  hover: "#1c1c28",
  darkMix: "#12121c",
} as const;

export const TEXT = {
  primary: "#e4e4ed",
  secondary: "#8888a0",
  muted: "#5a5a70",
} as const;

export const BORDER = {
  subtle: "#1e1e2a",
  default: "#2a2a3a",
} as const;

export const ACCENT = "#7c3aed";

export const COMMUNITY_PALETTE = [
  "#6366f1", "#8b5cf6", "#a855f7", "#d946ef",
  "#ec4899", "#f43f5e", "#ef4444", "#f97316",
  "#eab308", "#22c55e",
];
