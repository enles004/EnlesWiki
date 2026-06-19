import {
  AdditiveBlending,
  BackSide,
  BufferAttribute,
  BufferGeometry,
  Group,
  LineBasicMaterial,
  LineLoop,
  Mesh,
  MeshBasicMaterial,
  SphereGeometry,
} from "three";
import type { Tier } from "../types";

export interface SelectionOrbital {
  group: Group;
  update: (delta: number) => void;
  dispose: () => void;
}

const HALO_COLOR = 0x06b6d4;
const CIRCLE_SEGS = 64;

function buildCircleGeo(radius: number): BufferGeometry {
  const positions = new Float32Array((CIRCLE_SEGS + 1) * 3);
  for (let i = 0; i <= CIRCLE_SEGS; i++) {
    const a = (i / CIRCLE_SEGS) * Math.PI * 2;
    positions[i * 3] = Math.cos(a) * radius;
    positions[i * 3 + 1] = Math.sin(a) * radius;
    positions[i * 3 + 2] = 0;
  }
  const geo = new BufferGeometry();
  geo.setAttribute("position", new BufferAttribute(positions, 3));
  return geo;
}

/**
 * Glow-halo selection effect: a back-face sphere creates a volumetric glow
 * around the selected node, plus two crisp rings in perpendicular planes
 * that breathe together. Parented to the node mesh — follows drag for free.
 * All materials use depthTest:false so they're never occluded by geometry.
 */
export function createSelectionOrbital(tier: Tier): SelectionOrbital {
  const group = new Group();
  group.userData.isSelectionEffect = true;
  group.renderOrder = 10;

  const nodeRadius = tier === "hub" ? 8 : tier === "mid" ? 4 : 2;

  // Back-face sphere: renders the inside surface with additive blending,
  // creating a volumetric glow that doesn't occlude the node itself.
  const glowGeo = new SphereGeometry(nodeRadius * 2.8, 16, 16);
  const glowMat = new MeshBasicMaterial({
    color: HALO_COLOR,
    transparent: true,
    opacity: 0.09,
    side: BackSide,
    blending: AdditiveBlending,
    depthWrite: false,
    depthTest: false,
  });
  const glowMesh = new Mesh(glowGeo, glowMat);
  glowMesh.renderOrder = 10;
  group.add(glowMesh);

  // Crisp ring in XY plane.
  const innerR = nodeRadius * 1.65;
  const ringGeo = buildCircleGeo(innerR);
  const ringMat = new LineBasicMaterial({
    color: HALO_COLOR,
    transparent: true,
    opacity: 0.65,
    depthWrite: false,
    depthTest: false,
  });
  const ring = new LineLoop(ringGeo, ringMat);
  ring.renderOrder = 10;
  group.add(ring);

  // Perpendicular ring in XZ plane for depth from side-view angles.
  const sideGeo = buildCircleGeo(innerR);
  const sideMat = new LineBasicMaterial({
    color: HALO_COLOR,
    transparent: true,
    opacity: 0.35,
    depthWrite: false,
    depthTest: false,
  });
  const sideRing = new LineLoop(sideGeo, sideMat);
  sideRing.rotation.x = Math.PI / 2;
  sideRing.renderOrder = 10;
  group.add(sideRing);

  let t = 0;

  function update(delta: number): void {
    t += delta;
    const pulse = 0.55 + 0.45 * Math.sin(t * 1.8);
    glowMat.opacity = 0.06 + 0.07 * pulse;
    ringMat.opacity = 0.4 + 0.35 * pulse;
    sideMat.opacity = 0.2 + 0.2 * pulse;
  }

  function dispose(): void {
    glowGeo.dispose();
    glowMat.dispose();
    ringGeo.dispose();
    ringMat.dispose();
    sideGeo.dispose();
    sideMat.dispose();
    group.clear();
  }

  return { group, update, dispose };
}
