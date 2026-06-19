import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { GraphData, GraphStats, PathData, ImpactData, CircularData } from "@/types/graph.types";

export const graphService = {
  async getGraph(repoId: string): Promise<GraphData> {
    const response = await internalApi.get<GraphData>(
      internalEndpoints.graph.full(repoId),
    );
    return response.data;
  },

  async getStats(repoId: string): Promise<GraphStats> {
    const response = await internalApi.get<GraphStats>(
      internalEndpoints.graph.stats(repoId),
    );
    return response.data;
  },

  async getPaths(repoId: string, from: string, to: string): Promise<PathData> {
    const response = await internalApi.get<PathData>(
      internalEndpoints.graph.paths(repoId, from, to),
    );
    return response.data;
  },

  async getImpact(repoId: string, node: string, depth: number): Promise<ImpactData> {
    const response = await internalApi.get<ImpactData>(
      internalEndpoints.graph.impact(repoId, node, depth),
    );
    return response.data;
  },

  async getCircular(repoId: string): Promise<CircularData> {
    const response = await internalApi.get<CircularData>(
      internalEndpoints.graph.circular(repoId),
    );
    return response.data;
  },
};
