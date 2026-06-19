"use client";

import { useState, useEffect } from "react";
import { useGraphUIStore } from "@/stores/graph-ui-store";
import { cn } from "@/libs/utils";

const LABEL_MODES = [
  { value: "all", label: "All" },
  { value: "auto", label: "Auto" },
  { value: "off", label: "Off" },
] as const;

function CommitSlider({
  label,
  hint,
  min, max, step,
  value,
  onCommit,
  format,
}: {
  label: string;
  hint: string;
  min: number; max: number; step: number;
  value: number;
  onCommit: (v: number) => void;
  format: (v: number) => string;
}) {
  const [local, setLocal] = useState(value);
  useEffect(() => { setLocal(value); }, [value]);

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center justify-between">
        <div className="flex flex-col gap-0.5">
          <span className="text-[12px] font-medium text-foreground/75">{label}</span>
          <span className="text-[10px] text-muted-foreground/50">{hint}</span>
        </div>
        <span className="text-[11px] font-mono text-muted-foreground tabular-nums">{format(local)}</span>
      </div>
      <input
        type="range" min={min} max={max} step={step} value={local}
        onChange={(e) => setLocal(Number.parseFloat(e.target.value))}
        onPointerUp={(e) => onCommit(Number.parseFloat((e.target as HTMLInputElement).value))}
        className="w-full h-1 rounded-full appearance-none cursor-pointer bg-border accent-primary"
      />
    </div>
  );
}

export function EdgeStyleControls() {
  const config = useGraphUIStore((s) => s.edgeStyleConfig);
  const setConfig = useGraphUIStore((s) => s.setEdgeStyleConfig);

  return (
    <div className="flex flex-col gap-4">
      <CommitSlider
        label="Node size"
        hint="Scale all nodes up or down"
        min={0.4} max={2.0} step={0.1}
        value={config.nodeScale ?? 1.0}
        onCommit={(v) => setConfig({ nodeScale: v })}
        format={(v) => `${v.toFixed(1)}×`}
      />

      <CommitSlider
        label="Edge opacity"
        hint="Reduce to declutter dense graphs"
        min={0.1} max={1.0} step={0.05}
        value={config.edgeOpacity ?? 1.0}
        onCommit={(v) => setConfig({ edgeOpacity: v })}
        format={(v) => `${Math.round(v * 100)}%`}
      />

      <div className="flex flex-col gap-1.5">
        <span className="text-[12px] font-medium text-foreground/75">Edge labels</span>
        <div className="flex gap-1 bg-muted/40 rounded-lg p-0.5 border border-border/50">
          {LABEL_MODES.map((mode) => {
            const isActive = config.labelMode === mode.value;
            return (
              <button
                key={mode.value}
                type="button"
                onClick={() => setConfig({ labelMode: mode.value })}
                className={cn(
                  "flex-1 py-1.5 rounded-md text-[11.5px] transition-all font-medium cursor-pointer",
                  isActive
                    ? "bg-background text-foreground shadow-sm border border-border/50"
                    : "text-muted-foreground hover:text-foreground"
                )}
              >
                {mode.label}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
