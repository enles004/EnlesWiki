import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { ApiResponseWithMetadata } from "@/types/common.types";

export type GitHubRepo = {
  id: number;
  name: string;
  full_name: string;
  html_url: string;
  clone_url: string;
  description: string | null;
  private: boolean;
  default_branch: string;
  language: string | null;
  stargazers_count: number;
};

export type LinkGithubRequest = {
  github_token: string;
};

export type LinkGithubResponse = {
  user_github: {
    id: string;
    user_id: string;
    github_username: string;
    github_email: string | null;
    created_at: string;
    updated_at: string;
  };
};

export const githubService = {
  linkAccount: async (token: string): Promise<LinkGithubResponse> => {
    const response = await internalApi.post<LinkGithubResponse>(
      internalEndpoints.auth.linkGithub,
      { github_token: token }
    );
    return response.data;
  },

  fetchRepositories: async (sync: boolean = false): Promise<GitHubRepo[]> => {
    const response = await internalApi.get<ApiResponseWithMetadata<GitHubRepo[]>>(
      internalEndpoints.github.repos,
      { params: { sync } }
    );
    return response.data.data ?? [];
  },
};
