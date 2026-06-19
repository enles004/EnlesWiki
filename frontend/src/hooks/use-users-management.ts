
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { adminService, AdminUser } from "@/services/admin.service";
import { toast } from "sonner";
import { keepPreviousData } from "@tanstack/react-query";

export function useAdminUsers(
      page: number,
      page_size: number,
      search: string,
      status_account?: boolean,
      status_github_linked?: boolean
) {
      const {
            data: response,
            isLoading,
            isError,
      } = useQuery({
            queryKey: ["admin-users", page, page_size, search, status_account, status_github_linked],
            queryFn: () => {
                  console.log("[useAdminUsers] calling getUsers with:", { page, page_size, search, status_account, status_github_linked });
                  return adminService.getUsers(page, page_size, search, status_account, status_github_linked);
            },
            placeholderData: keepPreviousData,
      });

      return {
            users: response?.data?.data || [],
            totalPages: response?.data?.metadata?.total_pages || 1,
            totalItems: response?.data?.metadata?.total || 0,
            isLoading,
            isError,
      };
}

export function useToggleUserStatus() {
      const queryClient = useQueryClient();

      return useMutation({
            mutationFn: ({ id, active }: { id: string; active: boolean }) =>
                  adminService.toggleStatus(id, active),
            onSuccess: () => {
                  queryClient.invalidateQueries({ queryKey: ["admin-users"] });
                  toast.success("User status updated");
            },
            onError: () => {
                  toast.error("Failed to update status");
            },
      });
}

export function useCreateUser() {
      const queryClient = useQueryClient();

      return useMutation({
            mutationFn: (data: any) => adminService.createUser(data),
            onSuccess: () => {
                  queryClient.invalidateQueries({ queryKey: ["admin-users"] });
                  toast.success("User created successfully");
            },
            onError: (error: any) => {
                  toast.error(error.response?.data?.error?.base_error?.message || "Failed to create user");
            },
      });
}

export function useDeleteUser() {
      const queryClient = useQueryClient();

      return useMutation({
            mutationFn: (userId: string) => adminService.deleteUser(userId),
            onSuccess: () => {
                  queryClient.invalidateQueries({ queryKey: ["admin-users"] });
                  toast.success("User removed successfully");
            },
            onError: () => {
                  toast.error("Failed to remove user");
            },
      });
}
