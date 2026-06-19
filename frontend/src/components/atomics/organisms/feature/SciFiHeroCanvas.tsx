"use client";

import { useEffect, useRef } from "react";
import {
  WebGLRenderer,
  Scene,
  PerspectiveCamera,
  BoxGeometry,
  SphereGeometry,
  MeshBasicMaterial,
  Mesh,
  EdgesGeometry,
  LineSegments,
  LineBasicMaterial,
  Group,
  Vector3,
} from "three";



export function SciFiHeroCanvas() {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const container = containerRef.current;

    // --- 1. Basic WebGL Setup ---
    const width = container.clientWidth;
    const height = container.clientHeight;
    const scene = new Scene();
    scene.background = null;

    const camera = new PerspectiveCamera(60, width / height, 1, 1000);
    // Position camera slanted looking down on the grid plane
    camera.position.set(0, 85, 240);
    camera.lookAt(0, 0, 0);

    const renderer = new WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.setClearColor(0x000000, 0); // fully transparent to show slate bg
    container.appendChild(renderer.domElement);



    // --- 3. Hologram Assembly Cube (27 Glowing Mesh Cubes) ---
    const cubeGroup = new Group();
    // Will be positioned dynamically based on resize handler
    scene.add(cubeGroup);

    const cubeGeo = new BoxGeometry(7.5, 7.5, 7.5);
    const cubes: Mesh[] = [];
    const cubeOrigins: Vector3[] = [];
    const edgeLines: LineSegments[] = [];

    // Mesh transparent material
    const meshMat = new MeshBasicMaterial({
      color: 0x6366f1, // Indigo base
      transparent: true,
      opacity: 0.22,
      depthWrite: false,
    });

    // Outer glow wireframe outline material
    const edgeMat = new LineBasicMaterial({
      color: 0x00f0ff, // Vibrant neon cyan wire glow
      transparent: true,
      opacity: 0.85,
      blending: 2, // AdditiveBlending
      depthWrite: false,
    });

    const edgeGeo = new EdgesGeometry(cubeGeo);

    // Create 3 x 3 x 3 cube cluster = 27 mini boxes
    const cubeSpacing = 13.0;

    // Glowing core in the absolute center
    const coreGeo = new SphereGeometry(5.5, 24, 24);
    const coreMat = new MeshBasicMaterial({
      color: 0xec4899, // Neon Pink/Magenta
      transparent: true,
      opacity: 0.8,
      blending: 2, // AdditiveBlending
      depthWrite: false,
    });
    const core = new Mesh(coreGeo, coreMat);
    cubeGroup.add(core);
    for (let x = -1; x <= 1; x++) {
      for (let y = -1; y <= 1; y++) {
        for (let z = -1; z <= 1; z++) {
          const mX = x * cubeSpacing;
          const mY = y * cubeSpacing;
          const mZ = z * cubeSpacing;

          const mesh = new Mesh(cubeGeo, meshMat);
          mesh.position.set(mX, mY, mZ);
          cubeGroup.add(mesh);
          cubes.push(mesh);
          cubeOrigins.push(new Vector3(mX, mY, mZ));

          // Draw neon outer line edges for high-end wireframe look
          const wire = new LineSegments(edgeGeo, edgeMat);
          wire.position.copy(mesh.position);
          cubeGroup.add(wire);
          edgeLines.push(wire);
        }
      }
    }

    // --- 4. Interactive Mouse Variables ---
    let mouseX = 0;
    let mouseY = 0;
    let targetCameraX = 0;
    let targetCameraY = 85;

    const handleMouseMove = (e: MouseEvent) => {
      mouseX = (e.clientX / window.innerWidth) * 2 - 1;
      mouseY = -(e.clientY / window.innerHeight) * 2 + 1;
    };
    window.addEventListener("mousemove", handleMouseMove);

    // --- 5. Intersection Observer ---
    let isPaused = false;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          isPaused = !entry.isIntersecting;
        }
      },
      { threshold: 0.05 }
    );
    observer.observe(container);

    // --- 6. Resize System ---
    const handleResize = () => {
      if (!containerRef.current) return;
      const w = container.clientWidth;
      const h = container.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);

      // Responsive positioning for central hologram
      if (w < 1024) {
        cubeGroup.position.set(0, 42, 0); // Center on mobile/tablet, slightly higher
      } else {
        cubeGroup.position.set(35, 26, 0); // Offset right into the gap next to the glass terminal on desktop
      }
    };
    window.addEventListener("resize", handleResize);
    handleResize(); // Call initially to set size and positions

    // --- 7. Animation WebGL Render Loop ---
    let rafId = 0;
    let time = 0;

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      if (isPaused) return;

      time += 0.008;

      // 1. Camera mouse parallax LERP
      targetCameraX = mouseX * 85;
      targetCameraY = 85 + mouseY * 45;

      camera.position.x += (targetCameraX - camera.position.x) * 0.04;
      camera.position.y += (targetCameraY - camera.position.y) * 0.04;
      camera.lookAt(0, 15, 0);



      // 3. Central Hologram Cube explosion/implosion calculations
      // Rhythmic cycle: separates and aggregates blocks over time
      const expansionFactor = 1.0 + Math.sin(time * 0.65) * 0.62;

      // Adjust opacity dynamically for the wireframe material once per frame
      edgeMat.opacity = Math.max(0.35, 0.85 - (expansionFactor - 1.0) * 0.25);

      for (let i = 0; i < cubes.length; i++) {
        const origin = cubeOrigins[i];
        const mesh = cubes[i];
        const wire = edgeLines[i];

        const targetX = origin.x * expansionFactor;
        const targetY = origin.y * expansionFactor;
        const targetZ = origin.z * expansionFactor;

        // Update solid mesh positions
        mesh.position.set(targetX, targetY, targetZ);
        // Update corresponding glowing wireframes
        wire.position.copy(mesh.position);
      }

      // Rotate the entire hologram cube cluster according to mouse position
      cubeGroup.rotation.y = time * 0.16 + mouseX * 0.45;
      cubeGroup.rotation.x = time * 0.06 + mouseY * 0.35;

      renderer.render(scene, camera);
    };

    animate();

    // --- 8. Complete Resource Disposal ---
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("resize", handleResize);
      observer.disconnect();



      // Dispose cube geometries & materials
      cubeGeo.dispose();
      edgeGeo.dispose();
      meshMat.dispose();
      edgeMat.dispose();
      coreGeo.dispose();
      coreMat.dispose();
      renderer.dispose();

      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="absolute inset-0 w-full h-full pointer-events-none select-none overflow-hidden opacity-90"
      // REMOVED CSS radial matrix masking to keep the dot grid 100% visible and sharp across screen
    />
  );
}
