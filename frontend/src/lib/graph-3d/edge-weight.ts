import type { GraphData } from "@/types/graph.types";
import type { Link3D } from "./types";

export interface EdgeWeightResult {
  /** Per-link weight in range roughly [0.5, 5]. */
  weights: Map<Link3D, number>;
  /** Parallel-index assignment per link (for fan-out curves). 0, 1, -1, 2, -2, ... */
  parallelIndices: Map<Link3D, number>;
}

/**
 * Derive per-edge weight + parallel-index from graph topology.
 * Weight = log(parallelCount + 1) + (sourceImportance * targetImportance) ^ 0.3.
 */
export function computeEdgeWeights(
  data: GraphData,
  importanceMap: Map<string, number>,
  links: Link3D[],
): EdgeWeightResult {
  // 1. Count parallel edges per (source, target) unordered pair.
  const parallelCount = new Map<string, number>();
  const pairKey = (a: string, b: string) => (a < b ? `${a}|${b}` : `${b}|${a}`);

  for (const edge of data.edges) {
    const key = pairKey(edge.source, edge.target);
    parallelCount.set(key, (parallelCount.get(key) ?? 0) + 1);
  }

  // 2. Assign per-link weight.
  const weights = new Map<Link3D, number>();
  for (const link of links) {
    const src = typeof link.source === "string" ? link.source : link.source.id;
    const tgt = typeof link.target === "string" ? link.target : link.target.id;
    const key = pairKey(src, tgt);
    const parallel = parallelCount.get(key) ?? 1;
    const impA = importanceMap.get(src) ?? 0;
    const impB = importanceMap.get(tgt) ?? 0;
    const w = Math.log(parallel + 1) + Math.pow(impA * impB + 1, 0.3);
    weights.set(link, w);
  }

  // 3. Assign parallelIndex: 0, 1, -1, 2, -2 for fan-out.
  const indexCounter = new Map<string, number>();
  const parallelIndices = new Map<Link3D, number>();
  for (const link of links) {
    const src = typeof link.source === "string" ? link.source : link.source.id;
    const tgt = typeof link.target === "string" ? link.target : link.target.id;
    const key = pairKey(src, tgt);
    const idx = indexCounter.get(key) ?? 0;
    indexCounter.set(key, idx + 1);
    parallelIndices.set(link, fanIndex(idx, parallelCount.get(key) ?? 1));
  }

  return { weights, parallelIndices };
}

/** 0,1,-1,2,-2,... pattern for symmetric fan-out around the midline. */
function fanIndex(seq: number, total: number): number {
  if (total === 1) return 0;
  if (seq === 0) return 0;
  const half = Math.ceil(seq / 2);
  return seq % 2 === 1 ? half : -half;
}

/** Map weight (~0.5–5) → thickness AND opacity scaling. */
export function weightToVisual(weight: number): { thickness: number; opacity: number } {
  const clamped = Math.max(0.5, Math.min(5, weight));
  const t = (clamped - 0.5) / 4.5; // 0..1
  return {
    thickness: 0.4 + t * 1.8,   // 0.4..2.2 units
    opacity: 0.45 + t * 0.55,   // 0.45..1.0
  };
}
