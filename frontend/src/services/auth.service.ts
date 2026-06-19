import { AuthResponse, LoginRequest } from "@/types/auth.types";
import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { ApiResponse } from "@/types/common.types";

export const authService = {
  async login(payload: LoginRequest): Promise<ApiResponse<AuthResponse>> {
    const response = await internalApi.post<ApiResponse<AuthResponse>>(
      internalEndpoints.auth.login,
      payload,
    );

    return response.data;
  },

  async logout(): Promise<ApiResponse<null>> {
    const response = await internalApi.post<ApiResponse<null>>(
      internalEndpoints.auth.logout,
    );
    return response.data;
  },
};
