export interface TooltipData {
  nodeId: string | null;
  edgeKey: string | null;
  x: number;
  y: number;
}

export interface ContextMenuData {
  nodeId: string | null;
  x: number;
  y: number;
  visible: boolean;
}

export interface LayoutProgressData {
  running: boolean;
  percent: number;
  viewMode: string;
}

export type RightPanelTab = "detail" | "paths" | "chat";
