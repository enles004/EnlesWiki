import type { GraphNode, GraphEdge, NodeType } from "@/types/graph.types";

export type Tier = "hub" | "mid" | "leaf";

export interface Node3D extends GraphNode {
  // Identity + label inherited from GraphNode
  type: NodeType;
  // Optional position state (managed by d3-force-3d)
  x?: number;
  y?: number;
  z?: number;
  vx?: number;
  vy?: number;
  vz?: number;
  // Pin state — when set, simulation fixes the node at this position
  fx?: number;
  fy?: number;
  fz?: number;
  // Derived (set by importance calculator)
  tier?: Tier;
  importance?: number;
  inDegree?: number;
  outDegree?: number;
  // Derived (set by community detector — Phase 2)
  communityId?: number;
  // Derived per view (set by strategy.prepareData)
  depth?: number;        // Hierarchy view: distance from root module
  depDepth?: number;     // Flow view: topological order
  bfsLayer?: number;     // Local view: BFS distance from explorer root
  inCircular?: boolean;  // Flow view: part of a circular dep
}

export interface Link3D {
  source: string | Node3D;
  target: string | Node3D;
  type: string;
  // Derived (set by edge weight calculator — Phase 3)
  weight?: number;
  parallelIndex?: number;
}

export interface ImportanceResult {
  tierMap: Map<string, Tier>;
  importanceMap: Map<string, number>;
  hubThreshold: number;
  midThreshold: number;
}

export interface ScreenPoint {
  x: number;
  y: number;
  visible: boolean; // false if behind camera
}
