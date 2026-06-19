import { create } from "zustand";
import { devtools as zustandDevtools } from "zustand/middleware";
import { DependencyGranularity } from "@/types/graph.types";
import { TooltipData, ContextMenuData, LayoutProgressData, RightPanelTab } from "@/types/graph-layout.types";

interface EdgeStyleConfig {
  weightEnabled: boolean;
  animationEnabled: boolean;
  labelMode: "all" | "auto" | "off";
  edgeOpacity: number;   // 0.1 - 1.0
  nodeScale: number;     // 0.5 - 2.0
}

interface PhysicsConfig {
  gravity: number;       // 0.5 - 2.0  (node repulsion multiplier)
  orbitalSpeed: number;  // 0 - 1      (orbital drift)
  linkDistance: number;  // 30 - 200   (preferred edge length)
  paused: boolean;
}

interface CameraStateUI {
  distance: number;
  autoRotate: boolean;
}

interface GraphUIState {
  sidebarOpen: boolean;
  rightPanelTab: RightPanelTab;
  rightPanelOpen: boolean;
  tooltipState: TooltipData;
  contextMenuState: ContextMenuData;
  layoutProgress: LayoutProgressData;
  depGranularity: DependencyGranularity;
  showCircularOnly: boolean;
  sidebarCollapsed: boolean;
  edgeStyleConfig: EdgeStyleConfig;
  physicsConfig: PhysicsConfig;
  cameraState: CameraStateUI;

  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  openRightPanel: (tab: RightPanelTab) => void;
  closeRightPanel: () => void;
  showTooltip: (data: TooltipData) => void;
  hideTooltip: () => void;
  showContextMenu: (data: Omit<ContextMenuData, "visible">) => void;
  hideContextMenu: () => void;
  setLayoutProgress: (data: LayoutProgressData) => void;
  setDepGranularity: (g: DependencyGranularity) => void;
  setShowCircularOnly: (show: boolean) => void;
  toggleSidebarCollapse: () => void;
  setEdgeStyleConfig: (patch: Partial<EdgeStyleConfig>) => void;
  setPhysicsConfig: (patch: Partial<PhysicsConfig>) => void;
  setCameraState: (patch: Partial<CameraStateUI>) => void;
}

const initialTooltip: TooltipData = { nodeId: null, edgeKey: null, x: 0, y: 0 };
const initialContextMenu: ContextMenuData = { nodeId: null, x: 0, y: 0, visible: false };
const initialLayoutProgress: LayoutProgressData = { running: false, percent: 0, viewMode: "force" };

const initialState = {
  sidebarOpen: true,
  rightPanelTab: "chat" as RightPanelTab,
  rightPanelOpen: false,
  tooltipState: initialTooltip,
  contextMenuState: initialContextMenu,
  layoutProgress: initialLayoutProgress,
  depGranularity: "file" as DependencyGranularity,
  showCircularOnly: false,
  sidebarCollapsed: false,
  edgeStyleConfig: { weightEnabled: false, animationEnabled: false, labelMode: "auto", edgeOpacity: 1.0, nodeScale: 1.0 } as EdgeStyleConfig,
  physicsConfig: { gravity: 1.0, orbitalSpeed: 0.5, linkDistance: 60, paused: false } as PhysicsConfig,
  cameraState: { distance: 600, autoRotate: false } as CameraStateUI,
};

export const useGraphUIStore = create<GraphUIState>()(
  zustandDevtools(
    (set) => ({
      ...initialState,
      toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      openRightPanel: (tab) => set({ rightPanelTab: tab, rightPanelOpen: true }),
      closeRightPanel: () => set({ rightPanelOpen: false }),
      showTooltip: (data) => set({ tooltipState: data }),
      hideTooltip: () => set({ tooltipState: initialTooltip }),
      showContextMenu: (data) => set({ contextMenuState: { ...data, visible: true } }),
      hideContextMenu: () => set({ contextMenuState: initialContextMenu }),
      setLayoutProgress: (data) => set({ layoutProgress: data }),
      setDepGranularity: (g) => set({ depGranularity: g }),
      setShowCircularOnly: (show) => set({ showCircularOnly: show }),
      toggleSidebarCollapse: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      setEdgeStyleConfig: (patch) => set((s) => ({ edgeStyleConfig: { ...s.edgeStyleConfig, ...patch } })),
      setPhysicsConfig: (patch) => set((s) => ({ physicsConfig: { ...s.physicsConfig, ...patch } })),
      setCameraState: (patch) => set((s) => ({ cameraState: { ...s.cameraState, ...patch } })),
    }),
    { name: "graph-ui-store" },
  ),
);
