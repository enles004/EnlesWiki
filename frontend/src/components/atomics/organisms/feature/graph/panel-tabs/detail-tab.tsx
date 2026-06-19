"use client";

import { useMemo, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useGraphPageStore } from "@/stores/graph-page-store";
import { useRepositories } from "@/hooks/use-repositories";
import { NODE_COLORS, NODE_COLOR_DEFAULT } from "@/types/graph.types";
import { Search, Copy, ChevronsRight, FileCode, Hash, Link as LinkIcon, Compass, Sparkles, ChevronDown, ChevronUp } from "lucide-react";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/libs/utils";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";
import type { EntityDetail } from "@/types/wiki.types";

interface DetailTabProps {
  repoName: string;
  onExpand: () => void;
}

export function DetailTab({ repoName, onExpand }: DetailTabProps) {
  const router = useRouter();
  const selectedNodeId = useGraphPageStore((s) => s.selectedNodeId);
  const graphData = useGraphPageStore((s) => s.graphData);
  const selectNode = useGraphPageStore((s) => s.selectNode);
  const { data: repos } = useRepositories();
  const [entity, setEntity] = useState<EntityDetail | null>(null);
  const [entityLoading, setEntityLoading] = useState(false);
  const [codeExpanded, setCodeExpanded] = useState(false);

  const repoId = useMemo(() =>
    repos?.find((r) => r.name === repoName || r.name.toLowerCase().replace(/\s+/g, "-") === repoName)?.id,
  [repos, repoName]);

  // Fetch entity details when node is selected
  useEffect(() => {
    if (!selectedNodeId || !repoId) { setEntity(null); return; }
    setEntityLoading(true);
    setCodeExpanded(false);
    import("@/services/wiki.service").then(({ wikiService }) =>
      wikiService.getEntity(repoId, selectedNodeId)
        .then(setEntity)
        .catch(() => setEntity(null))
        .finally(() => setEntityLoading(false))
    );
  }, [selectedNodeId, repoId]);

  const node = useMemo(() => {
    if (!selectedNodeId || !graphData) return null;
    return graphData.nodes.find((n) => n.id === selectedNodeId) ?? null;
  }, [selectedNodeId, graphData]);

  const connections = useMemo(() => {
    if (!selectedNodeId || !graphData) return { inbound: [] as Array<{ id: string; label: string; type: string; nodeType: string }>, outbound: [] as Array<{ id: string; label: string; type: string; nodeType: string }> };
    const inbound = graphData.edges
      .filter((e) => e.target === selectedNodeId)
      .map((e) => {
        const srcNode = graphData.nodes.find((n) => n.id === e.source);
        return {
          id: e.source,
          label: srcNode?.label ?? e.source,
          type: e.type,
          nodeType: srcNode?.type ?? "unknown"
        };
      });
    const outbound = graphData.edges
      .filter((e) => e.source === selectedNodeId)
      .map((e) => {
        const tgtNode = graphData.nodes.find((n) => n.id === e.target);
        return {
          id: e.target,
          label: tgtNode?.label ?? e.target,
          type: e.type,
          nodeType: tgtNode?.type ?? "unknown"
        };
      });
    return { inbound, outbound };
  }, [selectedNodeId, graphData]);

  if (!node) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground/85 text-xs p-6 text-center font-medium gap-2">
        <Compass size={24} className="stroke-[1.5] animate-pulse text-[var(--primary)]" />
        Select a node on the map to inspect properties
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-5 py-4 flex flex-col gap-5 text-foreground custom-scrollbar select-none">

      {/* ── AI Summary ── */}
      {entityLoading && (
        <div className="flex items-center gap-2 py-2">
          <Sparkles size={12} className="text-primary/50 animate-pulse" />
          <span className="text-[11.5px] text-muted-foreground/50">Analyzing…</span>
        </div>
      )}

      {entity && !entityLoading && (
        <div className="flex flex-col gap-4">
          {/* Purpose */}
          {(entity.semantic_metadata?.summary || entity.description || entity.docstring) && (
            <div>
              <p className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground/40 mb-2 flex items-center gap-1.5">
                <Sparkles size={9} className="text-primary/50" /> Summary
              </p>
              <p className="text-[12.5px] text-foreground/70 leading-relaxed">
                {entity.semantic_metadata?.summary || entity.description || entity.docstring}
              </p>
            </div>
          )}

          {/* Responsibilities */}
          {(entity.semantic_metadata?.responsibilities?.length ?? 0) > 0 && (
            <div>
              <p className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground/40 mb-2">
                Responsibilities
              </p>
              <ul className="flex flex-col gap-1.5">
                {(entity.semantic_metadata?.responsibilities ?? []).slice(0, 4).map((r, i) => (
                  <li key={i} className="flex items-start gap-2 text-[12px] text-foreground/65 leading-snug">
                    <span className="mt-[5px] size-1.5 rounded-full bg-primary/35 shrink-0" />
                    {r}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Source code */}
          {entity.source_code && (
            <div>
              <button
                onClick={() => setCodeExpanded((v) => !v)}
                className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-widest text-muted-foreground/40 hover:text-muted-foreground transition-colors w-full mb-2"
              >
                <FileCode size={10} />
                Source Code
                {codeExpanded ? <ChevronUp size={9} className="ml-auto" /> : <ChevronDown size={9} className="ml-auto" />}
              </button>
              {codeExpanded && (
                <CodeBlock
                  code={entity.source_code}
                  language={node.file_path?.split(".").pop()}
                  maxHeight={200}
                  className="my-0"
                />
              )}
            </div>
          )}
        </div>
      )}

      {/* ── File info ── */}
      <div className="flex flex-col gap-3 rounded-xl border border-border/50 bg-muted/20 p-3.5">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground/40 mb-1.5 flex items-center gap-1.5">
            <FileCode size={9} /> Path
          </p>
          <p className="font-mono text-[11px] text-foreground/60 break-all leading-relaxed">
            {node.file_path}
          </p>
        </div>
        {node.start_line && (
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground/40 mb-1.5 flex items-center gap-1.5">
              <Hash size={9} /> Lines
            </p>
            <p className="font-mono text-[11.5px] text-foreground/60">
              {node.start_line}{node.end_line ? ` – ${node.end_line}` : ""}
            </p>
          </div>
        )}
      </div>

      {/* ── Connections ── */}
      {(connections.outbound.length > 0 || connections.inbound.length > 0) && (
        <div className="flex flex-col gap-3">
          <p className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground/40 flex items-center gap-1.5">
            <LinkIcon size={9} /> Connections
          </p>

          {connections.outbound.length > 0 && (
            <div className="flex flex-col gap-1">
              <p className="text-[10.5px] text-muted-foreground/50 mb-0.5">Depends on</p>
              {connections.outbound.slice(0, 6).map((c, i) => (
                <button key={i} onClick={() => selectNode(c.id)}
                  className="flex items-center gap-2 w-full rounded-lg px-2.5 py-1.5 text-[12px] hover:bg-muted/50 text-foreground/75 hover:text-foreground transition-colors text-left cursor-pointer">
                  <span className="size-1.5 rounded-full shrink-0" style={{ backgroundColor: NODE_COLORS[c.nodeType] ?? NODE_COLOR_DEFAULT }} />
                  <span className="truncate flex-1">{c.label}</span>
                  <span className="text-[9.5px] text-muted-foreground/40 font-mono shrink-0">{c.type.toLowerCase()}</span>
                </button>
              ))}
              {connections.outbound.length > 6 && (
                <p className="text-[10px] text-muted-foreground/40 pl-2 font-mono">+{connections.outbound.length - 6} more</p>
              )}
            </div>
          )}

          {connections.inbound.length > 0 && (
            <div className="flex flex-col gap-1">
              <p className="text-[10.5px] text-muted-foreground/50 mb-0.5">Used by</p>
              {connections.inbound.slice(0, 4).map((c, i) => (
                <button key={i} onClick={() => selectNode(c.id)}
                  className="flex items-center gap-2 w-full rounded-lg px-2.5 py-1.5 text-[12px] hover:bg-muted/50 text-foreground/75 hover:text-foreground transition-colors text-left cursor-pointer">
                  <span className="size-1.5 rounded-full shrink-0" style={{ backgroundColor: NODE_COLORS[c.nodeType] ?? NODE_COLOR_DEFAULT }} />
                  <span className="truncate flex-1">{c.label}</span>
                  <span className="text-[9.5px] text-muted-foreground/40 font-mono shrink-0">{c.type.toLowerCase()}</span>
                </button>
              ))}
              {connections.inbound.length > 4 && (
                <p className="text-[10px] text-muted-foreground/40 pl-2 font-mono">+{connections.inbound.length - 4} more</p>
              )}
            </div>
          )}

        </div>
      )}

      {/* ── Actions ── */}
      <div className="flex flex-col gap-2 pb-2">
        <button onClick={() => navigator.clipboard.writeText(node.file_path)}
          className="flex items-center justify-center gap-1.5 h-8 rounded-xl border border-border/50 hover:bg-muted/50 text-muted-foreground hover:text-foreground text-[11.5px] font-medium transition-colors cursor-pointer">
          <Copy size={12} /> Copy Path
        </button>
      </div>
    </div>
  );
}
