import { create } from "zustand";
import { devtools as zustandDevtools } from "zustand/middleware";
import type { Tier } from "@/lib/graph-3d/types";
import { ALL_EDGE_TYPES, type GraphData, type GraphStats, type GraphViewMode } from "@/types/graph.types";

interface GraphPageState {
  graphData: GraphData | null;
  stats: GraphStats | null;
  selectedNodeId: string | null;
  hoveredNodeId: string | null;
  pinnedNodeIds: Set<string>;
  tierMap: Map<string, Tier>;
  importanceMap: Map<string, number>;
  communityMap: Map<string, number>;
  circularNodeIds: Set<string>;
  hierarchyCollapsed: Set<string>;
  nodeTypeFilter: Set<string>;
  visibleEdgeTypes: string[];
  searchQuery: string;
  highlightedNodeIds: Set<string>;
  activeView: GraphViewMode;
  explorerState: {
    rootNodeId: string | null;
    expandedNodeIds: Set<string>;
    depth: number;
    history: string[];
  };

  setGraphData: (data: GraphData | null) => void;
  setStats: (stats: GraphStats | null) => void;
  selectNode: (id: string | null) => void;
  hoverNode: (id: string | null) => void;
  addPinnedNode: (id: string) => void;
  removePinnedNode: (id: string) => void;
  clearPins: () => void;
  setTierMap: (map: Map<string, Tier>) => void;
  setImportanceMap: (map: Map<string, number>) => void;
  setCommunityMap: (map: Map<string, number>) => void;
  setCircularNodeIds: (ids: Set<string>) => void;
  toggleHierarchyCollapse: (id: string) => void;
  clearHierarchyCollapse: () => void;
  toggleTypeFilter: (type: string) => void;
  setVisibleEdgeTypes: (types: string[]) => void;
  setSearchQuery: (query: string) => void;
  setActiveView: (view: GraphViewMode) => void;
  highlightPath: (nodeIds: string[]) => void;
  clearHighlights: () => void;
  expandNode: (id: string) => void;
  collapseNode: (id: string) => void;
  setExplorerRoot: (id: string | null) => void;
  setExplorerDepth: (depth: number) => void;
  pushExplorerHistory: (id: string) => void;
  reset: () => void;
}

const initialState = {
  graphData: null as GraphData | null,
  stats: null as GraphStats | null,
  selectedNodeId: null as string | null,
  hoveredNodeId: null as string | null,
  pinnedNodeIds: new Set<string>(),
  tierMap: new Map<string, Tier>(),
  importanceMap: new Map<string, number>(),
  communityMap: new Map<string, number>(),
  circularNodeIds: new Set<string>(),
  hierarchyCollapsed: new Set<string>(),
  nodeTypeFilter: new Set<string>(),
  visibleEdgeTypes: [...ALL_EDGE_TYPES] as string[],
  searchQuery: "",
  highlightedNodeIds: new Set<string>(),
  activeView: "force" as GraphViewMode,
  explorerState: {
    rootNodeId: null as string | null,
    expandedNodeIds: new Set<string>(),
    depth: 2,
    history: [] as string[],
  },
};

export const useGraphPageStore = create<GraphPageState>()(
  zustandDevtools(
    (set) => ({
      ...initialState,
      setGraphData: (data) => set({ graphData: data }),
      setStats: (stats) => set({ stats }),
      selectNode: (id) => set({ selectedNodeId: id }),
      hoverNode: (id) => set({ hoveredNodeId: id }),
      addPinnedNode: (id) =>
        set((s) => ({ pinnedNodeIds: new Set([...s.pinnedNodeIds, id]) })),
      removePinnedNode: (id) =>
        set((s) => {
          const next = new Set(s.pinnedNodeIds);
          next.delete(id);
          return { pinnedNodeIds: next };
        }),
      clearPins: () => set({ pinnedNodeIds: new Set() }),
      setTierMap: (tierMap) => set({ tierMap }),
      setImportanceMap: (importanceMap) => set({ importanceMap }),
      setCommunityMap: (communityMap) => set({ communityMap }),
      setCircularNodeIds: (circularNodeIds) => set({ circularNodeIds }),
      toggleHierarchyCollapse: (id) =>
        set((s) => {
          const next = new Set(s.hierarchyCollapsed);
          if (next.has(id)) {
            next.delete(id);
          } else {
            next.add(id);
          }
          return { hierarchyCollapsed: next };
        }),
      clearHierarchyCollapse: () => set({ hierarchyCollapsed: new Set() }),
      toggleTypeFilter: (type) =>
        set((s) => {
          const next = new Set(s.nodeTypeFilter);
          next.has(type) ? next.delete(type) : next.add(type);
          return { nodeTypeFilter: next };
        }),
      setVisibleEdgeTypes: (types) => set({ visibleEdgeTypes: types }),
      setSearchQuery: (query) => set({ searchQuery: query }),
      setActiveView: (view) => set({ activeView: view }),
      highlightPath: (ids) => set({ highlightedNodeIds: new Set(ids) }),
      clearHighlights: () => set({ highlightedNodeIds: new Set() }),
      expandNode: (id) =>
        set((s) => ({
          explorerState: {
            ...s.explorerState,
            expandedNodeIds: new Set([...s.explorerState.expandedNodeIds, id]),
          },
        })),
      collapseNode: (id) =>
        set((s) => {
          const next = new Set(s.explorerState.expandedNodeIds);
          next.delete(id);
          return { explorerState: { ...s.explorerState, expandedNodeIds: next } };
        }),
      setExplorerRoot: (id) =>
        set((s) => ({ explorerState: { ...s.explorerState, rootNodeId: id } })),
      setExplorerDepth: (depth) =>
        set((s) => ({ explorerState: { ...s.explorerState, depth } })),
      pushExplorerHistory: (id) =>
        set((s) => ({
          explorerState: {
            ...s.explorerState,
            history: [...s.explorerState.history, id],
          },
        })),
      reset: () => set(initialState),
    }),
    { name: "GraphPageStore" },
  ),
);
