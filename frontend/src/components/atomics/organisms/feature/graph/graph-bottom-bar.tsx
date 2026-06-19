"use client";

import { Crosshair, Maximize, Minus, Plus, RotateCcw } from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

type GraphCommand = "zoom-in" | "zoom-out" | "fit-all" | "center-selected" | "reset-rotation";

function fireGraphCommand(cmd: GraphCommand) {
  window.dispatchEvent(new CustomEvent("graph:cmd", { detail: cmd }));
}

const BUTTONS: { cmd: GraphCommand; icon: React.ElementType; label: string }[] = [
  { cmd: "zoom-in", icon: Plus, label: "Zoom In" },
  { cmd: "zoom-out", icon: Minus, label: "Zoom Out" },
  { cmd: "fit-all", icon: Maximize, label: "Fit All" },
  { cmd: "center-selected", icon: Crosshair, label: "Center Active" },
  { cmd: "reset-rotation", icon: RotateCcw, label: "Reset Rotation" },
];

export function GraphBottomBar() {
  return (
    <TooltipProvider delayDuration={400}>
      <div
        className="graph-glass-dock rounded-[var(--radius)] flex items-center select-none pointer-events-auto overflow-hidden"
        style={{
          background: "color-mix(in oklab, var(--background) 92%, transparent)",
          backdropFilter: "blur(8px)",
          WebkitBackdropFilter: "blur(8px)",
          borderColor: "var(--border)",
        }}
      >
        {BUTTONS.map((btn, idx) => {
          const Icon = btn.icon;
          return (
            <Tooltip key={btn.cmd}>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  onClick={() => fireGraphCommand(btn.cmd)}
                  className="group w-9 h-9 flex items-center justify-center transition-colors cursor-pointer hover:bg-[color-mix(in_oklab,var(--foreground)_8%,transparent)]"
                  style={{
                    color: "color-mix(in oklab, var(--foreground) 70%, transparent)",
                    borderLeft: idx === 0 ? "none" : "1px solid var(--border)",
                  }}
                  aria-label={btn.label}
                >
                  <Icon
                    size={14}
                    className="transition-transform group-hover:scale-110 group-active:scale-95 group-hover:[color:var(--foreground)]"
                  />
                </button>
              </TooltipTrigger>
              <TooltipContent side="top" sideOffset={8}>
                {btn.label}
              </TooltipContent>
            </Tooltip>
          );
        })}
      </div>
    </TooltipProvider>
  );
}
