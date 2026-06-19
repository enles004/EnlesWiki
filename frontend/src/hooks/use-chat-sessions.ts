import { useQuery, useMutation, useQueryClient, useInfiniteQuery } from "@tanstack/react-query";
import { chatService } from "@/services/chat.service";
import { SessionHistory } from "@/types/chat.types";
import { showError, showSuccess } from "@/libs/toast";

export const chatSessionsKeys = {
      all: ["chat-sessions"] as const,
      list: (repoId: string) => [...chatSessionsKeys.all, "list", repoId] as const,
};

export function useChatSessions(repoId?: string) {
      return useInfiniteQuery({
            queryKey: chatSessionsKeys.list(repoId || ""),
            queryFn: async ({ pageParam = 1 }): Promise<SessionHistory[]> => {
                  if (!repoId) return [];
                  return await chatService.getSessions(repoId, pageParam);
            },
            getNextPageParam: (lastPage: SessionHistory[], allPages: SessionHistory[][]) => {
                  if (lastPage.length < 20) {
                        return undefined;
                  }
                  return allPages.length + 1;
            },
            initialPageParam: 1,
            enabled: !!repoId,
            staleTime: 5 * 60 * 1000,
      });
}

export function useDeleteChatSession() {
      const queryClient = useQueryClient();

      return useMutation({
            mutationFn: (sessionId: string) => chatService.deleteSession(sessionId),
            onSuccess: (_, sessionId) => {
                  queryClient.invalidateQueries({ queryKey: chatSessionsKeys.all });
                  showSuccess("Session deleted successfully");
            },
            onError: () => {
                  showError("Failed to delete session");
            },
      });
}
