"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { useTheme } from "next-themes";
import {
  Dialog,
  DialogContent,
  DialogTitle,
} from "@/components/ui/dialog";
import { Maximize2, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";

/* ── Mermaid singleton — re-init when theme changes ───────────────────────── */
let _initPromise: Promise<typeof import("mermaid").default> | null = null;
let _lastTheme = "";

async function getMermaid(isDark: boolean) {
  const themeKey = isDark ? "dark" : "light";
  if (_initPromise && _lastTheme === themeKey) return _initPromise;

  _lastTheme = themeKey;
  _initPromise = import("mermaid").then((mod) => {
    const m = mod.default;
    if (isDark) {
      m.initialize({
        startOnLoad: false,
        // Don't let mermaid inject its "Syntax error in text" graphic into the
        // DOM when a diagram fails to parse; we render our own fallback instead.
        suppressErrorRendering: true,
        theme: "dark",
        themeVariables: {
          background: "transparent",
          mainBkg: "#1e1e2e",
          nodeBorder: "var(--primary, #6366f1)",
          clusterBkg: "#13131f",
          titleColor: "#e2e8f0",
          primaryColor: "#1e1e2e",
          primaryTextColor: "#e2e8f0",
          primaryBorderColor: "var(--primary, #6366f1)",
          lineColor: "var(--primary, #6366f1)",
          secondaryColor: "#181828",
          tertiaryColor: "#1a1a2e",
          edgeLabelBackground: "#1a1a2e",
          fontFamily: "ui-monospace, SFMono-Regular, monospace",
          fontSize: "13px",
          actorBkg: "#1e1e2e",
          actorBorder: "var(--primary, #6366f1)",
          actorTextColor: "#e2e8f0",
          actorLineColor: "#64748b",
          signalColor: "var(--primary, #6366f1)",
          signalTextColor: "#e2e8f0",
          noteBkgColor: "#1c2e1c",
          noteTextColor: "#e2e8f0",
          classText: "#e2e8f0",
        },
        flowchart: { curve: "basis", padding: 20, useMaxWidth: false },
        sequence: { useMaxWidth: false, mirrorActors: false },
        er: { useMaxWidth: false },
      });
    } else {
      m.initialize({
        startOnLoad: false,
        suppressErrorRendering: true,
        theme: "default",
        themeVariables: {
          background: "transparent",
          fontFamily: "ui-monospace, SFMono-Regular, monospace",
          fontSize: "13px",
        },
        flowchart: { curve: "basis", padding: 20, useMaxWidth: false },
        sequence: { useMaxWidth: false, mirrorActors: false },
        er: { useMaxWidth: false },
      });
    }
    return m;
  });
  return _initPromise;
}

let _counter = 0;

/* ── Hook ─────────────────────────────────────────────────────────────────── */
function useMermaidSvg(chart: string, isDark: boolean) {
  const [svg, setSvg] = useState("");
  const [error, setError] = useState("");
  const id = useRef(`mermaid-${++_counter}`).current;

  useEffect(() => {
    let cancelled = false;
    setSvg("");
    setError("");
    getMermaid(isDark).then(async (mermaid) => {
      try {
        const { svg: rendered } = await mermaid.render(id, chart);
        if (!cancelled) setSvg(rendered);
      } catch (err) {
        if (!cancelled) setError(String(err));
      }
    });
    return () => { cancelled = true; };
  }, [chart, id, isDark]);

  return { svg, error };
}

/* ── Inline thumbnail ─────────────────────────────────────────────────────── */
function DiagramThumb({ chart, isDark }: { chart: string; isDark: boolean }) {
  const { svg, error } = useMermaidSvg(chart, isDark);

  if (error) {
    return (
      <div className="flex items-center justify-center py-8 text-[11px] text-muted-foreground/50 font-mono">
        Diagram render failed
      </div>
    );
  }
  if (!svg) {
    return (
      <div className="flex items-center justify-center py-10">
        <div className="size-5 animate-spin rounded-full border-2 border-primary/20 border-t-primary/60" />
      </div>
    );
  }
  return (
    <div
      className="w-full overflow-auto p-4 flex justify-center [&_svg]:max-w-full [&_svg]:h-auto"
      style={{ background: "transparent" }}
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}

/* ── Zoomable + pannable fullscreen view ──────────────────────────────────── */
function DiagramFull({ chart, isDark }: { chart: string; isDark: boolean }) {
  const { svg, error } = useMermaidSvg(chart, isDark);
  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const containerRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<{ startX: number; startY: number; baseX: number; baseY: number } | null>(null);

  const clampZoom = (v: number) => Math.min(4, Math.max(0.2, v));

  // Scale the diagram down to fit the viewport (never up past 100%).
  const fitToContainer = useCallback(() => {
    const el = containerRef.current;
    const inner = contentRef.current;
    if (!el || !inner || !inner.offsetWidth || !inner.offsetHeight) return;
    const fit = Math.min(
      (el.clientWidth - 48) / inner.offsetWidth,
      (el.clientHeight - 48) / inner.offsetHeight,
    );
    if (Number.isFinite(fit) && fit > 0) setZoom(clampZoom(Math.min(1, fit)));
    setOffset({ x: 0, y: 0 });
  }, []);

  useEffect(() => {
    if (svg) fitToContainer();
  }, [svg, fitToContainer]);

  const handleWheel = useCallback((e: WheelEvent) => {
    e.preventDefault();
    setZoom((z) => clampZoom(z - e.deltaY * 0.001));
  }, []);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    el.addEventListener("wheel", handleWheel, { passive: false });
    return () => el.removeEventListener("wheel", handleWheel);
  }, [handleWheel]);

  const onPointerDown = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      startX: e.clientX,
      startY: e.clientY,
      baseX: offset.x,
      baseY: offset.y,
    };
  }, [offset]);

  const onPointerMove = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    const drag = dragRef.current;
    if (!drag) return;
    setOffset({
      x: drag.baseX + e.clientX - drag.startX,
      y: drag.baseY + e.clientY - drag.startY,
    });
  }, []);

  const onPointerUp = useCallback(() => {
    dragRef.current = null;
  }, []);

  if (error) {
    return (
      <div className="flex items-center justify-center h-full text-[12px] text-muted-foreground font-mono">
        Diagram render failed
      </div>
    );
  }
  if (!svg) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="size-6 animate-spin rounded-full border-2 border-primary/20 border-t-primary/60" />
      </div>
    );
  }

  return (
    <div className="relative w-full h-full flex flex-col">
      {/* Zoom controls */}
      <div className="absolute top-3 right-3 z-10 flex items-center gap-1 bg-background/80 backdrop-blur rounded-lg border border-border/50 p-1">
        <button
          onClick={() => setZoom((z) => clampZoom(z - 0.2))}
          className="p-1.5 rounded-md hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
          title="Zoom out"
        >
          <ZoomOut className="size-3.5" />
        </button>
        <span className="text-[11px] font-mono text-muted-foreground w-10 text-center tabular-nums">
          {Math.round(zoom * 100)}%
        </span>
        <button
          onClick={() => setZoom((z) => clampZoom(z + 0.2))}
          className="p-1.5 rounded-md hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
          title="Zoom in"
        >
          <ZoomIn className="size-3.5" />
        </button>
        <div className="w-px h-4 bg-border/50 mx-0.5" />
        <button
          onClick={fitToContainer}
          className="p-1.5 rounded-md hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
          title="Fit to screen"
        >
          <RotateCcw className="size-3.5" />
        </button>
      </div>

      {/* Pannable + zoomable canvas */}
      <div
        ref={containerRef}
        className="flex-1 overflow-hidden relative select-none cursor-grab active:cursor-grabbing touch-none"
        style={{ background: "transparent" }}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
      >
        <div
          ref={contentRef}
          className="absolute left-1/2 top-1/2"
          style={{
            transform: `translate(calc(-50% + ${offset.x}px), calc(-50% + ${offset.y}px)) scale(${zoom})`,
            transformOrigin: "center center",
          }}
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      </div>
    </div>
  );
}

/* ── Public component ─────────────────────────────────────────────────────── */
export interface MermaidDiagramProps {
  chart: string;
  title?: string;
}

export function MermaidDiagram({ chart, title }: MermaidDiagramProps) {
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";
  const [open, setOpen] = useState(false);

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <div
        className="group relative cursor-zoom-in my-4 rounded-xl border border-border/40 overflow-hidden hover:border-border/60 transition-colors"
        style={{ background: "var(--card)" }}
        onClick={() => setOpen(true)}
      >
        <div className="pointer-events-none select-none">
          <DiagramThumb chart={chart} isDark={isDark} />
        </div>

        {/* Hover hint */}
        <div className="absolute top-2.5 right-2.5 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none">
          <div className="flex items-center gap-1.5 px-2.5 py-1 text-[10px] font-medium rounded-md bg-background/90 text-foreground/70 backdrop-blur-sm border border-border/40">
            <Maximize2 className="size-3" />
            Click to expand
          </div>
        </div>
      </div>

      <DialogContent
        className="p-0 overflow-hidden border-border/40"
        style={{
          background: "var(--background)",
          maxWidth: "min(95vw, 1400px)",
          width: "95vw",
          height: "88vh",
          maxHeight: "88vh",
        }}
      >
        <DialogTitle className="sr-only">{title ?? "Diagram"}</DialogTitle>
        <DiagramFull chart={chart} isDark={isDark} />
      </DialogContent>
    </Dialog>
  );
}

/** @deprecated legacy alias */
export const DrawioDiagram = MermaidDiagram;
export type DrawioDiagramProps = MermaidDiagramProps;
