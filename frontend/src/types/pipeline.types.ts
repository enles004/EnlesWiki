export type AgentStatus = "idle" | "running" | "completed" | "failed" | "cancelled";

export interface AgentStep {
  agentId: string;
  agentName: string;
  label: string;
  status: AgentStatus;
  startedAt?: number;
  completedAt?: number;
  meta?: Record<string, unknown>;
  outputPreview?: string;
  progressMessage?: string;
  progressCount?: number;
  progressTotal?: number;
}

export interface PipelineState {
  steps: AgentStep[];
  isRunning: boolean;
  isCollapsed: boolean;   // true sau khi done + user đã đọc
}

// Map từ step string → agent metadata
export const AGENT_META: Record<string, { name: string; color: string; icon: string }> = {
  faris:  { name: "Faris",  color: "#7c3aed", icon: "🎯" },
  zed:    { name: "Zed",    color: "#10b981", icon: "🔍" },
  gnar:   { name: "Gnar",   color: "#f59e0b", icon: "🕸️" },
  sett:   { name: "Sett",   color: "#ef4444", icon: "✅" },
  shen:   { name: "Shen",   color: "#06b6d4", icon: "🔬" },
  hwei:   { name: "Hwei",   color: "#a855f7", icon: "🎨" },
  tris:   { name: "Tris",   color: "#0ea5e9", icon: "📚" },
};
