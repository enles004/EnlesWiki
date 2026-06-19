import { useState, useCallback, useRef } from "react";
import { AgentStep, PipelineState, AGENT_META } from "@/types/pipeline.types";

// Parse SSE step event label để extract agent name
function parseStepEvent(stepData: Record<string, unknown>): AgentStep | null {
  const step = stepData.step as string | undefined;
  const label = stepData.label as string | undefined;
  if (!step || !label) return null;

  // step format: "zed_retrieving", "gnar_analyzing", "faris_understanding", etc.
  const agentId = step.split("_")[0];
  const meta = AGENT_META[agentId];
  if (!meta) return null;

  return {
    agentId,
    agentName: meta.name,
    label,
    status: "running",
    startedAt: Date.now(),
    meta: stepData.meta as Record<string, unknown> | undefined,
  };
}

export function useAgentPipeline() {
  const [state, setState] = useState<PipelineState>({
    steps: [],
    isRunning: false,
    isCollapsed: false,
  });
  const stepMapRef = useRef<Map<string, number>>(new Map()); // agentId → index

  const onStepEvent = useCallback((stepData: Record<string, unknown>) => {
    const step = parseStepEvent(stepData);
    if (!step) return;

    setState((prev) => {
      const existingIdx = stepMapRef.current.get(step.agentId);
      if (existingIdx !== undefined) {
        // Update existing step
        const steps = [...prev.steps];
        steps[existingIdx] = { ...steps[existingIdx], label: step.label, status: "running" };
        return { ...prev, steps, isRunning: true };
      }
      // New step
      const newSteps = [...prev.steps, step];
      stepMapRef.current.set(step.agentId, newSteps.length - 1);
      return { ...prev, steps: newSteps, isRunning: true };
    });
  }, []);

  const onAgentComplete = useCallback((agentId: string, outputPreview?: string) => {
    setState((prev) => {
      const idx = stepMapRef.current.get(agentId);
      if (idx === undefined) return prev;
      const steps = [...prev.steps];
      steps[idx] = {
        ...steps[idx],
        status: "completed",
        completedAt: Date.now(),
        outputPreview,
      };
      return { ...prev, steps };
    });
  }, []);

  const onPipelineDone = useCallback(() => {
    setState((prev) => ({
      ...prev,
      isRunning: false,
      steps: prev.steps.map((s) =>
        s.status === "running" ? { ...s, status: "completed", completedAt: Date.now() } : s
      ),
    }));
    // Auto-collapse: immediately on mobile (preserve vertical real-estate),
    // 2.5s on desktop so the user can glance at completed agents.
    const isMobile =
      typeof window !== "undefined" &&
      window.matchMedia("(max-width: 640px)").matches;
    setTimeout(() => {
      setState((prev) => ({ ...prev, isCollapsed: true }));
    }, isMobile ? 0 : 2500);
  }, []);

  const reset = useCallback(() => {
    stepMapRef.current.clear();
    setState({ steps: [], isRunning: false, isCollapsed: false });
  }, []);

  const onProgressEvent = useCallback((progressData: Record<string, unknown>) => {
    const step = progressData.step as string | undefined;
    const message = progressData.message as string | undefined;
    if (!step || !message) return;

    const agentId = step.split("_")[0];
    if (!AGENT_META[agentId]) return;

    setState((prev) => {
      const idx = stepMapRef.current.get(agentId);
      if (idx === undefined) return prev;
      const steps = [...prev.steps];
      steps[idx] = {
        ...steps[idx],
        progressMessage: message,
        progressCount: progressData.count as number | undefined,
        progressTotal: progressData.total as number | undefined,
      };
      return { ...prev, steps };
    });
  }, []);

  const onCancelled = useCallback(() => {
    setState((prev) => ({
      ...prev,
      isRunning: false,
      steps: prev.steps.map((s) =>
        s.status === "running" ? { ...s, status: "cancelled" as const } : s
      ),
    }));
  }, []);

  const toggle = useCallback(() => {
    setState((prev) => ({ ...prev, isCollapsed: !prev.isCollapsed }));
  }, []);

  return { state, onStepEvent, onAgentComplete, onPipelineDone, onProgressEvent, onCancelled, reset, toggle };
}
