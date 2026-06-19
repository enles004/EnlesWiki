import { CanvasTexture, Sprite, SpriteMaterial, type Texture } from "three";

/** Cached canvas texture per (text, color) pair to avoid re-rendering. */
const textureCache = new Map<string, Texture>();

interface LabelOptions {
  text: string;
  color: string;
  background?: string;
}

function buildLabelCanvas(opts: LabelOptions): HTMLCanvasElement {
  const canvas = document.createElement("canvas");
  canvas.width = 96;
  canvas.height = 26;
  const ctx = canvas.getContext("2d");
  if (!ctx) return canvas;

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Minimal pill — tight padding, no border
  const radius = 5;
  const px = 6, py = 3;
  const w = canvas.width - px * 2;
  const h = canvas.height - py * 2;
  ctx.fillStyle = opts.background ?? "rgba(12, 12, 18, 0.88)";
  ctx.beginPath();
  ctx.moveTo(px + radius, py);
  ctx.arcTo(px + w, py, px + w, py + h, radius);
  ctx.arcTo(px + w, py + h, px, py + h, radius);
  ctx.arcTo(px, py + h, px, py, radius);
  ctx.arcTo(px, py, px + w, py, radius);
  ctx.closePath();
  ctx.fill();

  // Text — lighter weight, smaller
  ctx.fillStyle = opts.color;
  ctx.font = "500 11px Inter, system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(opts.text, canvas.width / 2, canvas.height / 2 + 0.5);

  return canvas;
}

export function createEdgeLabelSprite(opts: LabelOptions): Sprite {
  const cacheKey = `${opts.text}|${opts.color}`;
  let texture = textureCache.get(cacheKey);
  if (!texture) {
    const canvas = buildLabelCanvas(opts);
    texture = new CanvasTexture(canvas);
    texture.needsUpdate = true;
    textureCache.set(cacheKey, texture);
  }
  const material = new SpriteMaterial({
    map: texture,
    depthTest: false,
    transparent: true,
  });
  const sprite = new Sprite(material);
  // Base scale — will be updated each frame via updateEdgeLabelScale()
  sprite.scale.set(14, 3.8, 1);
  sprite.renderOrder = 10;
  return sprite;
}

/**
 * Call each frame with the current camera distance from origin.
 * Sprites scale proportionally so labels remain readable at all zoom levels.
 * target ≈ 14 world-units wide at reference distance 500.
 */
export const LABEL_REFERENCE_DIST = 500;
export const LABEL_BASE_W = 14;
export const LABEL_BASE_H = 3.8;

export function clearEdgeLabelCache(): void {
  for (const tex of textureCache.values()) tex.dispose();
  textureCache.clear();
}
