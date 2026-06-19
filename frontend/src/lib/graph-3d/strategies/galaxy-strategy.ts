// d3-force-3d ships no .d.ts — import at runtime; cast to structural Force type.
// @ts-expect-error no type declarations for d3-force-3d
import { forceManyBody, forceLink, forceCenter, forceCollide } from "d3-force-3d";
import type { Graph3DStrategy, StrategyContext, ForceAPI, CameraAPI, Force } from "./types";
import type { GraphData } from "@/types/graph.types";
import type { Link3D, Node3D } from "../types";
import { forceOrbital } from "../forces/force-orbital";
import { forceMagnetic } from "../forces/force-magnetic";
import { ALPHA_DRIFT_MIN } from "../forces/force-alpha-drift";

const COLLIDE_RADIUS_BY_TIER: Record<"hub" | "mid" | "leaf", number> = {
  hub: 18,
  mid: 11,
  leaf: 7,
};

export const galaxyStrategy: Graph3DStrategy = {
  viewMode: "force",

  prepareData(data: GraphData, _ctx: StrategyContext): { nodes: Node3D[]; links: Link3D[] } {
    const nodes = data.nodes.map((n) => ({ ...n })) as Node3D[];
    const nodeIds = new Set(nodes.map((n) => n.id));
    const links = data.edges
      .filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target))
      .map((e) => ({
        source: e.source,
        target: e.target,
        type: e.type,
      })) as Link3D[];
    return { nodes, links };
  },

  configureForces(api: ForceAPI, ctx: StrategyContext): void {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const d3: any = { forceManyBody, forceLink, forceCenter, forceCollide };

    api.setForce(
      "charge",
      d3.forceManyBody().strength(-120 / Math.max(ctx.gravity, 0.5)).distanceMax(300).theta(0.9) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "link",
      d3.forceLink().id((n: Node3D) => n.id).distance(ctx.linkDistance ?? 60).strength(0.8) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "center",
      d3.forceCenter(0, 0, 0).strength(0.04 * ctx.gravity) as Force<Node3D, Link3D>,
    );
    api.setForce(
      "collide",
      d3.forceCollide((n: Node3D) => COLLIDE_RADIUS_BY_TIER[ctx.tierMap.get(n.id) ?? "leaf"])
        .strength(1)
        .iterations(3) as Force<Node3D, Link3D>,
    );
    api.setForce("orbital", null);
    if (ctx.communityMap.size > 0) {
      api.setForce("magnetic", forceMagnetic({ communityMap: ctx.communityMap, strength: 0.04 }));
    } else {
      api.setForce("magnetic", null);
    }
    // Keep simulation gently alive so physics param changes take effect smoothly.
    api.setAlphaTarget(ALPHA_DRIFT_MIN);
  },

  configureCamera(api: CameraAPI, _ctx: StrategyContext): void {
    api.setPosition({ x: 0, y: 0, z: 600 }, { x: 0, y: 0, z: 0 }, 600);
  },
};
