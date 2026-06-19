import {
  BufferAttribute,
  BufferGeometry,
  Color,
  ConeGeometry,
  Group,
  Line,
  Mesh,
  MeshBasicMaterial,
  Quaternion,
  Vector3,
  type Object3D,
  type ShaderMaterial,
} from "three";

import { getEdgeMaterial, advanceEdgeMaterialTime, EDGE_PALETTE, EDGE_COLOR_FALLBACK } from "../materials/edge-pulse-material";
import { createEdgeLabelSprite, LABEL_REFERENCE_DIST, LABEL_BASE_W, LABEL_BASE_H } from "./edge-label-sprite";
import { weightToVisual } from "../edge-weight";
import type { Link3D, Node3D } from "../types";
import { makeLink3DKey } from "../lod-manager";

const SEGMENTS = 12; // points along the bezier — more = smoother curves

// Edges fade to this fraction of their base opacity when no node is focused
// (or when not connecting to the focused node). Reduces visual clutter so the
// graph isn't a wall of thin lines — relationships only "light up" on hover/select.
const EDGE_DIM_OPACITY = 0.28;
const EDGE_FOCUSED_OPACITY = 1.0;
const EDGE_FAR_OPACITY = 0.06; // edges of non-focused nodes when something IS focused

// Shared cone geometry for arrow heads — points up the +Y axis (length 4, radius 1.6).
const ARROW_GEO = new ConeGeometry(1.4, 4.0, 8);
const ARROW_BASE_OPACITY = 0.75; // arrows brighter than lines so direction is always legible

// O(1) edge registry — avoids scene.traverse() on every focus change.
interface EdgeEntry {
  line: Line;
  arrow: Mesh;
  sprite?: Object3D & { material?: { opacity: number } };
  baseOpacity: number;
  sourceId: string;
  targetId: string;
}
const _edgeRegistry = new Map<string, EdgeEntry>();
// Secondary index: nodeId → connected edge keys (for fast focused-edge lookup).
const _nodeEdgeIndex = new Map<string, Set<string>>();

// Current focus node — set by the host before fg.refresh() so newly-built
// edges start at the correct opacity instead of the dim default.
let _focusNodeId: string | null = null;

export function setEdgeFocusNode(nodeId: string | null): void {
  _focusNodeId = nodeId;
}

export function clearEdgeRegistry(): void {
  _edgeRegistry.clear();
  _nodeEdgeIndex.clear();
}
const ARROW_UP = new Vector3(0, 1, 0);
const _arrowDir = new Vector3();
const _arrowQuat = new Quaternion();

export interface CurvedLinkContext {
  /** Map per-link weight (set by edge-weight.ts). */
  weights: Map<Link3D, number>;
  /** Map per-link parallel-index for fan-out (set by edge-weight.ts). */
  parallelIndices: Map<Link3D, number>;
  /** Edge style config from UI store. */
  styleConfig: {
    weightEnabled: boolean;
    animationEnabled: boolean;
    labelMode: "all" | "auto" | "off";
    edgeOpacity?: number;
    nodeScale?: number;
  };
  /** Node IDs that are part of a circular dep (Flow view); edges between them get red override. */
  circularNodeIds: Set<string>;
  /** Set of edge keys (from LOD manager) that should have animation enabled. */
  animatedEdgeKeys: Set<string>;
  /** Predicate: should this edge label be visible (for "auto" labelMode)? */
  showEdgeLabel: (link: Link3D) => boolean;
  /** Current camera distance from origin — used to scale labels. */
  cameraDistance?: number;
}

export interface CurvedLinkRenderer {
  /** Pass to ForceGraph3D's `linkThreeObject` prop. */
  linkThreeObject: (link: Link3D) => Group;
  /** Pass to ForceGraph3D's `linkPositionUpdate` prop. Returns true (we handle positioning). */
  linkPositionUpdate: (
    object: Group,
    coords: { start: Vector3 | { x: number; y: number; z: number }; end: Vector3 | { x: number; y: number; z: number } },
    link: Link3D,
  ) => boolean;
  /** Call this hook to advance shader time uniforms (e.g., from a per-frame effect). */
  advanceTime: (deltaSeconds: number) => void;
}

// Light text colors per edge type so labels remain readable on dark pill background.
const EDGE_PALETTE_TEXT: Record<string, string> = {
  EXTENDS: "#fecaca",
  IMPLEMENTS: "#fbcfe8",
  CALLS: "#ddd6fe",
  IMPORTS: "#bfdbfe",
  DEFINES: "#cffafe",
  CONTAINS: "#bbf7d0",
};

function isLinkCircular(link: Link3D, circularIds: Set<string>): boolean {
  const src = typeof link.source === "string" ? link.source : (link.source as Node3D).id;
  const tgt = typeof link.target === "string" ? link.target : (link.target as Node3D).id;
  return circularIds.has(src) && circularIds.has(tgt);
}

export function createCurvedLinkRenderer(ctxRef: { current: CurvedLinkContext }): CurvedLinkRenderer {
  function linkThreeObject(link: Link3D): Group {
    const group = new Group();
    const isCircular = isLinkCircular(link, ctxRef.current.circularNodeIds);
    const edgeType = isCircular ? "CIRCULAR" : link.type;
    const key = makeLink3DKey(link);
    const animated = isCircular || ctxRef.current.animatedEdgeKeys.has(key);

    // Geometry: SEGMENTS+1 points along a curve; positions filled by linkPositionUpdate.
    const positions = new Float32Array((SEGMENTS + 1) * 3);
    const lineU = new Float32Array(SEGMENTS + 1);
    for (let i = 0; i <= SEGMENTS; i++) lineU[i] = i / SEGMENTS;

    const geometry = new BufferGeometry();
    geometry.setAttribute("position", new BufferAttribute(positions, 3));
    geometry.setAttribute("lineU", new BufferAttribute(lineU, 1));

    // Material: shared per edgeType; clone so we can per-instance override opacity.
    const baseMaterial = isCircular
      ? getEdgeMaterial("CIRCULAR", true)
      : getEdgeMaterial(edgeType, animated);
    const material = baseMaterial.clone();
    // Share the time uniform object BY REFERENCE so advanceEdgeMaterialTime()
    // on the cached base material propagates to every clone automatically.
    material.uniforms.time = baseMaterial.uniforms.time;

    // Weight controls opacity. Per-edge opacity stays independent (not shared).
    const weight = ctxRef.current.weights.get(link) ?? 1;
    const visual = ctxRef.current.styleConfig.weightEnabled
      ? weightToVisual(weight)
      : { thickness: 1, opacity: 0.92 };
    const globalOpacity = ctxRef.current.styleConfig.edgeOpacity ?? 1.0;
    material.uniforms.opacity.value = visual.opacity * EDGE_DIM_OPACITY * globalOpacity;

    const srcId = typeof link.source === "string" ? link.source : (link.source as Node3D).id;
    const tgtId = typeof link.target === "string" ? link.target : (link.target as Node3D).id;
    const line = new Line(geometry, material);
    line.frustumCulled = false;
    line.userData = { isEdgeLine: true, sourceId: srcId, targetId: tgtId, baseOpacity: visual.opacity };
    group.add(line);

    // Arrow head — cone at the target end, pointing along the curve tangent.
    const paletteEntry = isCircular
      ? { base: "#ef4444" }
      : (EDGE_PALETTE[edgeType] ?? EDGE_COLOR_FALLBACK);
    // Arrow uses higher opacity than the line so direction is always legible.
    const arrowMat = new MeshBasicMaterial({
      color: new Color(paletteEntry.base),
      transparent: true,
      opacity: ARROW_BASE_OPACITY * EDGE_DIM_OPACITY * 2.5, // brighter than the line in dim state
      depthWrite: false,
    });
    const arrow = new Mesh(ARROW_GEO, arrowMat);
    arrow.frustumCulled = false;
    arrow.userData = { isEdgeArrow: true, sourceId: srcId, targetId: tgtId, baseOpacity: ARROW_BASE_OPACITY };
    group.add(arrow);

    // Label sprite (placed by linkPositionUpdate)
    let labelSprite: (Object3D & { material?: { opacity: number } }) | undefined;
    if (ctxRef.current.styleConfig.labelMode !== "off") {
      const textColor = isCircular ? "#fecaca" : (EDGE_PALETTE_TEXT[edgeType] ?? "#e8e8f0");
      const sprite = createEdgeLabelSprite({
        text: edgeType,
        color: textColor,
      });
      const labelVisible =
        ctxRef.current.styleConfig.labelMode === "all" ||
        (ctxRef.current.styleConfig.labelMode === "auto" && ctxRef.current.showEdgeLabel(link));
      sprite.visible = labelVisible;
      sprite.userData = { isEdgeLabel: true, sourceId: srcId, targetId: tgtId };
      group.add(sprite);
      labelSprite = sprite as Object3D & { material?: { opacity: number } };
    }

    // Register for O(1) focus-state updates.
    _edgeRegistry.set(key, { line, arrow, sprite: labelSprite, baseOpacity: visual.opacity, sourceId: srcId, targetId: tgtId });
    for (const nid of [srcId, tgtId]) {
      let set = _nodeEdgeIndex.get(nid);
      if (!set) { set = new Set(); _nodeEdgeIndex.set(nid, set); }
      set.add(key);
    }

    // When a focus node is active (e.g. fg.refresh() called while a node is
    // selected), apply the correct opacity immediately so newly-built edges
    // don't flash at DIM_OPACITY before the next applyEdgeFocusState pass.
    if (_focusNodeId !== null) {
      const connectsFocused = srcId === _focusNodeId || tgtId === _focusNodeId;
      const mul = connectsFocused ? EDGE_FOCUSED_OPACITY : EDGE_FAR_OPACITY;
      const shaderMat = material as ShaderMaterial;
      if (shaderMat?.uniforms?.opacity) {
        shaderMat.uniforms.opacity.value = visual.opacity * mul;
      }
      arrowMat.opacity = ARROW_BASE_OPACITY * mul;
      if (labelSprite) {
        if (labelSprite.material) labelSprite.material.opacity = mul >= 0.5 ? 1 : 0;
        (labelSprite as Object3D).visible = connectsFocused;
      }
    }

    return group;
  }

  function linkPositionUpdate(
    group: Group,
    coords: { start: { x: number; y: number; z: number }; end: { x: number; y: number; z: number } },
    link: Link3D,
  ): boolean {
    // Children: [0]=line, [1]=arrow, [2]?=label sprite
    const line = group.children[0] as Line | undefined;
    const arrow = group.children[1] as Mesh | undefined;
    const sprite = group.children[2] as { position: Vector3 } | undefined;
    if (!line) return true;

    const start = coords.start;
    const end = coords.end;

    // Quadratic-bezier curve: midpoint offset perpendicular to (end-start) for fan-out.
    const parallelIdx = ctxRef.current.parallelIndices.get(link) ?? 0;
    const dx = end.x - start.x;
    const dy = end.y - start.y;
    const dz = end.z - start.z;
    const dist = Math.hypot(dx, dy, dz) || 1;

    // Perpendicular vector in 3D: cross (end-start) with up = (0,1,0).
    // tangent (dz, 0, -dx) is perpendicular to (dx, 0, dz) in the XZ plane.
    const px = -dz;
    const py = 0;
    const pz = dx;
    const pLen = Math.hypot(px, py, pz) || 1;
    const offsetMag = (dist * 0.15) * parallelIdx;
    const mx = (start.x + end.x) / 2 + (px / pLen) * offsetMag;
    const my = (start.y + end.y) / 2 + (py / pLen) * offsetMag;
    const mz = (start.z + end.z) / 2 + (pz / pLen) * offsetMag;

    const positionAttr = (line.geometry as BufferGeometry).attributes.position as BufferAttribute;
    const arr = positionAttr.array as Float32Array;
    for (let i = 0; i <= SEGMENTS; i++) {
      const t = i / SEGMENTS;
      // quadratic bezier B(t) = (1-t)^2 P0 + 2(1-t)t P1 + t^2 P2
      const omt = 1 - t;
      const omt2 = omt * omt;
      const t2 = t * t;
      const omtT2 = 2 * omt * t;
      arr[i * 3] = omt2 * start.x + omtT2 * mx + t2 * end.x;
      arr[i * 3 + 1] = omt2 * start.y + omtT2 * my + t2 * end.y;
      arr[i * 3 + 2] = omt2 * start.z + omtT2 * mz + t2 * end.z;
    }
    positionAttr.needsUpdate = true;

    if (sprite) {
      sprite.position.set(mx, my, mz);
      // Scale label with camera distance but dampen the effect so labels
      // stay readable when zoomed in. Power < 1 makes scaling sub-linear:
      // dist=100 → 0.52×, dist=300 → 0.82×, dist=500 → 1.0×, dist=1000 → 1.35×
      const camDist = ctxRef.current.cameraDistance ?? LABEL_REFERENCE_DIST;
      const ratio = Math.pow(camDist / LABEL_REFERENCE_DIST, 0.35);
      const spriteObj = sprite as unknown as { scale: { set: (x: number, y: number, z: number) => void } };
      spriteObj.scale?.set(LABEL_BASE_W * ratio, LABEL_BASE_H * ratio, 1);
    }

    if (arrow) {
      // Place the arrow head at t=0.9 along the curve and orient along the
      // tangent from t=0.85 → t=0.95 so it points from source toward target.
      const tA = 0.85;
      const tB = 0.95;
      const omtA = 1 - tA;
      const omtB = 1 - tB;
      const aX = omtA * omtA * start.x + 2 * omtA * tA * mx + tA * tA * end.x;
      const aY = omtA * omtA * start.y + 2 * omtA * tA * my + tA * tA * end.y;
      const aZ = omtA * omtA * start.z + 2 * omtA * tA * mz + tA * tA * end.z;
      const bX = omtB * omtB * start.x + 2 * omtB * tB * mx + tB * tB * end.x;
      const bY = omtB * omtB * start.y + 2 * omtB * tB * my + tB * tB * end.y;
      const bZ = omtB * omtB * start.z + 2 * omtB * tB * mz + tB * tB * end.z;
      arrow.position.set((aX + bX) / 2, (aY + bY) / 2, (aZ + bZ) / 2);
      _arrowDir.set(bX - aX, bY - aY, bZ - aZ);
      const dirLen = _arrowDir.length();
      if (dirLen > 1e-4) {
        _arrowDir.divideScalar(dirLen);
        _arrowQuat.setFromUnitVectors(ARROW_UP, _arrowDir);
        arrow.quaternion.copy(_arrowQuat);
      }
    }

    return true; // we positioned everything; tell ForceGraph3D to skip default handling
  }

  function advanceTime(deltaSeconds: number): void {
    advanceEdgeMaterialTime(deltaSeconds);
  }

  return { linkThreeObject, linkPositionUpdate, advanceTime };
}

/**
 * Update edge line/arrow/label opacity based on which node is focused.
 * Uses the edge registry for O(edges) iteration instead of O(scene objects)
 * scene.traverse — avoids the main source of click lag on large graphs.
 */
export function applyEdgeFocusState(
  _scene: Object3D,
  focusedNodeId: string | null,
  globalOpacity = 1.0,
): void {
  const focusedKeys = focusedNodeId ? (_nodeEdgeIndex.get(focusedNodeId) ?? null) : null;

  for (const [key, edge] of _edgeRegistry) {
    const connectsFocused = focusedKeys !== null && focusedKeys.has(key);
    const mul =
      focusedNodeId === null ? EDGE_DIM_OPACITY
      : connectsFocused ? EDGE_FOCUSED_OPACITY
      : EDGE_FAR_OPACITY;

    const lineMat = edge.line.material as ShaderMaterial;
    if (lineMat?.uniforms?.opacity) {
      lineMat.uniforms.opacity.value = edge.baseOpacity * mul * globalOpacity;
    }

    // Arrows use ARROW_BASE_OPACITY so direction stays visible independent of line weight
    (edge.arrow.material as MeshBasicMaterial).opacity = ARROW_BASE_OPACITY * (
      mul === EDGE_DIM_OPACITY ? 0.65 :   // dim: ~49% — clearly visible
      mul === EDGE_FOCUSED_OPACITY ? 1.0 : // focused: 100%
      0.08                                 // far: almost hidden
    );

    if (edge.sprite) {
      if (edge.sprite.material) edge.sprite.material.opacity = mul >= 0.5 ? 1 : 0;
      edge.sprite.visible = focusedNodeId === null ? false : connectsFocused;
    }
  }
}
