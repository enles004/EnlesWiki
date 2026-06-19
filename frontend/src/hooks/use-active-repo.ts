import { useMemo } from "react";
import { useRepoStore } from "@/stores/repo-store";
import { useRepositories } from "@/hooks/use-repositories";
import { Repo } from "@/types/repo.types";

export function useActiveRepo(): Repo | null {
      const { selectedRepoId, selectedRepo } = useRepoStore();
      const { data: repos } = useRepositories();

      return useMemo(() => {
            if (!selectedRepoId) return null;
            if (!repos) return selectedRepo; // Fallback to store while loading

            return repos.find((r) => r.id === selectedRepoId) || null;
      }, [repos, selectedRepoId, selectedRepo]);
}
