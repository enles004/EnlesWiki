import type { Link3D, Node3D, Tier } from "../types";
import type { Force } from "../strategies/types";

export interface OrbitalOptions {
  /** Tangential speed magnitude in scene-units / tick. Default 0.5. */
  speed?: number;
  /** Tier map — only "hub" tier nodes are treated as orbital centers. */
  tierMap: Map<string, Tier>;
}

/**
 * Adds a tangential velocity component to non-hub nodes around their nearest hub.
 * Effect: satellites slowly orbit hubs; the whole graph feels "alive".
 *
 * Algorithm per tick:
 *   1. For each non-hub node, find its nearest hub (cached after first computation).
 *   2. Compute the tangent vector perpendicular to (node - hub) in the plane spanned
 *      by that vector and a stable up-axis. Add to node velocity scaled by speed / distance.
 */
export function forceOrbital(options: OrbitalOptions): Force<Node3D, Link3D> {
  const speed = options.speed ?? 0.5;
  let nodes: Node3D[] = [];
  let hubs: Node3D[] = [];
  // Cache: nodeId -> hub object (recomputed every 240 ticks).
  let satelliteHub: Map<string, Node3D> = new Map();
  let tickCount = 0;

  const force: Force<Node3D, Link3D> = function (_alpha: number) {
    if (nodes.length === 0 || hubs.length === 0) return;
    if (tickCount % 240 === 0) {
      satelliteHub = computeNearestHubs(nodes, hubs, options.tierMap);
    }
    tickCount++;

    for (const node of nodes) {
      if (options.tierMap.get(node.id) === "hub") continue;
      const hub = satelliteHub.get(node.id);
      if (!hub) continue;

      const dx = (node.x ?? 0) - (hub.x ?? 0);
      const dy = (node.y ?? 0) - (hub.y ?? 0);
      const dz = (node.z ?? 0) - (hub.z ?? 0);
      const dist = Math.hypot(dx, dy, dz);
      if (dist < 1) continue;

      // Tangent ≈ cross(radial, up) where up = (0,1,0) for stability.
      // tangent = (dz*1 - dy*0, dx*0 - dz*0, dy*0 - dx*1) simplified to (dz, 0, -dx).
      const tangentX = dz;
      const tangentY = 0;
      const tangentZ = -dx;
      const tLen = Math.hypot(tangentX, tangentY, tangentZ) || 1;
      const factor = (speed / dist) * (1 / tLen);

      node.vx = (node.vx ?? 0) + tangentX * factor;
      node.vy = (node.vy ?? 0) + tangentY * factor;
      node.vz = (node.vz ?? 0) + tangentZ * factor;
    }
  };

  force.initialize = function (n: Node3D[]) {
    nodes = n;
    hubs = nodes.filter((node) => options.tierMap.get(node.id) === "hub");
    tickCount = 0;
    satelliteHub = new Map();
  };

  return force;
}

function computeNearestHubs(
  nodes: Node3D[],
  hubs: Node3D[],
  tierMap: Map<string, Tier>,
): Map<string, Node3D> {
  const result = new Map<string, Node3D>();
  if (hubs.length === 0) return result;
  for (const node of nodes) {
    if (tierMap.get(node.id) === "hub") continue;
    let bestHub = hubs[0];
    let bestDist = Infinity;
    for (const hub of hubs) {
      const dx = (node.x ?? 0) - (hub.x ?? 0);
      const dy = (node.y ?? 0) - (hub.y ?? 0);
      const dz = (node.z ?? 0) - (hub.z ?? 0);
      const d = dx * dx + dy * dy + dz * dz;
      if (d < bestDist) {
        bestDist = d;
        bestHub = hub;
      }
    }
    result.set(node.id, bestHub);
  }
  return result;
}
