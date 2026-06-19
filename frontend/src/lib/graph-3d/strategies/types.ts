// d3-force-3d ships no .d.ts; use a structural fallback type.
export type Force<N, L> = ((alpha: number) => void) & {
  initialize?: (nodes: N[], random?: () => number) => void;
  links?: (links: L[]) => Force<N, L>;
};

import type { GraphData, GraphViewMode } from "@/types/graph.types";
import type { Link3D, Node3D, Tier } from "../types";

export interface StrategyContext {
  tierMap: Map<string, Tier>;
  importanceMap: Map<string, number>;
  communityMap: Map<string, number>;
  explorerRoot: string | null;
  explorerDepth: number;
  circularNodeIds: Set<string>;
  gravity: number;
  orbitalSpeed: number;
  linkDistance: number;
  hierarchyCollapsed: Set<string>;
}

export interface ForceAPI {
  /** Set or remove a d3-force on the simulation. Pass null to remove. */
  setForce: (name: string, force: Force<Node3D, Link3D> | null) => void;
  /** Set the alpha target the simulation drifts toward. */
  setAlphaTarget: (target: number) => void;
  /** Bump alpha up and let the simulation reheat. */
  reheat: (alpha?: number) => void;
}

export interface CameraAPI {
  /** Set camera position with optional animated transition. */
  setPosition: (
    pos: { x: number; y: number; z: number },
    lookAt?: { x: number; y: number; z: number },
    durationMs?: number,
  ) => void;
  /** Fit the whole graph into view. */
  fitAll: (durationMs?: number) => void;
}

export interface Graph3DStrategy {
  readonly viewMode: GraphViewMode;
  prepareData(
    data: GraphData,
    ctx: StrategyContext,
  ): { nodes: Node3D[]; links: Link3D[] };
  configureForces(api: ForceAPI, ctx: StrategyContext): void;
  configureCamera(api: CameraAPI, ctx: StrategyContext): void;
  /** Optional view-specific click override; return false to skip default handling. */
  onNodeClick?(node: Node3D, ctx: StrategyContext): boolean | void;
  /** Optional view-specific double-click handler. */
  onNodeDoubleClick?(node: Node3D, ctx: StrategyContext): boolean | void;
}
