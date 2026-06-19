import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { githubService, GitHubRepo } from "@/services/github.service";
import { meKeys } from "./use-me";
import { repositoriesKeys } from "./use-repositories";
import { chatSessionsKeys } from "./use-chat-sessions";
import { showError, showSuccess } from "@/libs/toast";
import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";

interface ApiError {
    response?: {
        data?: {
            detail?: string;
        };
    };
}

export const githubReposKeys = {
    all: ["github-repos"] as const,
    list: () => [...githubReposKeys.all, "list"] as const,
};

export const useGithubRepos = (enabled: boolean = true) => {
    return useQuery({
        queryKey: githubReposKeys.list(),
        queryFn: async (): Promise<GitHubRepo[]> => {
            return githubService.fetchRepositories();
        },
        enabled,
        staleTime: 5 * 60 * 1000,
        retry: 1,
    });
};

export const useLinkGitHubAccount = () => {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: async (token: string) => {
            await githubService.linkAccount(token);
            return token;
        },
        onSuccess: (token) => {
            localStorage.setItem("github_token", token);
            queryClient.invalidateQueries({ queryKey: meKeys.all });
            queryClient.invalidateQueries({ queryKey: githubReposKeys.all });
            showSuccess("GitHub account linked successfully");
        },
        onError: (error: unknown) => {
            const err = error as ApiError;
            const message = err.response?.data?.detail || "Failed to link GitHub account";
            showError("Error", message);
        },
    });
};

export const useUnlinkGitHubAccount = () => {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: async () => {
            await internalApi.delete(internalEndpoints.auth.unlinkGithub);
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: meKeys.all });
            queryClient.invalidateQueries({ queryKey: githubReposKeys.all });
            queryClient.invalidateQueries({ queryKey: repositoriesKeys.all });
            queryClient.invalidateQueries({ queryKey: chatSessionsKeys.all });
            showSuccess("GitHub account disconnected");
        },
        onError: (error: unknown) => {
            const err = error as ApiError;
            const message = err.response?.data?.detail || "Failed to unlink GitHub account";
            showError("Error", message);
        },
    });
};

export const useSyncGithubRepos = () => {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: () => githubService.fetchRepositories(true),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: githubReposKeys.all });
            showSuccess("GitHub repositories synchronized");
        },
        onError: (error: unknown) => {
            const err = error as ApiError;
            const message = err.response?.data?.detail || "Failed to sync GitHub repositories";
            showError("Error", message);
        },
    });
};