import { useEffect, useRef, useState, useCallback } from "react";
import { useRepositories, useCheckRepoUpdate } from "./use-repositories";
import { useSettingsStore } from "@/stores/settings-store";

interface UpdateState {
  [repoId: string]: {
    updateAvailable: boolean;
    latestHash?: string;
    currentHash?: string | null;
  };
}

export function useRepoUpdates() {
  const { data: repos } = useRepositories();
  const checkUpdateMutation = useCheckRepoUpdate();
  const { repoUpdates: settings } = useSettingsStore();
  const [updateMap, setUpdateMap] = useState<UpdateState>({});
  const [alertQueue, setAlertQueue] = useState<Array<{ repoId: string; repoName: string }>>([]);
  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!repos) return;

    const indexedRepos = repos.filter(
      (r) => r.status === "indexed" || r.status === "completed"
    );

    for (const repo of indexedRepos) {
      checkUpdateMutation.mutate(repo.id, {
        onSuccess: (data) => {
          if (data.update_available) {
            setUpdateMap((prev) => ({
              ...prev,
              [repo.id]: {
                updateAvailable: true,
                latestHash: data.latest_hash,
                currentHash: data.current_hash,
              },
            }));

            if (!settings.autoUpdate && settings.askBeforeUpdate) {
              setAlertQueue((prev) => [...prev, { repoId: repo.id, repoName: repo.name }]);
            }
          }
        },
      });
    }
  }, [repos?.length]);

  useEffect(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const eventSource = new EventSource("/api/updates/stream");
    eventSourceRef.current = eventSource;

    eventSource.addEventListener("update", (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "update_available" && data.repo_id && data.repo_name) {
          setUpdateMap((prev) => ({
            ...prev,
            [data.repo_id]: { updateAvailable: true },
          }));

          if (!settings.autoUpdate && settings.askBeforeUpdate) {
            setAlertQueue((prev) => [...prev, { repoId: data.repo_id, repoName: data.repo_name }]);
          }
        }
      } catch (e) {
        console.error("SSE parse error:", e);
      }
    });

    eventSource.onerror = () => {
      console.warn("Updates SSE connection error, browser will retry");
    };

    return () => {
      eventSource.close();
      eventSourceRef.current = null;
    };
  }, [settings.autoUpdate, settings.askBeforeUpdate]);

  const dismissAlert = useCallback((repoId: string) => {
    setAlertQueue((prev) => prev.filter((a) => a.repoId !== repoId));
  }, []);

  const clearUpdate = useCallback((repoId: string) => {
    setUpdateMap((prev) => {
      const next = { ...prev };
      delete next[repoId];
      return next;
    });
  }, []);

  return { updateMap, alertQueue, dismissAlert, clearUpdate };
}
