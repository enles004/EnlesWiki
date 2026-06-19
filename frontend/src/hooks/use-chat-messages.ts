import { useQuery } from "@tanstack/react-query";
import { chatService } from "@/services/chat.service";
import { ChatMessage } from "@/types/chat.types";

export const chatKeys = {
      all: ["chat"] as const,
      messages: (sessionId: string) => [...chatKeys.all, "messages", sessionId] as const,
};

export function useChatMessages(sessionId: string | undefined) {
      return useQuery({
            queryKey: sessionId ? chatKeys.messages(sessionId) : [],
            queryFn: async () => {
                  if (!sessionId) return [];
                  return chatService.getMessages(sessionId);
            },
            enabled: !!sessionId,
            staleTime: 1000 * 60 * 5, // 5 minutes
      });
}
