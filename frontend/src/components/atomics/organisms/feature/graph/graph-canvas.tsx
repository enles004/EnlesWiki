"use client";

import { useEffect, useMemo, useRef, useState, type ComponentType } from "react";
import dynamic from "next/dynamic";
import {
  DirectionalLight,
  HemisphereLight,
  Mesh as ThreeMesh,
  Object3D as ThreeObject3D,
  Vector3,
} from "three";
import { AnimatePresence, motion } from "framer-motion";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { useGraph3DScene } from "@/hooks/use-graph-3d-scene";
import { useGraphStrategy } from "@/hooks/use-graph-strategy";
import { useGraphInteraction } from "@/hooks/use-graph-interaction";
import { useGraphLOD } from "@/hooks/use-graph-lod";
import {
  applyNodeSelectionHighlight,
  createNodeRenderer,
  getRegisteredNodeMesh,
  SELECTION_SCALE,
  type NodeRendererContext,
} from "@/lib/graph-3d/renderers/node-renderer";
import {
  createSelectionOrbital,
  type SelectionOrbital,
} from "@/lib/graph-3d/effects/selection-orbital";
import { createGalaxyDisc, createNebula, createStarfield } from "@/lib/graph-3d/effects/galaxy-background";
import type { Tier, Node3D } from "@/lib/graph-3d/types";
import { computeEdgeWeights } from "@/lib/graph-3d/edge-weight";
import {
  applyEdgeFocusState,
  createCurvedLinkRenderer,
  setEdgeFocusNode,
  type CurvedLinkContext,
} from "@/lib/graph-3d/renderers/curved-link-renderer";
import { projectNode } from "@/lib/graph-3d/scene-projector";
import { NodeTooltip } from "./node-tooltip";

// Dynamic import with ssr:false is required — Three.js cannot run server-side.
// Prop types from the dynamic module are erased, so we cast to a permissive type.
// Phase 2 will narrow this cast once type augmentation is added.
const ForceGraph3D = dynamic(() => import("react-force-graph-3d"), {
  ssr: false,
  loading: () => <div className="text-text-secondary text-sm p-8">Loading 3D engine...</div>,
}) as ComponentType<Record<string, unknown>>;

export function GraphCanvas() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });

  const tierMap = useGraphPageStore((s) => s.tierMap);
  const selectedNodeId = useGraphPageStore((s) => s.selectedNodeId);
  const hoveredNodeId = useGraphPageStore((s) => s.hoveredNodeId);
  const tooltipState = useGraphUIStore((s) => s.tooltipState);
  const showTooltip = useGraphUIStore((s) => s.showTooltip);

  const graphData = useGraphPageStore((s) => s.graphData);
  const importanceMap = useGraphPageStore((s) => s.importanceMap);
  const circularNodeIds = useGraphPageStore((s) => s.circularNodeIds);
  const edgeStyleConfig = useGraphUIStore((s) => s.edgeStyleConfig);

  const activeView = useGraphPageStore((s) => s.activeView);
  const [transitioning, setTransitioning] = useState(false);
  const prevView = useRef(activeView);
  useEffect(() => {
    if (prevView.current !== activeView) {
      setTransitioning(true);
      const t = setTimeout(() => setTransitioning(false), 360);
      prevView.current = activeView;
      return () => clearTimeout(t);
    }
  }, [activeView]);

  const { fgRef } = useGraph3DScene();
  const { graphData3D } = useGraphStrategy({ fgRef });
  const lod = useGraphLOD({ fgRef, links: graphData3D.links });
  const interaction = useGraphInteraction();

  // Always-current focus node — written during render so effects read the
  // latest value without adding hover/selection to the refresh deps.
  const focusNodeRef = useRef<string | null>(null);
  focusNodeRef.current = hoveredNodeId ?? selectedNodeId;

  // Recompute weights when data or strategy output changes.
  const { weights, parallelIndices } = useMemo(() => {
    if (!graphData) return { weights: new Map(), parallelIndices: new Map() };
    return computeEdgeWeights(graphData, importanceMap, graphData3D.links);
  }, [graphData, importanceMap, graphData3D]);

  // Curved link renderer context (closure-stable ref).
  const linkCtxRef = useRef<CurvedLinkContext>({
    weights,
    parallelIndices,
    styleConfig: edgeStyleConfig,
    circularNodeIds,
    animatedEdgeKeys: lod.animatedEdgeKeys,
    showEdgeLabel: (link) => lod.showEdgeLabel(link, fgRef.current?.camera()?.position.length() ?? 600),
  });
  useEffect(() => {
    linkCtxRef.current = {
      weights,
      parallelIndices,
      styleConfig: edgeStyleConfig,
      circularNodeIds,
      animatedEdgeKeys: lod.animatedEdgeKeys,
      showEdgeLabel: (link) => lod.showEdgeLabel(link, fgRef.current?.camera()?.position.length() ?? 600),
      cameraDistance: fgRef.current?.camera()?.position.length() ?? 600,
    };
  }, [weights, parallelIndices, edgeStyleConfig, circularNodeIds, lod.animatedEdgeKeys, lod.showEdgeLabel, fgRef]);

  const linkRenderer = useRef(createCurvedLinkRenderer(linkCtxRef)).current;

  // ForceGraph3D builds link Three.js objects only once on data change.
  // Toggling edge-style config (weight / animation / labels) updates linkCtxRef,
  // but the already-built objects don't react. Trigger a refresh to rebuild them.
  // Set the focus node first so linkThreeObject applies correct opacity on rebuild.
  useEffect(() => {
    setEdgeFocusNode(focusNodeRef.current);
    const fg = fgRef.current as unknown as { refresh?: () => void } | undefined;
    fg?.refresh?.();
  }, [edgeStyleConfig, circularNodeIds, lod.animatedEdgeKeys, lod.showEdgeLabel, fgRef]);


  // Galaxy background — starfield + nebula clouds added once when the
  // ForceGraph3D scene becomes available. We keep refs so their slow
  // rotation + sprite breathing can be advanced each frame.
  const bgRef = useRef<{
    stars: ReturnType<typeof createStarfield>;
    nebula: ReturnType<typeof createNebula>;
    disc: ReturnType<typeof createGalaxyDisc>;
  } | null>(null);
  const [retryTick, setRetryTick] = useState(0);
  useEffect(() => {
    const fg = fgRef.current as unknown as { scene?: () => ThreeObject3D | undefined } | undefined;
    const scene = fg?.scene?.();
    if (!scene) {
      // Scene not ready yet (dynamic import may still be loading, or
      // ForceGraph3D hasn't mounted). Clear bgRef so we re-add once
      // the scene becomes available, then retry shortly.
      bgRef.current = null;
      const id = setTimeout(() => setRetryTick((t) => t + 1), 300);
      return () => clearTimeout(id);
    }
    if (bgRef.current) return;
    const stars = createStarfield();
    scene.add(stars);
    const nebula = createNebula();
    scene.add(nebula);
    const disc = createGalaxyDisc();
    scene.add(disc);

    // Extra lighting for depth — hemisphere gives natural sky/ground
    // color variation, rim light adds dramatic angle-based shading.
    const hemi = new HemisphereLight(0x6688cc, 0x443322, 0.35);
    scene.add(hemi);
    const rim = new DirectionalLight(0x4488ff, 0.3);
    rim.position.set(-1, 0.3, -0.5);
    scene.add(rim);
    const warm = new DirectionalLight(0xff8844, 0.2);
    warm.position.set(1, -0.3, 0.5);
    scene.add(warm);

    bgRef.current = { stars, nebula, disc };
  }, [fgRef, graphData3D, size, retryTick]);

  // Camera control commands dispatched via global event bus (graph:cmd).
  useEffect(() => {
    function handle(e: Event) {
      const cmd = (e as CustomEvent<string>).detail;
      const fg = fgRef.current;
      if (!fg) return;
      const camera = fg.camera();
      if (cmd === "zoom-in") {
        fg.cameraPosition(
          { x: camera.position.x * 0.8, y: camera.position.y * 0.8, z: camera.position.z * 0.8 },
          undefined as never,
          300,
        );
      } else if (cmd === "zoom-out") {
        fg.cameraPosition(
          { x: camera.position.x * 1.25, y: camera.position.y * 1.25, z: camera.position.z * 1.25 },
          undefined as never,
          300,
        );
      } else if (cmd === "fit-all") {
        fg.zoomToFit(800, 80);
      } else if (cmd === "center-selected") {
        // graphData3D.nodes carry live x/y/z from the force simulation;
        // raw graphData nodes do not have positions set.
        const node = graphData3D.nodes.find((n) => n.id === selectedNodeId) as
          | { x?: number; y?: number; z?: number }
          | undefined;
        if (node?.x !== undefined && node.y !== undefined && node.z !== undefined) {
          const nodeDist = Math.hypot(node.x, node.y, node.z) || 1;
          const camera = fg.camera();
          const currentDist = camera.position.length() || 600;
          const ratio = currentDist / nodeDist;
          fg.cameraPosition(
            { x: node.x * ratio, y: node.y * ratio, z: node.z * ratio },
            { x: node.x, y: node.y, z: node.z },
            600,
          );
        }
      } else if (cmd === "reset-rotation") {
        // Reset camera
        fg.cameraPosition({ x: 0, y: 0, z: 600 }, { x: 0, y: 0, z: 0 }, 600);
        // Clear all pinned positions and reheat so nodes settle naturally
        for (const node of graphData3D.nodes) {
          delete (node as Node3D).fx;
          delete (node as Node3D).fy;
          delete (node as Node3D).fz;
        }
        fg.d3ReheatSimulation();
        const fgAnyReset = fg as unknown as { d3AlphaTarget?: (t: number) => void };
        fgAnyReset.d3AlphaTarget?.(0.5);
        setTimeout(() => fgAnyReset.d3AlphaTarget?.(0.012), 2000);
      } else if (cmd === "reheat") {
        // Reheat simulation after unpinning a node so it can move freely.
        fg.d3ReheatSimulation();
        const fgAny = fg as unknown as { d3AlphaTarget?: (t: number) => void };
        fgAny.d3AlphaTarget?.(0.3);
        setTimeout(() => fgAny.d3AlphaTarget?.(0.012), 1500);
      }
    }
    window.addEventListener("graph:cmd", handle);
    return () => window.removeEventListener("graph:cmd", handle);
  }, [fgRef, graphData3D, selectedNodeId]);

  // Advance shader time per frame for the edge pulse, AND drive the
  // selection orbital effect (sync its position to the selected mesh
  // and advance the particle angles).
  useEffect(() => {
    let raf = 0;
    let last = performance.now();
    const tick = () => {
      const now = performance.now();
      const delta = (now - last) / 1000;
      last = now;
      linkRenderer.advanceTime(delta);
      // Keep camera distance current so label scaling stays live
      linkCtxRef.current.cameraDistance = fgRef.current?.camera()?.position.length() ?? 600;

      const sel = selectionEffectRef.current;
      if (sel) {
        // Position is managed by mesh parentage — just advance animation.
        sel.effect.update(delta);
      }

      // Advance the background (starfield drift + nebula breathing + disc rotation).
      const bg = bgRef.current;
      if (bg) {
        bg.stars.update(delta);
        bg.nebula.update(delta);
        bg.disc.update(delta);
      }

      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [linkRenderer]);

  // Renderer context lives in a ref so the renderer closure stays stable.
  const rendererCtxRef = useRef<NodeRendererContext>({
    tierMap,
    selectedId: selectedNodeId,
    hoveredId: hoveredNodeId,
    circularNodeIds,
    nodeScale: edgeStyleConfig.nodeScale ?? 1.0,
  });
  useEffect(() => {
    rendererCtxRef.current = {
      tierMap,
      selectedId: selectedNodeId,
      hoveredId: hoveredNodeId,
      circularNodeIds,
      nodeScale: edgeStyleConfig.nodeScale ?? 1.0,
    };
  }, [tierMap, selectedNodeId, hoveredNodeId, circularNodeIds, edgeStyleConfig.nodeScale]);

  const nodeThreeObject = useRef(createNodeRenderer(rendererCtxRef)).current;

  // Selection highlight — cyan emissive + 1.45x scale on the selected mesh,
  // restore previous selection, plus mount/unmount a supernova orbital
  // effect that follows the selected node every frame.
  const prevSelectedRef = useRef<string | null>(null);
  const selectionEffectRef = useRef<{
    effect: SelectionOrbital;
    targetMesh: ThreeMesh;
  } | null>(null);

  useEffect(() => {
    const fg = fgRef.current as unknown as { scene?: () => ThreeObject3D | undefined } | undefined;
    const scene = fg?.scene?.();

    if (scene) {
      applyNodeSelectionHighlight(scene, prevSelectedRef.current, selectedNodeId);
      // Dim non-connected edges; brighten the focused node's neighborhood.
      applyEdgeFocusState(scene, hoveredNodeId ?? selectedNodeId);
    }

    // Tear down the previous orbital effect.
    if (selectionEffectRef.current) {
      selectionEffectRef.current.effect.group.removeFromParent();
      selectionEffectRef.current.effect.dispose();
      selectionEffectRef.current = null;
    }

    // Mount effect as a child of the node mesh so it follows drag automatically.
    // The mesh is scaled SELECTION_SCALE× by applyNodeSelectionHighlight, so we
    // counteract that here so the halo renders at its designed world-space size.
    if (selectedNodeId) {
      const mesh = getRegisteredNodeMesh(selectedNodeId) ?? null;
      if (mesh) {
        const tier = (mesh.userData?.tier ?? "leaf") as Tier;
        const effect = createSelectionOrbital(tier);
        effect.group.scale.setScalar(1 / SELECTION_SCALE);
        mesh.add(effect.group);
        selectionEffectRef.current = { effect, targetMesh: mesh };
      }
    }

    prevSelectedRef.current = selectedNodeId;
  }, [selectedNodeId, fgRef]);

  // Edge focus state — re-apply on hover changes too (selection effect above
  // handles selection-driven updates, this catches hover-only transitions).
  useEffect(() => {
    const fg = fgRef.current as unknown as { scene?: () => ThreeObject3D | undefined } | undefined;
    const scene = fg?.scene?.();
    if (scene) {
      applyEdgeFocusState(scene, hoveredNodeId ?? selectedNodeId);
    }
  }, [hoveredNodeId, selectedNodeId, fgRef]);

  // Clean up the orbital effect on unmount so disposed materials don't leak.
  useEffect(() => {
    return () => {
      if (selectionEffectRef.current) {
        selectionEffectRef.current.effect.group.removeFromParent();
        selectionEffectRef.current.effect.dispose();
        selectionEffectRef.current = null;
      }
    };
  }, []);

  // Size observer.
  useEffect(() => {
    if (!containerRef.current) return;
    const el = containerRef.current;
    const ro = new ResizeObserver(() => {
      setSize({ width: el.clientWidth, height: el.clientHeight });
    });
    ro.observe(el);
    setSize({ width: el.clientWidth, height: el.clientHeight });
    return () => ro.disconnect();
  }, []);

  // Hovered tooltip — track via RAF so position stays glued to the node
  // while the camera moves or the simulation jitters the node. Tooltip is
  // rendered with position:fixed in viewport space, so we add the canvas
  // bounding-rect offset and clamp inside the canvas to stop the bubble
  // from drifting onto the sidebars.
  useEffect(() => {
    if (!hoveredNodeId || graphData3D.nodes.length === 0) return;
    const node = graphData3D.nodes.find((n) => n.id === hoveredNodeId);
    if (!node) return;

    const TOOLTIP_W = 260;
    const TOOLTIP_H = 96;

    let raf = 0;
    const update = () => {
      const fg = fgRef.current;
      const container = containerRef.current;
      if (!fg || !container) {
        raf = requestAnimationFrame(update);
        return;
      }
      const camera = fg.camera();
      const point = projectNode(node, { camera, width: size.width, height: size.height }, Vector3);
      if (point.visible) {
        const rect = container.getBoundingClientRect();
        const desiredX = rect.left + point.x + 16;
        const desiredY = rect.top + point.y + 16;
        // Clamp inside the canvas bounds so the tooltip never leaks past
        // the sidebars / right panel.
        const maxX = rect.right - TOOLTIP_W - 8;
        const maxY = rect.bottom - TOOLTIP_H - 8;
        const x = Math.min(Math.max(rect.left + 8, desiredX), Math.max(rect.left + 8, maxX));
        const y = Math.min(Math.max(rect.top + 8, desiredY), Math.max(rect.top + 8, maxY));
        showTooltip({ nodeId: hoveredNodeId, edgeKey: null, x, y });
      }
      raf = requestAnimationFrame(update);
    };
    update();
    return () => cancelAnimationFrame(raf);
  }, [hoveredNodeId, fgRef, graphData3D, size, showTooltip]);

  // Listen for graph:focus-node — click (gentle pan) and double-click
  // (aggressive zoom) in Galaxy/Flow dispatch this with { id, zoom }.
  useEffect(() => {
    function handleFocus(e: Event) {
      const detail = (e as CustomEvent<{ id: string; zoom: boolean } | string>).detail;
      const nodeId = typeof detail === "string" ? detail : detail.id;
      const zoom = typeof detail === "string" ? true : detail.zoom;
      const fg = fgRef.current;
      if (!fg) return;
      const node = graphData3D.nodes.find((n) => n.id === nodeId) as
        | { x?: number; y?: number; z?: number }
        | undefined;
      if (!node || node.x === undefined || node.y === undefined || node.z === undefined) return;
      const camera = fg.camera();
      const currentDist = camera.position.length() || 600;
      const nodeDist = Math.hypot(node.x, node.y, node.z) || 1;
      // zoom=false: keep camera at the same distance from origin, rotate to face node.
      //   ratio = currentDist / nodeDist  →  |camera| = currentDist  (no drift).
      // zoom=true: pull camera to 120 units behind the node.
      //   ratio = (120 + nodeDist) / nodeDist  →  camera is 120u past node.
      const ratio = zoom ? (120 + nodeDist) / nodeDist : currentDist / nodeDist;
      fg.cameraPosition(
        { x: node.x * ratio, y: node.y * ratio, z: node.z * ratio },
        { x: node.x, y: node.y, z: node.z },
        600,
      );
    }
    window.addEventListener("graph:focus-node", handleFocus);
    return () => window.removeEventListener("graph:focus-node", handleFocus);
  }, [fgRef, graphData3D]);

  return (
    <div ref={containerRef} className="relative w-full h-full bg-[#06060a]">
      {graphData3D.nodes.length > 0 && size.width > 0 && (
        <ForceGraph3D
          ref={fgRef}
          graphData={graphData3D}
          width={size.width}
          height={size.height}
          backgroundColor="#06060a"
          nodeId="id"
          nodeLabel=""
          nodeThreeObject={nodeThreeObject}
          nodeThreeObjectExtend={false}
          linkThreeObject={linkRenderer.linkThreeObject as never}
          linkPositionUpdate={linkRenderer.linkPositionUpdate as never}
          linkThreeObjectExtend={false}
          showNavInfo={false}
          cooldownTicks={200}
          d3AlphaDecay={0.02}
          d3VelocityDecay={0.4}
          enableNodeDrag
          onNodeClick={interaction.onNodeClick}
          onNodeRightClick={interaction.onNodeRightClick}
          onNodeHover={interaction.onNodeHover}
          onNodeDrag={(node: never) => {
            const fg = fgRef.current as unknown as { d3AlphaTarget?: (t: number) => void };
            fg?.d3AlphaTarget?.(0.3);

            // Temporarily unpin nodes connected to the dragged node so
            // link forces can pull them — pinned nodes ignore physics otherwise.
            const dragged = node as Node3D;
            for (const link of graphData3D.links) {
              // After ForceGraph3D resolves links, source/target are actual node objects
              const neighbor = (link.source as Node3D).id === dragged.id
                ? (link.target as Node3D)
                : (link.target as Node3D).id === dragged.id
                  ? (link.source as Node3D)
                  : null;
              if (!neighbor) continue;
              if (neighbor.fx !== undefined) {
                (neighbor as any).__wasPinned = true;
                delete neighbor.fx;
                delete neighbor.fy;
                delete neighbor.fz;
              }
            }
          }}
          onNodeDragEnd={(node: never) => {
            interaction.onNodeDragEnd(node);
            const fg = fgRef.current as unknown as { d3AlphaTarget?: (t: number) => void };
            fg?.d3AlphaTarget?.(0.012);

            // Re-pin connected nodes that were temporarily released, at their new position.
            const dragged2 = node as Node3D;
            for (const link of graphData3D.links) {
              const neighbor = (link.source as Node3D).id === dragged2.id
                ? (link.target as Node3D)
                : (link.target as Node3D).id === dragged2.id
                  ? (link.source as Node3D)
                  : null;
              if (!neighbor || !(neighbor as any).__wasPinned) continue;
              neighbor.fx = neighbor.x;
              neighbor.fy = neighbor.y;
              neighbor.fz = neighbor.z;
              delete (neighbor as any).__wasPinned;
            }
          }}
          onBackgroundClick={interaction.onBackgroundClick}
          onBackgroundRightClick={interaction.onBackgroundRightClick}
        />
      )}
      <AnimatePresence>
        {transitioning && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 0.6 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            className="absolute inset-0 bg-[#06060a] pointer-events-none z-10"
          />
        )}
      </AnimatePresence>
      {tooltipState?.nodeId && <NodeTooltip />}
    </div>
  );
}
