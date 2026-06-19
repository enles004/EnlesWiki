/** Shared formatters for dashboard tiles. */

export function formatCost(cost: number): string {
  return cost < 0.0001 ? "$0.00" : `$${cost.toFixed(4)}`;
}

/** Compact cost for headline tiles (2 decimals, "<$0.01" for tiny non-zero). */
export function formatCostCompact(cost: number): string {
  return cost < 0.01 && cost > 0 ? "<$0.01" : `$${cost.toFixed(2)}`;
}

export function formatTokens(tokens: number): string {
  if (tokens >= 1_000_000) return `${(tokens / 1_000_000).toFixed(1)}M`;
  if (tokens >= 1_000) return `${(tokens / 1_000).toFixed(0)}K`;
  return String(tokens);
}
