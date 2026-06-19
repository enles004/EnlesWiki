import type { Camera, Vector3 } from "three";
import type { ScreenPoint } from "./types";

export interface ProjectorContext {
  camera: Camera;
  width: number;
  height: number;
}

/** Project a Three.js world position to DOM-screen coordinates. */
export function projectToScreen(world: Vector3, ctx: ProjectorContext): ScreenPoint {
  const clone = world.clone();
  clone.project(ctx.camera);

  // clone is now NDC (-1..1). Map to pixels.
  const x = (clone.x * 0.5 + 0.5) * ctx.width;
  const y = (-clone.y * 0.5 + 0.5) * ctx.height;
  const visible = clone.z >= -1 && clone.z <= 1;
  return { x, y, visible };
}

/** Project a Node3D with optional x/y/z properties (graceful for unsettled nodes). */
export function projectNode(
  node: { x?: number; y?: number; z?: number },
  ctx: ProjectorContext,
  threeVector: { new (x: number, y: number, z: number): Vector3 },
): ScreenPoint {
  const v = new threeVector(node.x ?? 0, node.y ?? 0, node.z ?? 0);
  return projectToScreen(v, ctx);
}
