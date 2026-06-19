// d3-force-3d ships no .d.ts — import at runtime; cast to structural Force type.
// @ts-expect-error no type declarations for d3-force-3d
import { forceManyBody, forceLink, forceCollide, forceY, forceX } from "d3-force-3d";
import type { Graph3DStrategy, StrategyContext, ForceAPI, CameraAPI, Force } from "./types";
import type { GraphData } from "@/types/graph.types";
import type { Link3D, Node3D } from "../types";

export const hierarchyStrategy: Graph3DStrategy = {
  viewMode: "tree",

  prepareData(data: GraphData, ctx: StrategyContext): { nodes: Node3D[]; links: Link3D[] } {
    // Keep only CONTAINS edges.
    const containsEdges = data.edges.filter((e) => e.type === "CONTAINS");

    // Compute depth via BFS from root nodes (no incoming CONTAINS).
    const incoming = new Map<string, number>();
    for (const n of data.nodes) incoming.set(n.id, 0);
    for (const e of containsEdges) {
      incoming.set(e.target, (incoming.get(e.target) ?? 0) + 1);
    }
    const roots = data.nodes.filter((n) => (incoming.get(n.id) ?? 0) === 0);

    const children = new Map<string, string[]>();
    for (const e of containsEdges) {
      if (!children.has(e.source)) children.set(e.source, []);
      children.get(e.source)!.push(e.target);
    }

    const depthMap = new Map<string, number>();
    const queue: Array<{ id: string; depth: number }> = roots.map((r) => ({ id: r.id, depth: 0 }));
    while (queue.length > 0) {
      const { id, depth } = queue.shift()!;
      if (depthMap.has(id)) continue;
      depthMap.set(id, depth);
      for (const c of children.get(id) ?? []) {
        queue.push({ id: c, depth: depth + 1 });
      }
    }

    // Compute hidden node IDs: descendants of any collapsed node.
    const hiddenIds = new Set<string>();
    for (const collapsedId of ctx.hierarchyCollapsed) {
      const queue: string[] = [];
      for (const c of children.get(collapsedId) ?? []) queue.push(c);
      while (queue.length > 0) {
        const id = queue.shift()!;
        if (hiddenIds.has(id)) continue;
        hiddenIds.add(id);
        for (const c of children.get(id) ?? []) queue.push(c);
      }
    }

    const nodes = data.nodes
      .filter((n) => !hiddenIds.has(n.id))
      .map((n) => ({
        ...n,
        depth: depthMap.get(n.id) ?? 0,
      })) as Node3D[];

    const nodeIds = new Set(nodes.map((n) => n.id));
    const links = containsEdges
      .filter((e) => !hiddenIds.has(e.source) && !hiddenIds.has(e.target))
      .filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target))
      .map((e) => ({
        source: e.source,
        target: e.target,
        type: e.type,
      })) as Link3D[];

    return { nodes, links };
  },

  configureForces(api: ForceAPI, _ctx: StrategyContext): void {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const d3: any = { forceManyBody, forceLink, forceCollide, forceY, forceX };

    api.setForce(
      "charge",
      d3.forceManyBody().strength(-180).distanceMax(280) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "link",
      d3.forceLink().id((n: Node3D) => n.id).distance(80).strength(0.7) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "collide",
      d3.forceCollide(6).strength(0.9) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "y",
      d3.forceY((n: Node3D) => -((n.depth ?? 0) * 80)).strength(0.6) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "x",
      d3.forceX(0).strength(0.05) as Force<Node3D, Link3D>,
    );
    api.setForce("center", null);
    api.setForce("orbital", null);
    api.setForce("magnetic", null);
    api.setAlphaTarget(0); // Hierarchy settles; no alpha drift.
    api.reheat(0.6);
  },

  configureCamera(api: CameraAPI, _ctx: StrategyContext): void {
    api.setPosition({ x: 0, y: 0, z: 700 }, { x: 0, y: 0, z: 0 }, 700);
  },

  onNodeDoubleClick(_node: Node3D, _ctx: StrategyContext): boolean {
    // Phase 2 stub: subtree expand/collapse arrives in Phase 4 polish; for now, no-op.
    return true; // suppress default behavior
  },
};
