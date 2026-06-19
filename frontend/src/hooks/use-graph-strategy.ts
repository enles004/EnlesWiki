import { useEffect, useMemo, useRef } from "react";
import type { ForceGraphMethods } from "react-force-graph-3d";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { createStrategy } from "@/lib/graph-3d/strategies";
import type { ForceAPI, CameraAPI, StrategyContext, Force } from "@/lib/graph-3d/strategies/types";
import type { Link3D, Node3D } from "@/lib/graph-3d/types";

export interface UseGraphStrategyResult {
  graphData3D: { nodes: Node3D[]; links: Link3D[] };
}

interface UseGraphStrategyArgs {
  fgRef: React.MutableRefObject<ForceGraphMethods<Node3D, Link3D> | undefined>;
}

export function useGraphStrategy({ fgRef }: UseGraphStrategyArgs): UseGraphStrategyResult {
  const data = useGraphPageStore((s) => s.graphData);
  const nodeTypeFilter = useGraphPageStore((s) => s.nodeTypeFilter);
  const activeView = useGraphPageStore((s) => s.activeView);
  const tierMap = useGraphPageStore((s) => s.tierMap);
  const importanceMap = useGraphPageStore((s) => s.importanceMap);
  const communityMap = useGraphPageStore((s) => s.communityMap);
  const explorerRoot = useGraphPageStore((s) => s.explorerState.rootNodeId);
  const explorerDepth = useGraphPageStore((s) => s.explorerState.depth);
  const circularNodeIds = useGraphPageStore((s) => s.circularNodeIds);
  const hierarchyCollapsed = useGraphPageStore((s) => s.hierarchyCollapsed);
  const physicsConfig = useGraphUIStore((s) => s.physicsConfig);

  // Cache of nodeId → Node3D from the previous render. ForceGraph3D mutates
  // these objects in-place with x/y/z, so by the next render they carry the
  // live simulation positions we can seed into newly-created node objects.
  const prevNodesRef = useRef<Map<string, Node3D>>(new Map());

  const strategy = useMemo(() => createStrategy(activeView), [activeView]);

  const ctx: StrategyContext = useMemo(
    () => ({
      tierMap,
      importanceMap,
      communityMap,
      explorerRoot,
      explorerDepth,
      circularNodeIds,
      gravity: physicsConfig.gravity,
      orbitalSpeed: physicsConfig.orbitalSpeed,
      linkDistance: physicsConfig.linkDistance ?? 60,
      hierarchyCollapsed,
    }),
    [tierMap, importanceMap, communityMap, explorerRoot, explorerDepth, circularNodeIds, physicsConfig.gravity, physicsConfig.orbitalSpeed, physicsConfig.linkDistance, hierarchyCollapsed],
  );

  const graphData3D = useMemo(() => {
    if (!data) return { nodes: [], links: [] };

    // Apply node type filter (nodeTypeFilter = types to HIDE; empty = show all).
    let source = data;
    if (nodeTypeFilter.size > 0) {
      const visibleNodes = data.nodes.filter((n) => !nodeTypeFilter.has(n.type));
      const visibleIds = new Set(visibleNodes.map((n) => n.id));
      source = {
        ...data,
        nodes: visibleNodes,
        edges: data.edges.filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target)),
      };
    }

    const result = strategy.prepareData(source, ctx);

    // Seed positions from previous simulation state so nodes keep their
    // layout instead of exploding from the origin on filter or ctx changes.
    const prev = prevNodesRef.current;
    for (const node of result.nodes) {
      const p = prev.get(node.id);
      if (p?.x !== undefined) {
        node.x = p.x; node.y = p.y ?? 0; node.z = p.z ?? 0;
        if (p.fx !== undefined) { node.fx = p.fx; node.fy = p.fy ?? 0; node.fz = p.fz ?? 0; }
      }
    }

    return result;
  }, [data, nodeTypeFilter, strategy, ctx]);

  // Keep position cache current — ForceGraph3D mutates these objects in-place.
  useEffect(() => {
    const map = new Map<string, Node3D>();
    for (const node of graphData3D.nodes) map.set(node.id, node);
    prevNodesRef.current = map;
  }, [graphData3D]);

  // Apply forces + camera whenever strategy or context changes.
  // We defer by one requestAnimationFrame so ForceGraph3D has finished
  // initialising its internal d3 simulation before we modify it.
  // Calling d3Force() while the simulation is still being set up triggers
  // a reset that briefly sets state.simulation = null; if the animation
  // loop fires in that window it reads undefined.tick() → TypeError.
  useEffect(() => {
    if (!fgRef.current || !data) return;

    const fg = fgRef.current;

    const forceAPI: ForceAPI = {
      setForce: (name, force) => {
        fg.d3Force(name, (force === null ? null : force) as any);
      },
      setAlphaTarget: (target) => {
        const fgAny = fg as unknown as { d3AlphaTarget?: (t: number) => void };
        fgAny.d3AlphaTarget?.(target);
      },
      reheat: (alpha) => {
        fg.d3ReheatSimulation();
        if (alpha !== undefined) {
          const fgAny = fg as unknown as { d3AlphaTarget?: (t: number) => void };
          fgAny.d3AlphaTarget?.(alpha);
        }
      },
    };

    const cameraAPI: CameraAPI = {
      setPosition: (pos, lookAt, durationMs = 600) => {
        fg.cameraPosition(pos, lookAt, durationMs);
      },
      fitAll: (durationMs = 800) => {
        fg.zoomToFit(durationMs, 80);
      },
    };

    const raf = requestAnimationFrame(() => {
      // Re-check ref in case component unmounted between effect and RAF
      if (!fgRef.current) return;
      strategy.configureForces(forceAPI, ctx);
      strategy.configureCamera(cameraAPI, ctx);
    });

    return () => cancelAnimationFrame(raf);
  }, [strategy, ctx, fgRef, data]);

  // Respond to physics pause toggle.
  useEffect(() => {
    if (!fgRef.current) return;
    const fgAny = fgRef.current as unknown as { d3AlphaTarget?: (t: number) => void };
    if (physicsConfig.paused) {
      fgAny.d3AlphaTarget?.(0);
    }
  }, [physicsConfig.paused, fgRef]);

  return { graphData3D };
}
