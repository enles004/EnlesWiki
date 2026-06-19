import { useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { useRepoStore } from "@/stores/repo-store";
import { useRepositories } from "@/hooks/use-repositories";
import { useGraphData, useGraphCircular } from "@/hooks/use-graph-page";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { GraphViewMode } from "@/types/graph.types";
import { GraphSidebar } from "./graph-sidebar";
import { GraphCanvas } from "./graph-canvas";
import { GraphBottomBar } from "./graph-bottom-bar";
import { GraphRightPanel } from "./graph-right-panel";
import { GraphContextMenu } from "./context-menu";
import { ExplorerBreadcrumbs } from "./explorer-breadcrumbs";
import { PanelLeftClose, PanelLeft } from "lucide-react";

interface GraphPageProps {
  repoName: string;
}

export default function GraphPage({ repoName }: GraphPageProps) {
  const searchParams = useSearchParams();
  const { setSelectedRepo } = useRepoStore();
  const { data: repos } = useRepositories();
  const repo = repos?.find(
    (r) => r.id === repoName || r.name === decodeURIComponent(repoName),
  );

  const setGraphData = useGraphPageStore((s) => s.setGraphData);
  const setCircularNodeIds = useGraphPageStore((s) => s.setCircularNodeIds);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const setActiveView = useGraphPageStore((s) => s.setActiveView);
  const activeView = useGraphPageStore((s) => s.activeView);
  const reset = useGraphPageStore((s) => s.reset);

  const sidebarOpen = useGraphUIStore((s) => s.sidebarOpen);
  const toggleSidebar = useGraphUIStore((s) => s.toggleSidebar);
  const openRightPanel = useGraphUIStore((s) => s.openRightPanel);

  const { data: graphData, isLoading } = useGraphData(repo?.id ?? null);
  const { data: circularData } = useGraphCircular(repo?.id ?? null);

  useEffect(() => {
    if (repo) {
      setSelectedRepo(repo);
    }
  }, [repo, setSelectedRepo]);

  useEffect(() => {
    if (graphData) {
      setGraphData(graphData);
    }
  }, [graphData, setGraphData]);

  useEffect(() => {
    if (!circularData) {
      setCircularNodeIds(new Set());
      return;
    }
    const ids = new Set<string>();
    for (const cycle of circularData.cycles ?? []) {
      for (const id of cycle.cycle) ids.add(id);
    }
    setCircularNodeIds(ids);
  }, [circularData, setCircularNodeIds]);

  useEffect(() => {
    const nodeParam = searchParams.get("node");
    const viewParam = searchParams.get("view");
    if (nodeParam) {
      selectNode(nodeParam);
      openRightPanel("detail");
    }
    if (viewParam) {
      setActiveView(viewParam as GraphViewMode);
    }
  }, [searchParams, selectNode, setActiveView, openRightPanel]);

  useEffect(() => {
    return () => {
      reset();
    };
  }, [reset]);

  return (
    <div className="w-full h-full p-3">
      <div
        className="graph-feature flex flex-col w-full h-full rounded-2xl shadow-2xl overflow-hidden"
        style={{
          background: "var(--background)",
          fontFamily: '"Recursive", system-ui, sans-serif',
        }}
      >
        {/* Top masthead strip */}
        <div
          className="flex items-center justify-between h-10 px-4 border-b shrink-0 z-30"
          style={{
            background: "var(--muted)",
            borderColor: "var(--border)",
            backdropFilter: "blur(6px)",
            WebkitBackdropFilter: "blur(6px)",
            fontFamily: '"Recursive", ui-monospace, monospace',
            fontVariationSettings: '"MONO" 1, "CASL" 0, "wght" 500',
            fontSize: 10,
            letterSpacing: "0.18em",
            color: "color-mix(in oklab, var(--foreground) 42%, transparent)",
          }}
        >
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleSidebar}
              className="inline-flex items-center justify-center w-7 h-7 rounded-[var(--radius)] border transition-colors cursor-pointer hover:bg-[color-mix(in_oklab,var(--foreground)_8%,transparent)]"
              style={{ borderColor: "var(--border)", color: "var(--foreground)" }}
              title={sidebarOpen ? "Hide sidebar" : "Show sidebar"}
            >
              {sidebarOpen ? <PanelLeftClose size={14} /> : <PanelLeft size={14} />}
            </button>
            <span className="uppercase">§ Graph</span>
            <span style={{ color: "var(--foreground)" }} className="uppercase tracking-[0.16em]">
              {repoName}
            </span>
          </div>
          <div className="hidden md:flex items-center gap-3 uppercase">
            <span>{activeView} view</span>
            {graphData && (
              <>
                <span className="opacity-50">·</span>
                <span className="tabular-nums" style={{ color: "var(--foreground)" }}>
                  {graphData.stats?.total_nodes ?? graphData.nodes?.length ?? 0}
                </span>
                <span className="opacity-50">nodes</span>
                <span className="opacity-50">·</span>
                <span className="tabular-nums" style={{ color: "var(--foreground)" }}>
                  {graphData.stats?.total_edges ?? graphData.edges?.length ?? 0}
                </span>
                <span className="opacity-50">edges</span>
              </>
            )}
          </div>
        </div>

        {/* Canvas area */}
        <div className="flex-1 relative min-h-0">
          <div className="absolute inset-0">
            <GraphCanvas />
          </div>

          {/* Floating Left Sidebar */}
          <AnimatePresence>
            {sidebarOpen && (
              <motion.div
                initial={{ x: -260, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={{ x: -260, opacity: 0 }}
                transition={{ type: "spring", damping: 25, stiffness: 200 }}
                className="absolute left-4 top-4 bottom-4 w-64 z-20 flex flex-col rounded-[var(--radius)] overflow-hidden graph-glass-panel"
              >
                <div className="flex-1 overflow-y-auto">
                  <GraphSidebar isLoading={isLoading} />
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Overlay breadcrumbs */}
          {activeView === "explorer" && (
            <div className="absolute top-4 left-1/2 -translate-x-1/2 z-20">
              <ExplorerBreadcrumbs />
            </div>
          )}

          {/* Floating Center Control Dock */}
          <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-20">
            <GraphBottomBar />
          </div>

          {/* Floating Right Inspector Panel */}
          <div className="absolute right-4 top-4 bottom-4 z-20 pointer-events-none">
            <div className="pointer-events-auto h-full">
              <GraphRightPanel repoName={repoName} />
            </div>
          </div>

          {/* Context Menu */}
          <GraphContextMenu repoName={repoName} onAskAI={() => {}} />
        </div>
      </div>
    </div>
  );
}
