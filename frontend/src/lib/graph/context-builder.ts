import { GraphData, GraphNode } from "@/types/graph.types";

export interface GraphChatContext {
  node: GraphNode;
  incomingConnections: Array<{ source: string; sourceLabel: string; type: string }>;
  outgoingConnections: Array<{ target: string; targetLabel: string; type: string }>;
  neighborNodes: Array<{ id: string; label: string; type: string }>;
  viewMode: string;
}

export function buildGraphChatContext(
  nodeId: string,
  graphData: GraphData,
  viewMode: string,
): GraphChatContext | null {
  const node = graphData.nodes.find((n) => n.id === nodeId);
  if (!node) return null;

  const incomingConnections = graphData.edges
    .filter((e) => e.target === nodeId)
    .map((e) => ({
      source: e.source,
      sourceLabel: graphData.nodes.find((n) => n.id === e.source)?.label ?? e.source,
      type: e.type,
    }));

  const outgoingConnections = graphData.edges
    .filter((e) => e.source === nodeId)
    .map((e) => ({
      target: e.target,
      targetLabel: graphData.nodes.find((n) => n.id === e.target)?.label ?? e.target,
      type: e.type,
    }));

  const neighborIds = new Set<string>();
  for (const e of incomingConnections) neighborIds.add(e.source);
  for (const e of outgoingConnections) neighborIds.add(e.target);

  const neighborNodes = graphData.nodes
    .filter((n) => neighborIds.has(n.id))
    .map((n) => ({ id: n.id, label: n.label, type: n.type }));

  return {
    node,
    incomingConnections,
    outgoingConnections,
    neighborNodes,
    viewMode,
  };
}

export function contextToSystemMessage(ctx: GraphChatContext): string {
  const incoming = ctx.incomingConnections
    .map((c) => `${c.sourceLabel} (${c.type})`)
    .join(", ");
  const outgoing = ctx.outgoingConnections
    .map((c) => `${c.targetLabel} (${c.type})`)
    .join(", ");

  return [
    `User is viewing node "${ctx.node.label}" (${ctx.node.type}, ${ctx.node.file_path}:${ctx.node.start_line ?? "?"}).`,
    `Incoming connections (${ctx.incomingConnections.length}): ${incoming || "none"}.`,
    `Outgoing connections (${ctx.outgoingConnections.length}): ${outgoing || "none"}.`,
    `Direct neighbors: ${ctx.neighborNodes.map((n) => `${n.label} (${n.type})`).join(", ") || "none"}.`,
    `Graph view: ${ctx.viewMode}.`,
  ].join("\n");
}
