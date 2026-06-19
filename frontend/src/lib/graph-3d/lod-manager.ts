import type { Link3D, Node3D } from "./types";

const NODE_LABEL_DISTANCE = 200;
const EDGE_LABEL_DISTANCE = 250;
const EDGE_ANIMATION_DISTANCE = 400;
const MAX_ANIMATED_EDGES = 1500;

export interface LODSnapshot {
  /** Set of edge keys (source-target-type) that should have animation enabled this frame. */
  animatedEdgeKeys: Set<string>;
  /** Predicate: should this node label be visible? */
  showNodeLabel: (node: Node3D, distance: number) => boolean;
  /** Predicate: should this edge label be visible? */
  showEdgeLabel: (link: Link3D, distance: number) => boolean;
}

export function makeLink3DKey(link: Link3D): string {
  const src = typeof link.source === "string" ? link.source : link.source.id;
  const tgt = typeof link.target === "string" ? link.target : link.target.id;
  return `${src}|${tgt}|${link.type}`;
}

export function computeLOD(opts: {
  links: Link3D[];
  selectedNodeId: string | null;
  hoveredNodeId: string | null;
  cameraDistance: number;
  globalAnimationEnabled: boolean;
  forcedAnimatedNodeIds: Set<string>; // e.g., circularNodeIds always animated
}): LODSnapshot {
  const animatedEdgeKeys = new Set<string>();

  if (opts.globalAnimationEnabled || opts.forcedAnimatedNodeIds.size > 0) {
    // Prioritize circular + selected/hovered neighborhood, then fill up to budget.
    const priorityKeys: string[] = [];
    const restKeys: string[] = [];

    for (const link of opts.links) {
      const src = typeof link.source === "string" ? link.source : link.source.id;
      const tgt = typeof link.target === "string" ? link.target : link.target.id;
      const key = makeLink3DKey(link);

      const isPriority =
        (opts.forcedAnimatedNodeIds.has(src) && opts.forcedAnimatedNodeIds.has(tgt)) ||
        src === opts.selectedNodeId ||
        tgt === opts.selectedNodeId ||
        src === opts.hoveredNodeId ||
        tgt === opts.hoveredNodeId;

      if (isPriority) priorityKeys.push(key);
      else if (opts.globalAnimationEnabled) restKeys.push(key);
    }

    for (const k of priorityKeys) animatedEdgeKeys.add(k);
    if (opts.globalAnimationEnabled) {
      const remaining = Math.max(0, MAX_ANIMATED_EDGES - animatedEdgeKeys.size);
      for (let i = 0; i < remaining && i < restKeys.length; i++) {
        animatedEdgeKeys.add(restKeys[i]);
      }
    }
  }

  return {
    animatedEdgeKeys,
    showNodeLabel: (_node, distance) => distance < NODE_LABEL_DISTANCE,
    showEdgeLabel: (link, distance) => {
      if (distance < EDGE_LABEL_DISTANCE) return true;
      const src = typeof link.source === "string" ? link.source : link.source.id;
      const tgt = typeof link.target === "string" ? link.target : link.target.id;
      return (
        src === opts.selectedNodeId ||
        tgt === opts.selectedNodeId ||
        src === opts.hoveredNodeId ||
        tgt === opts.hoveredNodeId
      );
    },
  };
}

export { EDGE_LABEL_DISTANCE, EDGE_ANIMATION_DISTANCE, MAX_ANIMATED_EDGES, NODE_LABEL_DISTANCE };
