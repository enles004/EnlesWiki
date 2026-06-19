import { useCallback, useEffect, useRef } from "react";
import type { ForceGraphMethods } from "react-force-graph-3d";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { computeImportance } from "@/lib/graph-3d/importance";
import { detectCommunities } from "@/lib/graph-3d/community-detector";
import type { Node3D, Link3D } from "@/lib/graph-3d/types";

export interface UseGraph3DScene {
  fgRef: React.MutableRefObject<ForceGraphMethods<Node3D, Link3D> | undefined>;
  zoomToFit: (durationMs?: number) => void;
  flyToNode: (nodeId: string, durationMs?: number) => void;
  resetCamera: () => void;
}

export function useGraph3DScene(): UseGraph3DScene {
  const fgRef = useRef<ForceGraphMethods<Node3D, Link3D> | undefined>(undefined);

  const data = useGraphPageStore((s) => s.graphData);
  const setTierMap = useGraphPageStore((s) => s.setTierMap);
  const setImportanceMap = useGraphPageStore((s) => s.setImportanceMap);
  const setCommunityMap = useGraphPageStore((s) => s.setCommunityMap);
  const setCameraState = useGraphUIStore((s) => s.setCameraState);

  // Compute importance + tier + community whenever data changes.
  useEffect(() => {
    if (!data) return;
    const { tierMap, importanceMap } = computeImportance(data);
    setTierMap(tierMap);
    setImportanceMap(importanceMap);
    const communityMap = detectCommunities(data);
    setCommunityMap(communityMap);
  }, [data, setTierMap, setImportanceMap, setCommunityMap]);

  const zoomToFit = useCallback((durationMs = 800) => {
    fgRef.current?.zoomToFit(durationMs, 80);
  }, []);

  const flyToNode = useCallback((nodeId: string, durationMs = 800) => {
    const node = data?.nodes.find((n) => n.id === nodeId) as Node3D | undefined;
    if (!node || node.x === undefined) return;
    const distance = 200;
    const distRatio = 1 + distance / Math.hypot(node.x, node.y ?? 0, node.z ?? 0);
    fgRef.current?.cameraPosition(
      { x: node.x * distRatio, y: (node.y ?? 0) * distRatio, z: (node.z ?? 0) * distRatio },
      node as { x: number; y: number; z: number },
      durationMs,
    );
  }, [data]);

  const resetCamera = useCallback(() => {
    fgRef.current?.cameraPosition({ x: 0, y: 0, z: 600 }, { x: 0, y: 0, z: 0 }, 600);
    setCameraState({ distance: 600 });
  }, [setCameraState]);

  return { fgRef, zoomToFit, flyToNode, resetCamera };
}
