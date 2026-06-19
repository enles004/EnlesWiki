// d3-force-3d ships no .d.ts — import at runtime; cast to structural Force type.
// @ts-expect-error no type declarations for d3-force-3d
import { forceManyBody, forceLink, forceCollide } from "d3-force-3d";
import type { Graph3DStrategy, StrategyContext, ForceAPI, CameraAPI, Force } from "./types";
import type { GraphData } from "@/types/graph.types";
import type { Link3D, Node3D } from "../types";
import { forceOrbital } from "../forces/force-orbital";
import { ALPHA_DRIFT_MIN } from "../forces/force-alpha-drift";

export const localStrategy: Graph3DStrategy = {
  viewMode: "explorer",

  prepareData(data: GraphData, ctx: StrategyContext): { nodes: Node3D[]; links: Link3D[] } {
    const rootId = ctx.explorerRoot;
    if (!rootId) {
      // No root selected — show empty until user picks one.
      return { nodes: [], links: [] };
    }

    // BFS from root with given depth.
    const adjacency = new Map<string, Set<string>>();
    for (const n of data.nodes) adjacency.set(n.id, new Set());
    for (const e of data.edges) {
      adjacency.get(e.source)?.add(e.target);
      adjacency.get(e.target)?.add(e.source);
    }

    const bfsLayer = new Map<string, number>();
    bfsLayer.set(rootId, 0);
    const queue: Array<{ id: string; layer: number }> = [{ id: rootId, layer: 0 }];
    while (queue.length > 0) {
      const { id, layer } = queue.shift()!;
      if (layer >= ctx.explorerDepth) continue;
      for (const neighbor of adjacency.get(id) ?? []) {
        if (bfsLayer.has(neighbor)) continue;
        bfsLayer.set(neighbor, layer + 1);
        queue.push({ id: neighbor, layer: layer + 1 });
      }
    }

    const visibleIds = new Set(bfsLayer.keys());
    const nodes = data.nodes
      .filter((n) => visibleIds.has(n.id))
      .map((n) => {
        const node = { ...n, bfsLayer: bfsLayer.get(n.id) ?? 0 } as Node3D;
        if (n.id === rootId) {
          node.fx = 0;
          node.fy = 0;
          node.fz = 0;
        }
        return node;
      });

    const nodeIds = new Set(nodes.map((n) => n.id));
    const links = data.edges
      .filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target))
      .filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target))
      .map((e) => ({ source: e.source, target: e.target, type: e.type })) as Link3D[];

    return { nodes, links };
  },

  configureForces(api: ForceAPI, ctx: StrategyContext): void {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const d3: any = { forceManyBody, forceLink, forceCollide };

    api.setForce(
      "charge",
      d3.forceManyBody().strength(-200).distanceMax(260) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "link",
      d3.forceLink().id((n: Node3D) => n.id).distance(80).strength(0.6) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "collide",
      d3.forceCollide(6).strength(0.9) as Force<Node3D, Link3D>,
    );
    api.setForce("x", null);
    api.setForce("y", null);
    api.setForce("z", null);
    api.setForce("center", null);
    // Orbital around root only — reuse hub-tier mechanism by injecting a per-view fake tier.
    if (ctx.explorerRoot) {
      const rootOnlyTier = new Map(ctx.tierMap);
      for (const [id] of rootOnlyTier) rootOnlyTier.set(id, "leaf");
      rootOnlyTier.set(ctx.explorerRoot, "hub");
      api.setForce("orbital", forceOrbital({ tierMap: rootOnlyTier, speed: ctx.orbitalSpeed * 1.2 }));
    } else {
      api.setForce("orbital", null);
    }
    api.setForce("magnetic", null);
    api.setAlphaTarget(ALPHA_DRIFT_MIN);
    api.reheat(0.4);
  },

  configureCamera(api: CameraAPI, _ctx: StrategyContext): void {
    api.setPosition({ x: 0, y: 0, z: 400 }, { x: 0, y: 0, z: 0 }, 700);
  },

  onNodeDoubleClick(node: Node3D, _ctx: StrategyContext): boolean {
    // The hook layer will detect this and update explorerRoot in the store.
    // We return false to let default click handling proceed afterwards.
    void node;
    return false;
  },
};
