import { ShaderMaterial, Color } from "three";

/**
 * Dot-trail shader: 3 bright dots travel from source → target along the edge.
 * All animation is computed on the GPU — zero CPU per-frame cost.
 *
 * Uses the `lineU` attribute (0 → 1 along the bezier) as the UV coordinate.
 * Time uniform is advanced once per RAF tick via advanceEdgeMaterialTime().
 */

const VERTEX = /* glsl */ `
attribute float lineU;
varying float vU;
void main() {
  vU = lineU;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const FRAGMENT = /* glsl */ `
uniform float time;
uniform vec3 baseColor;
uniform vec3 dotColor;
uniform float opacity;
varying float vU;

const float SPEED       = 0.30;   // full traversal every ~3.3 s
const float DASH_COUNT  = 3.0;    // number of dashes
const float DASH_HALF   = 0.08;   // half-length of each dash (flat region)
const float DASH_FADE   = 0.04;   // soft fade zone at each end of dash
const float BASE_DIM    = 0.28;   // base line visibility

// Smooth dash: flat plateau with soft fade at both ends.
float dashShape(float u, float center) {
  float d = abs(mod(u - center + 0.5, 1.0) - 0.5);
  return smoothstep(DASH_HALF + DASH_FADE, DASH_HALF - DASH_FADE, d);
}

void main() {
  float t = mod(time * SPEED, 1.0);

  float glow = 0.0;
  for (float i = 0.0; i < DASH_COUNT; i++) {
    float center = mod(t + i / DASH_COUNT, 1.0);
    glow += dashShape(vU, center);
  }
  glow = clamp(glow, 0.0, 1.0);

  float baseAlpha = opacity * BASE_DIM;
  float dashAlpha = glow * opacity;

  vec3  color = mix(baseColor, dotColor, glow * 0.7);
  float alpha = baseAlpha + dashAlpha;

  gl_FragColor = vec4(color, clamp(alpha, 0.0, 1.0));
}
`;

export interface EdgePulseMaterialOptions {
  baseColor: string;
  animated: boolean;
}

export function createEdgePulseMaterial(
  options: EdgePulseMaterialOptions
): ShaderMaterial {
  const palette = EDGE_PALETTE[options.baseColor] ?? EDGE_COLOR_FALLBACK;
  return new ShaderMaterial({
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    uniforms: {
      time:      { value: 0 },
      baseColor: { value: new Color(palette.base) },
      dotColor:  { value: new Color(palette.highlight) },
      opacity:   { value: 1.0 },
    },
    transparent: true,
    depthWrite:  false,
  });
}

/** Edge type → (baseColor, highlightColor) palette. */
export const EDGE_PALETTE: Record<string, { base: string; highlight: string }> = {
  EXTENDS:    { base: "#fb7185", highlight: "#fecada" },
  IMPLEMENTS: { base: "#f472b6", highlight: "#fbcfe8" },
  CALLS:      { base: "#a78bfa", highlight: "#ddd6fe" },
  IMPORTS:    { base: "#60a5fa", highlight: "#bfdbfe" },
  DEFINES:    { base: "#67e8f9", highlight: "#cffafe" },
  CONTAINS:   { base: "#86efac", highlight: "#bbf7d0" },
  CIRCULAR:   { base: "#ef4444", highlight: "#fecaca" },
};

export const EDGE_COLOR_FALLBACK = { base: "#8b5cf6", highlight: "#ddd6fe" };

const materialCache = new Map<string, ShaderMaterial>();

export function getEdgeMaterial(
  edgeType: string,
  _animated: boolean,  // kept for API compatibility; all edges now use dot trail
): ShaderMaterial {
  let mat = materialCache.get(edgeType);
  if (!mat) {
    const palette = EDGE_PALETTE[edgeType] ?? EDGE_COLOR_FALLBACK;
    mat = createEdgePulseMaterial({ baseColor: palette.base, animated: true });
    materialCache.set(edgeType, mat);
  }
  return mat;
}

export function clearEdgeMaterialCache(): void {
  for (const mat of materialCache.values()) mat.dispose();
  materialCache.clear();
}

export function advanceEdgeMaterialTime(deltaSeconds: number): void {
  for (const mat of materialCache.values()) {
    mat.uniforms.time.value += deltaSeconds;
  }
}
