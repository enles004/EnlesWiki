import { useCallback } from "react";
import { useGraphPageStore } from "@/stores/graph-page-store";
import type { Node3D } from "@/lib/graph-3d/types";

export function usePinnedNodes() {
  const pinnedIds = useGraphPageStore((s) => s.pinnedNodeIds);
  const removePin = useGraphPageStore((s) => s.removePinnedNode);
  const clearPins = useGraphPageStore((s) => s.clearPins);

  const isPinned = useCallback((id: string) => pinnedIds.has(id), [pinnedIds]);

  const unpin = useCallback(
    (node: Node3D) => {
      delete node.fx;
      delete node.fy;
      delete node.fz;
      removePin(node.id);
      // Reheat the simulation so the released node actually moves.
      // Without this the simulation is too cool and the node stays frozen in place.
      window.dispatchEvent(new CustomEvent("graph:cmd", { detail: "reheat" }));
    },
    [removePin],
  );

  return { pinnedIds, isPinned, unpin, clearPins };
}
