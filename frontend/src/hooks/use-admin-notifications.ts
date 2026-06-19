import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";
import { toast } from "sonner";

export function useCreateNotification() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { title: string; body?: string; type?: string; user_id?: string; template?: string }) =>
      adminService.createNotification(data),
    onSuccess: () => {
      toast.success("Notification sent");
      queryClient.invalidateQueries({ queryKey: ["admin-notifications"] });
    },
    onError: () => toast.error("Failed to send notification"),
  });
}

export function useAdminNotifications(params: { page: number; page_size: number }) {
  return useQuery({
    queryKey: ["admin-notifications", params],
    queryFn: () => adminService.getNotifications(params),
    placeholderData: (prev: any) => prev,
  });
}

