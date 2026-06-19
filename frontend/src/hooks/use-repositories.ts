import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { repoService, RepoCreate } from "@/services/repo.service";
import { Repo } from "@/types/repo.types";
import { showError, showSuccess } from "@/libs/toast";

interface ApiError {
    response?: {
        data?: {
            detail?: string;
        };
    };
}

// Keys for repository queries
export const repositoriesKeys = {
    all: ["repos"] as const,
    list: () => [...repositoriesKeys.all, "list"] as const,
    detail: (id: string) => [...repositoriesKeys.all, "detail", id] as const,
};

export function useRepos() {
    const { data, isLoading, error, refetch } = useQuery({
        queryKey: repositoriesKeys.list(),
        queryFn: async () => {
            const response = await repoService.list();
            return response;
        },
        placeholderData: keepPreviousData,
        staleTime: 60 * 1000,
    });
    return {
        repos: data?.data || [],
        total_items: data?.metadata?.total_items || 0,
        total_pages: data?.metadata?.total_pages || 0,
        page: data?.metadata?.page || 1,
        limit: data?.metadata?.limit || 10,
        isLoading,
        error,
        refetch,
    };
}

export function useRepositories() {
    return useQuery({
        queryKey: repositoriesKeys.list(),
        queryFn: async (): Promise<Repo[]> => {
            const response = await repoService.list();
            return response.data ?? [];
        },
        staleTime: 60 * 1000,
        refetchInterval: (query) => {
            const data = query.state.data as Repo[];
            if (!data) return false;
            // Fallback poll every 30s if any repo is in an active or queued state.
            // Most updates should come from SSE + invalidation, but polling gives
            // a safety net when SSE events are missed during connection transitions.
            const needsPolling = data.some((repo) =>
                ["pending", "cloning", "scanning", "processing", "indexing", "wiki_generating"].includes(repo.status)
            );
            return needsPolling ? 30000 : false;
        },
    });
}

export function useDeleteRepository() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (id: string) => repoService.delete(id),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: repositoriesKeys.all });
            showSuccess("Repository deleted successfully");
        },
        onError: (error: unknown) => {
            const err = error as ApiError;
            const message = err.response?.data?.detail || "Failed to delete repository";
            showError("Error", message);
        },
    });
}

export function useAddRepoFromGithub() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ({ payload }: { payload: RepoCreate }) =>
            repoService.addFromGithub(payload),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: repositoriesKeys.all });
            showSuccess("Repository added from GitHub");
        },
        onError: (error: unknown) => {
            const err = error as ApiError;
            const message = err.response?.data?.detail || "Failed to add repository from GitHub";
            showError("Error", message);
        },
    });
}

export function useReindexRepository() {
    const queryClient = useQueryClient();

    return useMutation<void, Error, string, { previous: Repo[] | undefined }>({
        mutationFn: (id: string) => repoService.reindex(id),
        onMutate: async (id: string) => {
            // Optimistic update: immediately show the repo as pending so the
            // "Now indexing" section appears without waiting for a refetch.
            await queryClient.cancelQueries({ queryKey: repositoriesKeys.list() });
            const previous = queryClient.getQueryData<Repo[]>(repositoriesKeys.list());
            queryClient.setQueryData<Repo[]>(repositoriesKeys.list(), (old) => {
                if (!old) return old;
                return old.map((r) =>
                    r.id === id
                        ? { ...r, status: "pending" as const, progress: 0 }
                        : r,
                );
            });
            return { previous };
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: repositoriesKeys.all });
            showSuccess("Re-indexing started");
        },
        onError: (error, _id, context) => {
            // Roll back optimistic update on failure
            if (context?.previous) {
                queryClient.setQueryData(repositoriesKeys.list(), context.previous);
            }
            const message = (error as ApiError)?.response?.data?.detail || "Failed to trigger re-indexing";
            showError("Error", message);
        },
    });
}

export function useCheckRepoUpdate() {
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: string) => repoService.checkUpdate(id),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: repositoriesKeys.all });
        },
        onError: (error: unknown) => {
            const err = error as ApiError;
            const message = err.response?.data?.detail || "Failed to check for updates";
            showError("Error", message);
        },
    });
}