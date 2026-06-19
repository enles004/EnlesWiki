import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";
import { toast } from "sonner";
import { keepPreviousData } from "@tanstack/react-query";

export function useAdminRepos(params?: { search?: string; status?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ["admin-repos", params],
    queryFn: () => adminService.getRepos(params),
    placeholderData: keepPreviousData,
  });
}

export function useRepoLLMStats(repoId: string | undefined) {
  return useQuery({
    queryKey: ["repo-llm-stats", repoId],
    queryFn: () => adminService.getRepoLLMStats(repoId!),
    enabled: !!repoId,
  });
}

export function useReindexRepo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (repoId: string) => adminService.reindexRepo(repoId),
    onSuccess: () => {
      toast.success("Reindex triggered");
      queryClient.invalidateQueries({ queryKey: ["admin-repos"] });
    },
    onError: () => toast.error("Failed to trigger reindex"),
  });
}
