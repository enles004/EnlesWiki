import { useEffect, useRef, useState } from "react";
import type { ForceGraphMethods } from "react-force-graph-3d";
import type { Link3D, Node3D } from "@/lib/graph-3d/types";
import { computeLOD, type LODSnapshot } from "@/lib/graph-3d/lod-manager";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { useIdleDetection } from "./use-idle-detection";

interface UseGraphLODArgs {
  fgRef: React.MutableRefObject<ForceGraphMethods<Node3D, Link3D> | undefined>;
  links: Link3D[];
}

const POLL_INTERVAL_MS = 1000;

export function useGraphLOD({ fgRef, links }: UseGraphLODArgs): LODSnapshot {
  const selectedNodeId = useGraphPageStore((s) => s.selectedNodeId);
  const hoveredNodeId = useGraphPageStore((s) => s.hoveredNodeId);
  const circularNodeIds = useGraphPageStore((s) => s.circularNodeIds);
  const animationEnabled = useGraphUIStore((s) => s.edgeStyleConfig.animationEnabled);
  const setPhysicsConfig = useGraphUIStore((s) => s.setPhysicsConfig);
  const physicsConfig = useGraphUIStore((s) => s.physicsConfig);

  const { idle, tabHidden } = useIdleDetection();

  const [snapshot, setSnapshot] = useState<LODSnapshot>(() =>
    computeLOD({
      links,
      selectedNodeId,
      hoveredNodeId,
      cameraDistance: 600,
      globalAnimationEnabled: animationEnabled,
      forcedAnimatedNodeIds: circularNodeIds,
    }),
  );

  // Auto-pause physics when tab is hidden; resume when visible (preserve user pause state).
  const userPausedRef = useRef(physicsConfig.paused);
  useEffect(() => {
    if (!tabHidden) userPausedRef.current = physicsConfig.paused;
  }, [physicsConfig.paused, tabHidden]);
  useEffect(() => {
    if (tabHidden && !physicsConfig.paused) {
      setPhysicsConfig({ paused: true });
    } else if (!tabHidden && physicsConfig.paused && !userPausedRef.current) {
      setPhysicsConfig({ paused: false });
    }
  }, [tabHidden, physicsConfig.paused, setPhysicsConfig]);

  // Recompute LOD periodically using current camera distance.
  useEffect(() => {
    let alive = true;
    const tick = () => {
      if (!alive) return;
      const fg = fgRef.current;
      const camera = fg?.camera();
      const cameraDistance = camera ? camera.position.length() : 600;
      const snap = computeLOD({
        links,
        selectedNodeId,
        hoveredNodeId,
        cameraDistance,
        globalAnimationEnabled: animationEnabled,
        forcedAnimatedNodeIds: circularNodeIds,
      });
      setSnapshot(snap);
      setTimeout(tick, POLL_INTERVAL_MS);
    };
    tick();
    return () => {
      alive = false;
    };
  }, [fgRef, links, selectedNodeId, hoveredNodeId, animationEnabled, circularNodeIds]);

  void idle; // surfaced for future use (e.g., dimming labels when idle); not consumed yet
  return snapshot;
}
