import { useEffect, useState, useRef } from "react";

export interface RepoProgressType {
  type: string;
  repo_id: string;
  /** Pipeline stage: cloning | scanning | indexing | finalizing | wiki_generating | complete */
  phase?: string;
  processed?: number;
  total?: number;
  percentage?: number;
  message?: string;
  status?: string;
}

/**
 * Event types that represent ongoing work — the SSE connection should stay
 * open while any of these arrive.  Only "complete" and "error" close it.
 *
 * Covers two phases:
 *  - Ingestion  : init | progress | status
 *  - Wiki gen   : wiki_start | wiki_planning | wiki_generating
 */
const ACTIVE_EVENT_TYPES = new Set([
  "init",
  "progress",
  "status",
  "wiki_start",
  "wiki_planning",
  "wiki_generating",
]);

export const useRepoWsProgress = (
  repoId: string | undefined,
  isEnabled: boolean,
  onProgress?: (data: RepoProgressType) => void,
  onComplete?: () => void,
) => {
  const [progress, setProgress] = useState<RepoProgressType | null>(null);
  const onProgressRef = useRef(onProgress);
  const onCompleteRef = useRef(onComplete);

  useEffect(() => {
    onProgressRef.current = onProgress;
    onCompleteRef.current = onComplete;
  }, [onProgress, onComplete]);

  useEffect(() => {
    if (!isEnabled || !repoId) {
      setProgress(null);
      return;
    }

    const eventSource = new EventSource(`/api/repos/${repoId}/progress/stream`);

    const handleMessage = (event: MessageEvent) => {
      try {
        const data: RepoProgressType = JSON.parse(event.data);
        setProgress(data);
        onProgressRef.current?.(data);

        // Close the stream only when the entire pipeline is finished (both
        // indexing AND wiki generation), not on intermediate phase transitions.
        if (data.type === "complete" || data.type === "error") {
          onCompleteRef.current?.();
          eventSource.close();
        }
      } catch (e) {
        console.error("SSE parse error:", e);
      }
    };

    // The backend emits everything on the "progress" SSE event type.
    eventSource.addEventListener("progress", handleMessage);

    eventSource.onerror = () => {
      // Browser auto-reconnects on error — no action needed.
      console.warn(`SSE connection error for repo ${repoId}, browser will retry`);
    };

    return () => {
      eventSource.close();
    };
  }, [repoId, isEnabled]);

  return progress;
};
