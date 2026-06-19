import type { GraphData } from "@/types/graph.types";

/**
 * Single-pass Louvain community detection on a plain edge-list.
 * Returns a Map<nodeId, communityId>. Community IDs are 0-indexed and contiguous.
 *
 * Not optimal (no hierarchical aggregation), but produces stable, useful clusters
 * for visualization purposes in ~50ms for a 3000-node graph.
 */
export function detectCommunities(data: GraphData): Map<string, number> {
  const adjacency = new Map<string, Map<string, number>>(); // nodeId -> neighborId -> weight
  let totalWeight = 0;

  for (const node of data.nodes) {
    adjacency.set(node.id, new Map());
  }

  for (const edge of data.edges) {
    if (!adjacency.has(edge.source) || !adjacency.has(edge.target)) continue;
    const sAdj = adjacency.get(edge.source)!;
    const tAdj = adjacency.get(edge.target)!;
    sAdj.set(edge.target, (sAdj.get(edge.target) ?? 0) + 1);
    tAdj.set(edge.source, (tAdj.get(edge.source) ?? 0) + 1);
    totalWeight += 2;
  }

  // Each node starts in its own community.
  const community = new Map<string, string>();
  for (const node of data.nodes) {
    community.set(node.id, node.id);
  }

  const degree = new Map<string, number>();
  for (const [nodeId, neighbors] of adjacency) {
    let d = 0;
    for (const w of neighbors.values()) d += w;
    degree.set(nodeId, d);
  }

  // Sum of edge weights inside each community + total degree of each community.
  const commIntra = new Map<string, number>();
  const commDegree = new Map<string, number>();
  for (const [nodeId, comm] of community) {
    commIntra.set(comm, 0);
    commDegree.set(comm, degree.get(nodeId) ?? 0);
  }

  const MAX_PASSES = 6;
  for (let pass = 0; pass < MAX_PASSES; pass++) {
    let moved = false;
    for (const node of data.nodes) {
      const currentComm = community.get(node.id)!;
      const k = degree.get(node.id) ?? 0;
      const neighbors = adjacency.get(node.id)!;

      // Compute weight of node's connections to each neighboring community.
      const neighborCommWeights = new Map<string, number>();
      for (const [neighbor, w] of neighbors) {
        const nc = community.get(neighbor)!;
        neighborCommWeights.set(nc, (neighborCommWeights.get(nc) ?? 0) + w);
      }

      // Remove node from its current community (compute delta for current).
      const weightInCurrent = neighborCommWeights.get(currentComm) ?? 0;
      const degCurrent = commDegree.get(currentComm) ?? 0;

      let bestComm = currentComm;
      let bestGain = 0;
      for (const [candidateComm, weightInCand] of neighborCommWeights) {
        if (candidateComm === currentComm) continue;
        const degCand = commDegree.get(candidateComm) ?? 0;
        // Modularity delta (simplified Newman-Girvan): 2 * weightIn - k * sigmaTot / m
        const gain =
          (weightInCand - weightInCurrent) -
          (k * (degCand - degCurrent + k)) / (totalWeight || 1);
        if (gain > bestGain) {
          bestGain = gain;
          bestComm = candidateComm;
        }
      }

      if (bestComm !== currentComm) {
        community.set(node.id, bestComm);
        commDegree.set(currentComm, degCurrent - k);
        commDegree.set(bestComm, (commDegree.get(bestComm) ?? 0) + k);
        commIntra.set(currentComm, (commIntra.get(currentComm) ?? 0) - weightInCurrent);
        commIntra.set(bestComm, (commIntra.get(bestComm) ?? 0) + (neighborCommWeights.get(bestComm) ?? 0));
        moved = true;
      }
    }
    if (!moved) break;
  }

  // Renumber communities to 0..N-1 contiguously.
  const remap = new Map<string, number>();
  const result = new Map<string, number>();
  let nextId = 0;
  for (const [nodeId, commStr] of community) {
    let id = remap.get(commStr);
    if (id === undefined) {
      id = nextId++;
      remap.set(commStr, id);
    }
    result.set(nodeId, id);
  }
  return result;
}

/** Quick metadata helper for downstream UI: number of distinct communities. */
export function communityCount(map: Map<string, number>): number {
  if (map.size === 0) return 0;
  let max = -1;
  for (const id of map.values()) if (id > max) max = id;
  return max + 1;
}
