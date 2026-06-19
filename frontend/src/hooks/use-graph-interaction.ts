import { useCallback, useRef } from "react";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import type { Node3D } from "@/lib/graph-3d/types";

export interface UseGraphInteraction {
  onNodeClick: (node: Node3D) => void;
  onNodeRightClick: (node: Node3D, event: MouseEvent) => void;
  onNodeHover: (node: Node3D | null) => void;
  onNodeDragEnd: (node: Node3D) => void;
  onBackgroundClick: () => void;
  onBackgroundRightClick: () => void;
}

export function useGraphInteraction(): UseGraphInteraction {
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const hoverNode = useGraphPageStore((s) => s.hoverNode);
  const addPinnedNode = useGraphPageStore((s) => s.addPinnedNode);
  const removePinnedNode = useGraphPageStore((s) => s.removePinnedNode);
  const pinnedIds = useGraphPageStore((s) => s.pinnedNodeIds);
  const openRightPanel = useGraphUIStore((s) => s.openRightPanel);
  const showTooltip = useGraphUIStore((s) => s.showTooltip);
  const hideTooltip = useGraphUIStore((s) => s.hideTooltip);
  const showContextMenu = useGraphUIStore((s) => s.showContextMenu);
  const hideContextMenu = useGraphUIStore((s) => s.hideContextMenu);

  const activeView = useGraphPageStore((s) => s.activeView);
  const setExplorerRoot = useGraphPageStore((s) => s.setExplorerRoot);
  const pushExplorerHistory = useGraphPageStore((s) => s.pushExplorerHistory);
  const explorerRoot = useGraphPageStore((s) => s.explorerState.rootNodeId);
  const toggleHierarchyCollapse = useGraphPageStore((s) => s.toggleHierarchyCollapse);

  const lastClickRef = useRef<{ nodeId: string; t: number } | null>(null);

  const onNodeClick = useCallback(
    (node: Node3D) => {
      const now = Date.now();
      const prev = lastClickRef.current;
      const isDoubleClick = prev && prev.nodeId === node.id && now - prev.t < 350;
      lastClickRef.current = { nodeId: node.id, t: now };

      if (isDoubleClick) {
        if (activeView === "explorer") {
          if (explorerRoot && explorerRoot !== node.id) {
            pushExplorerHistory(explorerRoot);
          }
          setExplorerRoot(node.id);
          return;
        }
        if (activeView === "tree") {
          toggleHierarchyCollapse(node.id);
          return;
        }
        // Galaxy / Flow double-click: keep selection + aggressive zoom.
        selectNode(node.id);
        openRightPanel("detail");
        hideContextMenu();
        window.dispatchEvent(
          new CustomEvent("graph:focus-node", { detail: { id: node.id, zoom: true } }),
        );
        return;
      }

      selectNode(node.id);
      openRightPanel("detail");
      hideContextMenu();
      // Single click in Galaxy / Flow gently pans the camera to look at the
      // node without changing zoom, so the panel and the node align without
      // requiring an extra "center selected" button press.
      if (activeView === "force" || activeView === "dependency") {
        window.dispatchEvent(
          new CustomEvent("graph:focus-node", { detail: { id: node.id, zoom: false } }),
        );
      }
    },
    [selectNode, openRightPanel, hideContextMenu, activeView, explorerRoot, setExplorerRoot, pushExplorerHistory, toggleHierarchyCollapse],
  );

  const onNodeRightClick = useCallback(
    (node: Node3D, event: MouseEvent) => {
      event.preventDefault();
      // showContextMenu accepts Omit<ContextMenuData, "visible"> — store sets visible: true internally
      showContextMenu({ nodeId: node.id, x: event.clientX, y: event.clientY });
    },
    [showContextMenu],
  );

  const onNodeHover = useCallback(
    (node: Node3D | null) => {
      if (node) {
        hoverNode(node.id);
        // tooltip positioning is handled separately by the canvas using scene-projector
      } else {
        hoverNode(null);
        hideTooltip();
      }
    },
    [hoverNode, hideTooltip],
  );

  const onNodeDragEnd = useCallback(
    (node: Node3D) => {
      // Drag-to-pin: lock final position by setting fx/fy/fz on the mutable node ref
      // (react-force-graph-3d uses these to fix the node in the simulation).
      node.fx = node.x;
      node.fy = node.y;
      node.fz = node.z;
      addPinnedNode(node.id);
    },
    [addPinnedNode],
  );

  const onBackgroundClick = useCallback(() => {
    selectNode(null);
    hideContextMenu();
  }, [selectNode, hideContextMenu]);

  const onBackgroundRightClick = useCallback(() => {
    hideContextMenu();
  }, [hideContextMenu]);

  // pinnedIds and removePinnedNode are exposed via use-pinned-nodes (Task 11) — not used directly here.
  void pinnedIds;
  void removePinnedNode;
  // showTooltip is available for callers via the canvas hover pipeline — not triggered from this hook.
  void showTooltip;

  return {
    onNodeClick,
    onNodeRightClick,
    onNodeHover,
    onNodeDragEnd,
    onBackgroundClick,
    onBackgroundRightClick,
  };
}
