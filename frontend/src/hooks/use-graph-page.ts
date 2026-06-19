import { useQuery } from "@tanstack/react-query";
import { graphService } from "@/services/graph.service";

export function useGraphData(repoId: string | null) {
  return useQuery({
    queryKey: ["graph", "full", repoId],
    queryFn: () => graphService.getGraph(repoId!),
    enabled: !!repoId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useGraphStats(repoId: string | null) {
  return useQuery({
    queryKey: ["graph", "stats", repoId],
    queryFn: () => graphService.getStats(repoId!),
    enabled: !!repoId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useGraphPaths(repoId: string | null, from: string | null, to: string | null) {
  return useQuery({
    queryKey: ["graph", "paths", repoId, from, to],
    queryFn: () => graphService.getPaths(repoId!, from!, to!),
    enabled: !!repoId && !!from && !!to,
    staleTime: 5 * 60 * 1000,
  });
}

export function useGraphImpact(repoId: string | null, node: string | null, depth: number = 2) {
  return useQuery({
    queryKey: ["graph", "impact", repoId, node, depth],
    queryFn: () => graphService.getImpact(repoId!, node!, depth),
    enabled: !!repoId && !!node,
    staleTime: 5 * 60 * 1000,
  });
}

export function useGraphCircular(repoId: string | null) {
  return useQuery({
    queryKey: ["graph", "circular", repoId],
    queryFn: () => graphService.getCircular(repoId!),
    enabled: !!repoId,
    staleTime: 5 * 60 * 1000,
  });
}
