import { useQuery } from "@tanstack/react-query";
import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { useAuthStore } from "@/stores/auth-store";
import { User } from "@/types/auth.types";
import { ApiResponse } from "@/types/common.types";

export const meKeys = {
      all: ["me"] as const,
      detail: () => [...meKeys.all, "detail"] as const,
};

export const useMe = () => {
      const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
      return useQuery({
            queryKey: meKeys.detail(),
            queryFn: async (): Promise<User | null> => {
                  const response = await internalApi.get<ApiResponse<User>>(
                        internalEndpoints.users.me
                  );
                  return response.data.data ?? null;
            },
            staleTime: 5 * 60 * 1000,
            retry: false,
            enabled: isAuthenticated,
      });
};
