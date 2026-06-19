"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import {
  Focus,
  Route,
  AlertTriangle,
  ChevronsRight,
  Copy,
  Search,
  MessageSquare,
  PinOff,
} from "lucide-react";
import { usePinnedNodes } from "@/hooks/use-pinned-nodes";

interface GraphContextMenuProps {
  repoName: string;
  onAskAI: () => void;
}

export function GraphContextMenu({ repoName, onAskAI }: GraphContextMenuProps) {
  const contextMenuState = useGraphUIStore((s) => s.contextMenuState);
  const hideContextMenu = useGraphUIStore((s) => s.hideContextMenu);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const expandNode = useGraphPageStore((s) => s.expandNode);
  const openRightPanel = useGraphUIStore((s) => s.openRightPanel);
  const graphData = useGraphPageStore((s) => s.graphData);
  const { isPinned, unpin } = usePinnedNodes();
  const router = useRouter();
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        hideContextMenu();
      }
    };
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") hideContextMenu();
    };
    if (contextMenuState.visible) {
      document.addEventListener("mousedown", handleClick);
      document.addEventListener("keydown", handleEscape);
    }
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [contextMenuState.visible, hideContextMenu]);

  if (!contextMenuState.visible || !contextMenuState.nodeId) return null;

  const node = graphData?.nodes.find((n) => n.id === contextMenuState.nodeId);

  type MenuItem =
    | { icon: typeof Focus; label: string; action: () => void }
    | { divider: true };

  const items: MenuItem[] = [
    { icon: Focus, label: "Focus on this node", action: () => { selectNode(contextMenuState.nodeId); openRightPanel("detail"); } },
    { icon: Route, label: "Shortest path from here", action: () => { selectNode(contextMenuState.nodeId); openRightPanel("paths"); } },
    { icon: AlertTriangle, label: "Impact analysis", action: () => { selectNode(contextMenuState.nodeId); openRightPanel("paths"); } },
    { icon: ChevronsRight, label: "Expand neighbors", action: () => { expandNode(contextMenuState.nodeId!); } },
    { divider: true },
    { icon: Copy, label: "Copy file path", action: () => { if (node) navigator.clipboard.writeText(node.file_path); } },
    { icon: Search, label: "Search in code", action: () => { if (node) router.push(`/search?repo=${repoName}&query=${encodeURIComponent(node.label)}`); } },
    { icon: MessageSquare, label: "Ask AI about this", action: () => { selectNode(contextMenuState.nodeId); openRightPanel("chat"); onAskAI(); } },
  ];

  return (
    <div
      ref={menuRef}
      className="fixed z-50 min-w-[200px] rounded-lg border border-border/50 bg-popover/95 py-1 shadow-lg backdrop-blur-sm"
      style={{ left: contextMenuState.x, top: contextMenuState.y }}
    >
      {items.map((item, i) => {
        if ("divider" in item) {
          return <div key={i} className="my-1 h-px bg-border/30" />;
        }
        const Icon = item.icon;
        return (
          <button
            key={i}
            onClick={() => {
              item.action();
              hideContextMenu();
            }}
            className="flex w-full items-center gap-2 px-3 py-1.5 text-xs hover:bg-muted/50 transition-colors"
          >
            <Icon className="size-3.5 text-muted-foreground" />
            {item.label}
          </button>
        );
      })}
      {node && isPinned(node.id) && (
        <>
          <div className="my-1 h-px bg-border/30" />
          <button
            type="button"
            onClick={() => {
              unpin(node as never);
              hideContextMenu();
            }}
            className="flex w-full items-center gap-2 px-3 py-1.5 text-xs hover:bg-muted/50 transition-colors"
          >
            <PinOff className="size-3.5 text-muted-foreground" />
            Unpin node
          </button>
        </>
      )}
    </div>
  );
}
