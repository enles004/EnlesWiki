import type { Link3D, Node3D } from "../types";
import type { Force } from "../strategies/types";

export interface MagneticOptions {
  /** Map<nodeId, communityId>. Nodes with same id attract their community centroid. */
  communityMap: Map<string, number>;
  /** Spring strength toward centroid per tick. Default 0.04. */
  strength?: number;
}

/**
 * Soft attraction force pulling nodes toward their community's centroid.
 * Effect: same-community nodes cluster together visually.
 *
 * Recomputes centroids every tick (fast: one pass over all nodes).
 */
export function forceMagnetic(options: MagneticOptions): Force<Node3D, Link3D> {
  const strength = options.strength ?? 0.04;
  let nodes: Node3D[] = [];

  const force: Force<Node3D, Link3D> = function (alpha: number) {
    if (nodes.length === 0) return;

    // 1. Compute centroid per community.
    const sums = new Map<number, { x: number; y: number; z: number; count: number }>();
    for (const node of nodes) {
      const c = options.communityMap.get(node.id);
      if (c === undefined) continue;
      let acc = sums.get(c);
      if (!acc) {
        acc = { x: 0, y: 0, z: 0, count: 0 };
        sums.set(c, acc);
      }
      acc.x += node.x ?? 0;
      acc.y += node.y ?? 0;
      acc.z += node.z ?? 0;
      acc.count++;
    }
    const centroids = new Map<number, { x: number; y: number; z: number }>();
    for (const [c, acc] of sums) {
      centroids.set(c, { x: acc.x / acc.count, y: acc.y / acc.count, z: acc.z / acc.count });
    }

    // 2. Pull each node toward its community centroid.
    const factor = strength * alpha;
    for (const node of nodes) {
      const c = options.communityMap.get(node.id);
      if (c === undefined) continue;
      const centroid = centroids.get(c);
      if (!centroid) continue;
      node.vx = (node.vx ?? 0) + (centroid.x - (node.x ?? 0)) * factor;
      node.vy = (node.vy ?? 0) + (centroid.y - (node.y ?? 0)) * factor;
      node.vz = (node.vz ?? 0) + (centroid.z - (node.z ?? 0)) * factor;
    }
  };

  force.initialize = function (n: Node3D[]) {
    nodes = n;
  };

  return force;
}
