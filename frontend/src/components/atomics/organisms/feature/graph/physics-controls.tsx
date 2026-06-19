"use client";

import { useState, useEffect } from "react";
import { Pause, Play } from "lucide-react";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { cn } from "@/libs/utils";

/**
 * Slider that shows a live local value while dragging but only commits
 * to the store (and triggers force reconfiguration) on pointer release.
 * This prevents the graph from jittering on every mousemove event.
 */
function Slider({
  label,
  hint,
  min,
  max,
  step,
  value,
  onCommit,
  format,
}: {
  label: string;
  hint: string;
  min: number;
  max: number;
  step: number;
  value: number;
  onCommit: (v: number) => void;
  format: (v: number) => string;
}) {
  const [local, setLocal] = useState(value);

  // Sync when store value changes externally
  useEffect(() => { setLocal(value); }, [value]);

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center justify-between">
        <div className="flex flex-col gap-0.5">
          <span className="text-[12px] font-medium text-foreground/75">{label}</span>
          <span className="text-[10px] text-muted-foreground/50">{hint}</span>
        </div>
        <span className="text-[11px] font-mono text-muted-foreground tabular-nums">
          {format(local)}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={local}
        onChange={(e) => setLocal(Number.parseFloat(e.target.value))}
        onPointerUp={(e) => onCommit(Number.parseFloat((e.target as HTMLInputElement).value))}
        className="w-full h-1 rounded-full appearance-none cursor-pointer bg-border accent-primary"
      />
      <div className="flex justify-between text-[9px] font-mono text-muted-foreground/30">
        <span>{format(min)}</span>
        <span>{format(max)}</span>
      </div>
    </div>
  );
}

export function PhysicsControls() {
  const physicsConfig = useGraphUIStore((s) => s.physicsConfig);
  const setPhysicsConfig = useGraphUIStore((s) => s.setPhysicsConfig);

  return (
    <div className="flex flex-col gap-4">
      {/* Pause / Resume */}
      <div className="flex items-center justify-between">
        <div>
          <p className="text-[12px] font-medium text-foreground/75">Simulation</p>
          <p className="text-[10px] text-muted-foreground/50">
            {physicsConfig.paused ? "Paused — nodes locked" : "Running — nodes settling"}
          </p>
        </div>
        <button
          type="button"
          onClick={() => setPhysicsConfig({ paused: !physicsConfig.paused })}
          className={cn(
            "flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-[11px] font-medium transition-colors cursor-pointer",
            physicsConfig.paused
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-500 hover:bg-emerald-500/15"
              : "border-border/50 bg-muted/40 text-muted-foreground hover:bg-muted/60"
          )}
        >
          {physicsConfig.paused
            ? <><Play size={11} className="fill-current" /> Resume</>
            : <><Pause size={11} className="fill-current" /> Pause</>
          }
        </button>
      </div>

      <div className="h-px bg-border/40" />

      <Slider
        label="Node Spacing"
        hint="How far apart nodes repel each other"
        min={0.3}
        max={3.0}
        step={0.1}
        value={physicsConfig.gravity}
        onCommit={(v) => setPhysicsConfig({ gravity: v })}
        format={(v) => `${v.toFixed(1)}×`}
      />

      <Slider
        label="Link Distance"
        hint="Preferred length of edges between nodes"
        min={30}
        max={180}
        step={5}
        value={physicsConfig.linkDistance ?? 60}
        onCommit={(v) => setPhysicsConfig({ linkDistance: v })}
        format={(v) => `${v}px`}
      />

    </div>
  );
}
