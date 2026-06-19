"use client";

import { useGraphPageStore } from "@/stores/graph-page-store";

export function ExplorerBreadcrumbs() {
  const history = useGraphPageStore((s) => s.explorerState.history);
  const rootNodeId = useGraphPageStore((s) => s.explorerState.rootNodeId);
  const graphData = useGraphPageStore((s) => s.graphData);
  const setExplorerRoot = useGraphPageStore((s) => s.setExplorerRoot);

  if (!rootNodeId) return null;

  const labelOf = (id: string) =>
    graphData?.nodes.find((n) => n.id === id)?.label ?? id.slice(0, 8);

  const items = [...history, rootNodeId];

  return (
    <div
      className="flex items-center gap-2 rounded-[var(--radius)] border px-3 py-1.5"
      style={{
        background: "color-mix(in oklab, var(--background) 88%, transparent)",
        borderColor: "var(--border)",
        backdropFilter: "blur(8px)",
        WebkitBackdropFilter: "blur(8px)",
        fontFamily: '"Recursive", ui-monospace, monospace',
        fontVariationSettings: '"MONO" 1, "CASL" 0, "wght" 500',
        fontSize: 11,
      }}
    >
      <span
        className="uppercase tracking-[0.18em] text-[9px] pr-1 border-r"
        style={{
          borderColor: "var(--border)",
          color: "color-mix(in oklab, var(--foreground) 42%, transparent)",
        }}
      >
        Path
      </span>
      {items.map((id, idx) => {
        const isLast = id === rootNodeId;
        return (
          <div key={`${id}-${idx}`} className="flex items-center gap-1.5">
            {idx > 0 && (
              <span style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)" }}>›</span>
            )}
            <button
              type="button"
              onClick={() => {
                if (isLast) return;
                setExplorerRoot(id);
              }}
              className="transition-colors cursor-pointer"
              style={{
                color: isLast ? "var(--foreground)" : "var(--muted-foreground)",
                fontWeight: isLast ? 600 : 400,
                cursor: isLast ? "default" : "pointer",
              }}
            >
              {labelOf(id)}
            </button>
          </div>
        );
      })}
    </div>
  );
}
