import { useQuery } from "@tanstack/react-query";
import { wikiService } from "@/services/wiki.service";
import { useWikiStore } from "@/stores/wiki-store";

export const wikiKeys = {
  tree: (repoId: string) => ["wiki", "tree", repoId] as const,
  entity: (repoId: string, nodeId: string) =>
    ["wiki", "entity", repoId, nodeId] as const,
  search: (repoId: string, q?: string, type?: string) =>
    ["wiki", "search", repoId, q, type] as const,
};

export function useWikiTree(repoId: string | null) {
  const setFileTree = useWikiStore((s) => s.setFileTree);

  return useQuery({
    queryKey: wikiKeys.tree(repoId ?? ""),
    queryFn: async () => {
      if (!repoId) return null;
      const response = await wikiService.getTree(repoId);
      setFileTree(response.tree);
      return response;
    },
    enabled: !!repoId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useEntityDetail(repoId: string | null, nodeId: string | null) {
  return useQuery({
    queryKey: wikiKeys.entity(repoId ?? "", nodeId ?? ""),
    queryFn: async () => {
      if (!repoId || !nodeId) return null;
      return wikiService.getEntity(repoId, nodeId);
    },
    enabled: !!repoId && !!nodeId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useEntitySearch(
  repoId: string | null,
  query: string,
  type?: string,
) {
  return useQuery({
    queryKey: wikiKeys.search(repoId ?? "", query, type),
    queryFn: async () => {
      if (!repoId || !query.trim()) return { results: [] };
      return wikiService.search(repoId, query, type);
    },
    enabled: !!repoId && query.trim().length > 0,
    staleTime: 30 * 1000,
  });
}

export const wikiDocKeys = {
  full: (repoId: string) => ["wiki-docs", "full", repoId] as const,
};

export function useWikiDocsFull(repoId: string | null) {
  return useQuery({
    queryKey: wikiDocKeys.full(repoId ?? ""),
    queryFn: async () => {
      if (!repoId) return null;
      return wikiService.getDocsFull(repoId);
    },
    enabled: !!repoId,
    staleTime: 10 * 60 * 1000,
  });
}
