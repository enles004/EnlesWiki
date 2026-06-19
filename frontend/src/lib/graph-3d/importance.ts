import type { GraphData } from "@/types/graph.types";
import type { ImportanceResult, Tier } from "./types";

const HUB_PERCENTILE = 0.9;
const MID_PERCENTILE = 0.6;

export function computeImportance(data: GraphData): ImportanceResult {
  const inDegree = new Map<string, number>();
  const outDegree = new Map<string, number>();

  for (const node of data.nodes) {
    inDegree.set(node.id, 0);
    outDegree.set(node.id, 0);
  }

  for (const edge of data.edges) {
    outDegree.set(edge.source, (outDegree.get(edge.source) ?? 0) + 1);
    inDegree.set(edge.target, (inDegree.get(edge.target) ?? 0) + 1);
  }

  const importanceMap = new Map<string, number>();
  const sorted: number[] = [];
  for (const node of data.nodes) {
    const imp = (inDegree.get(node.id) ?? 0) + (outDegree.get(node.id) ?? 0);
    importanceMap.set(node.id, imp);
    sorted.push(imp);
  }
  sorted.sort((a, b) => a - b);

  const hubThreshold = percentile(sorted, HUB_PERCENTILE);
  const midThreshold = percentile(sorted, MID_PERCENTILE);

  const tierMap = new Map<string, Tier>();
  for (const [id, imp] of importanceMap) {
    let tier: Tier;
    if (imp >= hubThreshold) tier = "hub";
    else if (imp >= midThreshold) tier = "mid";
    else tier = "leaf";
    tierMap.set(id, tier);
  }

  return { tierMap, importanceMap, hubThreshold, midThreshold };
}

function percentile(sorted: number[], p: number): number {
  if (sorted.length === 0) return 0;
  const idx = Math.min(sorted.length - 1, Math.floor(sorted.length * p));
  return sorted[idx];
}

export function getInOutDegree(data: GraphData, nodeId: string): { in: number; out: number } {
  let inD = 0;
  let outD = 0;
  for (const edge of data.edges) {
    if (edge.source === nodeId) outD++;
    if (edge.target === nodeId) inD++;
  }
  return { in: inD, out: outD };
}
