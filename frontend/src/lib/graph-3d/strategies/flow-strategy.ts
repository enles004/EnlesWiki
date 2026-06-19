// d3-force-3d ships no .d.ts — import at runtime; cast to structural Force type.
// @ts-expect-error no type declarations for d3-force-3d
import { forceManyBody, forceLink, forceCollide, forceX, forceY, forceZ } from "d3-force-3d";
import type { Graph3DStrategy, StrategyContext, ForceAPI, CameraAPI, Force } from "./types";
import type { GraphData } from "@/types/graph.types";
import type { Link3D, Node3D } from "../types";

const DEP_EDGE_TYPES = new Set(["IMPORTS", "CALLS", "EXTENDS", "IMPLEMENTS"]);

export const flowStrategy: Graph3DStrategy = {
  viewMode: "dependency",

  prepareData(data: GraphData, ctx: StrategyContext): { nodes: Node3D[]; links: Link3D[] } {
    const depEdges = data.edges.filter((e) => DEP_EDGE_TYPES.has(e.type));

    // Topological-ish depth: BFS from nodes with no incoming dep edges.
    const incoming = new Map<string, number>();
    for (const n of data.nodes) incoming.set(n.id, 0);
    for (const e of depEdges) incoming.set(e.target, (incoming.get(e.target) ?? 0) + 1);
    const sources = data.nodes.filter((n) => (incoming.get(n.id) ?? 0) === 0);

    const outgoing = new Map<string, string[]>();
    for (const e of depEdges) {
      if (!outgoing.has(e.source)) outgoing.set(e.source, []);
      outgoing.get(e.source)!.push(e.target);
    }

    const depDepthMap = new Map<string, number>();
    const queue: Array<{ id: string; depth: number }> = sources.map((s) => ({ id: s.id, depth: 0 }));
    while (queue.length > 0) {
      const { id, depth } = queue.shift()!;
      if (depDepthMap.has(id)) continue;
      depDepthMap.set(id, depth);
      for (const t of outgoing.get(id) ?? []) {
        queue.push({ id: t, depth: depth + 1 });
      }
    }

    const nodes = data.nodes.map((n) => ({
      ...n,
      depDepth: depDepthMap.get(n.id) ?? 0,
      inCircular: ctx.circularNodeIds.has(n.id),
    })) as Node3D[];

    const nodeIds = new Set(nodes.map((n) => n.id));
    const links = depEdges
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
    const d3: any = { forceManyBody, forceLink, forceCollide, forceX, forceY, forceZ };

    api.setForce(
      "charge",
      d3.forceManyBody().strength(-220).distanceMax(320) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "link",
      d3.forceLink().id((n: Node3D) => n.id).distance(120).strength(0.5) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "collide",
      d3.forceCollide(6).strength(0.85) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "x",
      d3.forceX((n: Node3D) => ((n.depDepth ?? 0) - 4) * 110).strength(0.55) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "y",
      d3.forceY(0).strength(0.05) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "z",
      d3.forceZ(0).strength(0.05) as Force<Node3D, Link3D>,
    );
    api.setForce("center", null);
    api.setForce("orbital", null);
    api.setForce("magnetic", null);
    api.setAlphaTarget(0);
    api.reheat(0.6);
  },

  configureCamera(api: CameraAPI, _ctx: StrategyContext): void {
    api.setPosition({ x: 0, y: 0, z: 800 }, { x: 0, y: 0, z: 0 }, 700);
  },
};
