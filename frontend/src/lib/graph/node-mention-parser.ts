import { GraphNode } from "@/types/graph.types";

export function parseNodeMentions(
  text: string,
  nodes: GraphNode[],
): Array<{ text: string; nodeId: string | null }> {
  if (!text || nodes.length === 0) return [{ text, nodeId: null }];

  const sortedNodes = [...nodes].sort((a, b) => b.label.length - a.label.length);
  const segments: Array<{ text: string; nodeId: string | null; start: number }> = [];
  const used = new Set<number>();

  for (const node of sortedNodes) {
    const escaped = node.label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const regex = new RegExp(escaped, "g");
    let match: RegExpExecArray | null;

    while ((match = regex.exec(text)) !== null) {
      const start = match.index;
      const end = start + node.label.length;
      let overlaps = false;
      for (let i = start; i < end; i++) {
        if (used.has(i)) { overlaps = true; break; }
      }
      if (!overlaps) {
        for (let i = start; i < end; i++) used.add(i);
        segments.push({ text: node.label, nodeId: node.id, start });
      }
    }
  }

  if (segments.length === 0) return [{ text, nodeId: null }];

  segments.sort((a, b) => a.start - b.start);

  const result: Array<{ text: string; nodeId: string | null }> = [];
  let lastEnd = 0;

  for (const seg of segments) {
    if (seg.start > lastEnd) {
      result.push({ text: text.slice(lastEnd, seg.start), nodeId: null });
    }
    result.push({ text: seg.text, nodeId: seg.nodeId });
    lastEnd = seg.start + seg.text.length;
  }

  if (lastEnd < text.length) {
    result.push({ text: text.slice(lastEnd), nodeId: null });
  }

  return result;
}
