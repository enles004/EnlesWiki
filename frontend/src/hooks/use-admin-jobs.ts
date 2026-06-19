import { useQuery } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";
import { keepPreviousData } from "@tanstack/react-query";

export function useAdminJobs(params?: { status?: string; repo_id?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ["admin-jobs", params],
    queryFn: () => adminService.getJobs(params),
    refetchInterval: (query: any) => {
      const items = query.state.data?.data?.data?.items || [];
      const hasRunning = items.some((j: any) => j.status === "running" || j.status === "pending");
      return hasRunning ? 5000 : false;
    },
    placeholderData: keepPreviousData,
  });
}
