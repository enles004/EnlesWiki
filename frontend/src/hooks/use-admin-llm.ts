import { useQuery } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";

export function useLLMUsage(params?: { purpose?: string; user_id?: string; repo_id?: string; page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ["admin-llm-usage", params],
    queryFn: () => adminService.getLLMUsage(params),
    placeholderData: (prev: any) => prev,
  });
}

export function useLLMUsageSummary(params?: { date_from?: string; date_to?: string }) {
  return useQuery({
    queryKey: ["admin-llm-summary", params],
    queryFn: () => adminService.getLLMUsageSummary(),
  });
}
