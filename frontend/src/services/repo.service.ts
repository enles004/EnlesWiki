import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { ApiResponseWithMetadata } from "@/types/common.types";
import { Repo, CheckRepoUpdateResponse } from "@/types/repo.types";

export type RepoCreate = {
  name: string;
  git_url: string;
  default_branch?: string;
};

export const repoService = {
  async list(): Promise<ApiResponseWithMetadata<Repo[]>> {
    const response = await internalApi.get<ApiResponseWithMetadata<Repo[]>>(internalEndpoints.repos.list);
    return response.data;
  },

  async get(id: string): Promise<Repo> {
    const response = await internalApi.get<Repo>(internalEndpoints.repos.get(id));
    return response.data;
  },

  addFromGithub: async (
    payload: RepoCreate,
  ): Promise<Repo> => {
    const response = await internalApi.post<Repo>(
      internalEndpoints.repos.create,
      payload,
    );
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await internalApi.delete(internalEndpoints.repos.delete(id));
  },

  reindex: async (id: string): Promise<void> => {
    await internalApi.post(internalEndpoints.repos.index(id), { repo_id: id, force: true });
  },

  checkUpdate: async (id: string): Promise<CheckRepoUpdateResponse> => {
    const response = await internalApi.post<CheckRepoUpdateResponse>(internalEndpoints.repos.checkUpdate(id));
    return response.data;
  },
};
