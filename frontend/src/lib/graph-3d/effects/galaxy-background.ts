import {
  AdditiveBlending,
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  Color,
  Group,
  Points,
  PointsMaterial,
  Sprite,
  SpriteMaterial,
} from "three";

const STAR_COUNT = 5000;
const STAR_SHELL_MIN = 2000;
const STAR_SHELL_MAX = 3500;

/**
 * 5000 stars on a spherical shell far from origin. Three color tints for
 * variety. The returned object has an `update(delta)` that slowly rotates
 * the field for a cinematic drifting feel and subtly twinkles each star.
 */
export function createStarfield(): Points & { update: (delta: number) => void } {
  const positions = new Float32Array(STAR_COUNT * 3);
  const colors = new Float32Array(STAR_COUNT * 3);
  const sizes = new Float32Array(STAR_COUNT);
  const phases = new Float32Array(STAR_COUNT);

  for (let i = 0; i < STAR_COUNT; i++) {
    const r = STAR_SHELL_MIN + Math.random() * (STAR_SHELL_MAX - STAR_SHELL_MIN);
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    const sinPhi = Math.sin(phi);
    positions[i * 3] = r * sinPhi * Math.cos(theta);
    positions[i * 3 + 1] = r * sinPhi * Math.sin(theta);
    positions[i * 3 + 2] = r * Math.cos(phi);

    const tint = Math.random();
    if (tint < 0.7) {
      colors[i * 3] = 1;
      colors[i * 3 + 1] = 1;
      colors[i * 3 + 2] = 1;
    } else if (tint < 0.85) {
      colors[i * 3] = 0.55;
      colors[i * 3 + 1] = 0.7;
      colors[i * 3 + 2] = 1;
    } else {
      colors[i * 3] = 1;
      colors[i * 3 + 1] = 0.85;
      colors[i * 3 + 2] = 0.55;
    }

    sizes[i] = 1 + Math.random() * 2;
    phases[i] = Math.random() * Math.PI * 2;
  }

  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(positions, 3));
  geometry.setAttribute("color", new BufferAttribute(colors, 3));

  const material = new PointsMaterial({
    size: 2,
    sizeAttenuation: true,
    vertexColors: true,
    transparent: true,
    opacity: 0.5,
    depthWrite: false,
  });

  const stars = new Points(geometry, material) as unknown as Points & { update: (delta: number) => void };
  stars.userData.isStarfield = true;
  stars.renderOrder = -10;

  let elapsed = 0;
  stars.update = (delta: number) => {
    elapsed += delta;
    stars.rotation.y += delta * 0.002;
    stars.rotation.x += delta * 0.0005; // Multi-axis drift
    // Dynamic organic twinkling wave
    const twinkle = 0.5 + Math.sin(elapsed * 0.8) * 0.08 + Math.cos(elapsed * 0.35) * 0.04;
    material.opacity = twinkle;
  };

  return stars;
}

/**
 * A spiral galaxy disc — 18000 particles in a 4-arm spiral pattern with
 * warm core fading to cool outer arms. The disc slowly rotates as a single
 * body for a calm, cinematic drift.
 */
export function createGalaxyDisc(): Points & { update: (delta: number) => void } {
  const COUNT = 18000;
  const RADIUS = 3000;
  const THICKNESS = 200;

  const positions = new Float32Array(COUNT * 3);
  const colors = new Float32Array(COUNT * 3);

  const warm = new Color(0xff6633);
  const cool = new Color(0x4488ff);
  const core = new Color(0xffaa44);
  const accentGreen = new Color(0x22dd88);
  const accentRed = new Color(0xee3355);

  for (let i = 0; i < COUNT; i++) {
    const arm = Math.floor(Math.random() * 4);
    const armAngle = arm * (Math.PI / 2);
    const dist = Math.pow(Math.random(), 0.5) * RADIUS;
    const scatter = (Math.random() - 0.5) * 0.4 * dist;
    const angle = armAngle + (dist / RADIUS) * 3 + scatter;
    const thinness = (Math.random() - 0.5) * THICKNESS * (1 - dist / RADIUS);
    positions[i * 3] = Math.cos(angle) * dist;
    positions[i * 3 + 1] = thinness;
    positions[i * 3 + 2] = Math.sin(angle) * dist;

    const t = dist / RADIUS;
    const baseColor =
      t < 0.15
        ? core.clone().lerp(warm, t / 0.15)
        : warm.clone().lerp(cool, (t - 0.15) / 0.85);
    const accent = Math.random();
    if (accent < 0.12) {
      baseColor.lerp(accentRed, 0.3 + Math.random() * 0.4);
    } else if (accent < 0.24) {
      baseColor.lerp(accentGreen, 0.3 + Math.random() * 0.4);
    }
    const bright = 0.06 + Math.random() * 0.1 * (1 - t * 0.5);
    colors[i * 3] = baseColor.r * bright;
    colors[i * 3 + 1] = baseColor.g * bright;
    colors[i * 3 + 2] = baseColor.b * bright;
  }

  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(positions, 3));
  geometry.setAttribute("color", new BufferAttribute(colors, 3));

  const material = new PointsMaterial({
    size: 3.5, // Slightly larger particles for depth
    sizeAttenuation: true,
    vertexColors: true,
    transparent: true,
    opacity: 0.35,
    depthWrite: false,
    blending: AdditiveBlending,
  });

  let elapsed = 0;
  const disc = new Points(geometry, material) as unknown as Points & {
    update: (delta: number) => void;
  };
  disc.userData.isGalaxyDisc = true;
  disc.renderOrder = -8;
  disc.update = (delta: number) => {
    elapsed += delta;
    disc.rotation.y += delta * 0.006;
    // Breathing organic glow pulse
    const pulse = 0.32 + Math.sin(elapsed * 0.2) * 0.06;
    material.opacity = pulse;
  };
  return disc;
}

const NEBULA_COLORS: Array<{
  core: string;
  glow: string;
  coreAlpha: number;
  scale: number;
}> = [
  { core: "rgba(139, 92, 246,", glow: "rgba(76, 29, 149,", coreAlpha: 0.28, scale: 1600 },
  { core: "rgba(236, 72, 153,", glow: "rgba(131, 24, 67,", coreAlpha: 0.20, scale: 1300 },
  { core: "rgba(6, 182, 212,", glow: "rgba(22, 78, 99,", coreAlpha: 0.25, scale: 1500 },
  { core: "rgba(245, 158, 11,", glow: "rgba(120, 53, 15,", coreAlpha: 0.16, scale: 1000 },
  { core: "rgba(139, 92, 246,", glow: "rgba(99, 102, 241,", coreAlpha: 0.24, scale: 1400 },
  { core: "rgba(52, 211, 153,", glow: "rgba(22, 101, 52,", coreAlpha: 0.16, scale: 1100 },
  { core: "rgba(251, 191, 36,", glow: "rgba(120, 53, 15,", coreAlpha: 0.20, scale: 900 },
];

function buildNebulaCanvas(
  core: string,
  glow: string,
  coreAlpha: number,
): HTMLCanvasElement {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext("2d");
  if (!ctx) return canvas;
  const grad = ctx.createRadialGradient(256, 256, 0, 256, 256, 256);
  grad.addColorStop(0, `${core} ${coreAlpha})`);
  grad.addColorStop(0.25, `${glow} ${coreAlpha * 0.6})`);
  grad.addColorStop(0.55, `${glow} ${coreAlpha * 0.2})`);
  grad.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 512);
  return canvas;
}

/**
 * Seven additive-blended nebula clouds at random far positions with slow
 * auto-rotation. Gives the canvas a deep-space feel behind the graph nodes.
 */
export function createNebula(): Group & { update: (delta: number) => void } {
  const group = new Group() as Group & { update: (delta: number) => void };
  group.userData.isNebula = true;
  group.renderOrder = -5;

  const textures: CanvasTexture[] = [];
  const materials: SpriteMaterial[] = [];
  const rotSpeeds: number[] = [];

  for (const color of NEBULA_COLORS) {
    const canvas = buildNebulaCanvas(color.core, color.glow, color.coreAlpha);
    const texture = new CanvasTexture(canvas);
    texture.needsUpdate = true;
    textures.push(texture);
    const material = new SpriteMaterial({
      map: texture,
      transparent: true,
      blending: AdditiveBlending,
      depthWrite: false,
      depthTest: false,
    });
    materials.push(material);
    const sprite = new Sprite(material);
    sprite.scale.setScalar(color.scale + Math.random() * 400);
    sprite.position.set(
      (Math.random() - 0.5) * 2400,
      (Math.random() - 0.5) * 2400,
      (Math.random() - 0.5) * 2400,
    );
    sprite.renderOrder = -5;
    group.add(sprite);
    rotSpeeds.push(0.015 + Math.random() * 0.025);
  }

  let rotAngle = 0;
  group.update = (delta: number) => {
    rotAngle += delta * 0.008;
    group.rotation.y = rotAngle;
    group.rotation.x = Math.sin(rotAngle * 0.2) * 0.04; // Gentle Wobble

    // Slowly bob each nebula sprite for a subtle living-cloud feel.
    let idx = 0;
    group.children.forEach((child) => {
      if (idx < rotSpeeds.length) {
        const s = child as Sprite;
        const baseScale = NEBULA_COLORS[idx].scale + 250;
        const pulse = 1.0 + Math.sin(rotAngle * rotSpeeds[idx] + idx) * 0.07;
        s.scale.setScalar(baseScale * pulse);
        
        // Organic vertical floating drift
        s.position.y += Math.sin(rotAngle * 0.25 + idx) * 0.08;
        idx++;
      }
    });
  };

  group.userData.dispose = () => {
    for (const t of textures) t.dispose();
    for (const m of materials) m.dispose();
    group.clear();
  };

  return group;
}
