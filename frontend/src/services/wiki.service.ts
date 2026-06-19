import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { FileTreeResponse, EntityDetail, SearchResults, WikiDocsFullResponse, WikiVersionsResponse } from "@/types/wiki.types";

interface ApiResponse<T> {
  message: string;
  status: number;
  data: T;
}

export const wikiService = {
  async getTree(repoId: string): Promise<FileTreeResponse> {
    const response = await internalApi.get<ApiResponse<FileTreeResponse>>(
      internalEndpoints.wiki.tree(repoId),
    );
    return response.data.data;
  },

  async getEntity(repoId: string, nodeId: string): Promise<EntityDetail> {
    const response = await internalApi.get<ApiResponse<EntityDetail>>(
      internalEndpoints.wiki.entity(repoId, nodeId),
    );
    return response.data.data;
  },

  async getFileEntities(repoId: string, filePath: string): Promise<unknown> {
    const response = await internalApi.get(
      internalEndpoints.wiki.file(repoId, filePath),
    );
    return response.data.data;
  },

  async search(repoId: string, q?: string, type?: string): Promise<SearchResults> {
    const response = await internalApi.get<ApiResponse<SearchResults>>(
      internalEndpoints.wiki.search(repoId, q, type),
    );
    return response.data.data;
  },

  async generateDocs(repoId: string): Promise<{ message: string }> {
    const response = await internalApi.post<ApiResponse<{ message: string }>>(
      internalEndpoints.wiki.generateDocs(repoId),
    );
    return response.data.data;
  },

  async getDocsFull(repoId: string): Promise<WikiDocsFullResponse> {
    const response = await internalApi.get<ApiResponse<WikiDocsFullResponse>>(
      internalEndpoints.wiki.docsFull(repoId),
    );
    return response.data.data;
  },

  async regenerateSection(
    repoId: string,
    sectionSlug: string,
  ): Promise<{ message: string }> {
    const response = await internalApi.post<
      ApiResponse<{ message: string }>
    >(
      internalEndpoints.wiki.regenerateSection(repoId, sectionSlug),
    );
    return response.data.data;
  },

  async getDocVersions(
    repoId: string,
  ): Promise<WikiVersionsResponse> {
    const response = await internalApi.get<ApiResponse<WikiVersionsResponse>>(
      internalEndpoints.wiki.docVersions(repoId),
    );
    return response.data.data;
  },

  async getDocVersion(
    repoId: string,
    version: number,
  ): Promise<WikiDocsFullResponse> {
    const response = await internalApi.get<ApiResponse<WikiDocsFullResponse>>(
      internalEndpoints.wiki.docVersion(repoId, version),
    );
    return response.data.data;
  },
};
