import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";
import { toast } from "sonner";
import { keepPreviousData } from "@tanstack/react-query";

export function useAdminChatSessions(params?: { user_id?: string; repo_id?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ["admin-chat-sessions", params],
    queryFn: () => adminService.getChatSessions(params),
    placeholderData: keepPreviousData,
  });
}

export function useChatSessionMessages(sessionId: string | null) {
  return useQuery({
    queryKey: ["admin-chat-messages", sessionId],
    queryFn: () => adminService.getChatSessionMessages(sessionId!),
    enabled: !!sessionId,
  });
}

export function useDeleteChatSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (sessionId: string) => adminService.deleteChatSession(sessionId),
    onSuccess: () => {
      toast.success("Chat session deleted");
      queryClient.invalidateQueries({ queryKey: ["admin-chat-sessions"] });
    },
    onError: () => toast.error("Failed to delete chat session"),
  });
}
