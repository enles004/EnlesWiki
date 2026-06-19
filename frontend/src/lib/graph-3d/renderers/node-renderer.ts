import { Mesh, MeshStandardMaterial, SphereGeometry, type Object3D } from "three";
import { NODE_COLORS } from "@/types/graph.types";
import type { Node3D, Tier } from "../types";

// O(1) registry — avoids scene.traverse() on every selection change.
const _nodeMeshRegistry = new Map<string, Mesh>();

export function getRegisteredNodeMesh(nodeId: string): Mesh | undefined {
  return _nodeMeshRegistry.get(nodeId);
}

export function clearNodeMeshRegistry(): void {
  _nodeMeshRegistry.clear();
}

const HUB_RADIUS = 8;
const HUB_SEGMENTS = 32;
const MID_RADIUS = 4;
const MID_SEGMENTS = 20;
const LEAF_RADIUS = 2;
const LEAF_SEGMENTS = 12;

// Geometries are shared across nodes for cheap allocation.
const hubGeo = new SphereGeometry(HUB_RADIUS, HUB_SEGMENTS, HUB_SEGMENTS);
const midGeo = new SphereGeometry(MID_RADIUS, MID_SEGMENTS, MID_SEGMENTS);
const leafGeo = new SphereGeometry(LEAF_RADIUS, LEAF_SEGMENTS, LEAF_SEGMENTS);

function geometryForTier(tier: Tier): SphereGeometry {
  if (tier === "hub") return hubGeo;
  if (tier === "mid") return midGeo;
  return leafGeo;
}

function emissiveForTier(tier: Tier): number {
  if (tier === "hub") return 1.8; // High neon core brightness
  if (tier === "mid") return 1.2; // Medium glow
  return 0.5; // Soft glow for leaf nodes
}

export interface NodeRendererContext {
  tierMap: Map<string, Tier>;
  selectedId: string | null;
  hoveredId: string | null;
  circularNodeIds: Set<string>;
  nodeScale?: number;
}

export function createNodeRenderer(ctxRef: { current: NodeRendererContext }) {
  return function nodeThreeObject(node: Node3D): Object3D {
    const tier = ctxRef.current.tierMap.get(node.id) ?? "leaf";
    const isCircular = ctxRef.current.circularNodeIds.has(node.id);
    const baseColor = isCircular ? "#ef4444" : (NODE_COLORS[node.type] ?? "#888888");
    const emissiveColor = isCircular ? "#ef4444" : baseColor;
    const emissiveIntensity = isCircular ? 2.5 : emissiveForTier(tier);

    let material: MeshStandardMaterial;

    if (tier === "hub") {
      // Hub: bright emissive glass orb
      material = new MeshStandardMaterial({
        color: baseColor,
        emissive: emissiveColor,
        emissiveIntensity,
        roughness: 0.12,
        metalness: 0.15,
      });
    } else if (tier === "mid") {
      // Mid: moderate glow orb
      material = new MeshStandardMaterial({
        color: baseColor,
        emissive: emissiveColor,
        emissiveIntensity,
        roughness: 0.15,
        metalness: 0.2,
      });
    } else {
      // Leaves: High-shine metallic glowing nodes
      material = new MeshStandardMaterial({
        color: baseColor,
        emissive: emissiveColor,
        emissiveIntensity,
        roughness: 0.18,
        metalness: 0.85,
      });
    }

    const mesh = new Mesh(geometryForTier(tier), material);
    // Stash original emissive so selection highlight can restore it later.
    mesh.userData = {
      nodeId: node.id,
      tier,
      isCircular,
      originalEmissive: emissiveColor,
      originalEmissiveIntensity: emissiveIntensity,
    };
    const scale = ctxRef.current.nodeScale ?? 1.0;
    mesh.scale.setScalar(scale);
    _nodeMeshRegistry.set(node.id, mesh);
    return mesh;
  };
}

const SELECTION_EMISSIVE = "#06b6d4"; // cyan
const SELECTION_INTENSITY = 1.6;
export const SELECTION_SCALE = 1.45;

/**
 * Apply a cyan emissive highlight + scale-up to the selected node mesh and
 * restore the previously selected one. Uses the node registry for O(1) lookup
 * instead of traversing the entire scene.
 */
export function applyNodeSelectionHighlight(
  _scene: Object3D,
  prevSelectedId: string | null,
  newSelectedId: string | null,
): void {
  if (prevSelectedId === newSelectedId) return;

  if (prevSelectedId) {
    const mesh = _nodeMeshRegistry.get(prevSelectedId);
    if (mesh) {
      const ud = mesh.userData as { originalEmissive?: string; originalEmissiveIntensity?: number };
      (mesh.material as MeshStandardMaterial).emissive.set(ud.originalEmissive ?? "#888888");
      (mesh.material as MeshStandardMaterial).emissiveIntensity = ud.originalEmissiveIntensity ?? 0;
      mesh.scale.setScalar(1);
    }
  }

  if (newSelectedId) {
    const mesh = _nodeMeshRegistry.get(newSelectedId);
    if (mesh) {
      (mesh.material as MeshStandardMaterial).emissive.set(SELECTION_EMISSIVE);
      (mesh.material as MeshStandardMaterial).emissiveIntensity = SELECTION_INTENSITY;
      mesh.scale.setScalar(SELECTION_SCALE);
    }
  }
}
