import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuthStore } from "@/stores/auth-store";
import { AuthResponse, LoginRequest, User } from "@/types/auth.types";
import { authService } from "@/services/auth.service";
import { ApiResponse } from "@/types/common.types";
import { showError, showSuccess } from "@/libs/toast";
import { DEFAULT_PAGE_PATH } from "@/config/menu-config";

const authKeys = () => ({
  all: ["auth"] as const,
  login: () => [...authKeys().all, "login"] as const,
});

export const useLogin = () => {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { login, setLoading } = useAuthStore();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (payload: LoginRequest) => {
      return await authService.login(payload);
    },
    onMutate: () => {
      setLoading(true);
    },
    onSuccess: (response: ApiResponse<AuthResponse>) => {
      if (!response.data) {
        showError("Login failed", "Invalid response from server");
        return;
      }

      if (!response.data.user.active) {
        showError(
          "Access Denied",
          "Your account has been blocked. Please contact the administrator.",
        );
        return;
      }

      const user = response.data.user;

      login(
        response.data.token,
        response.data.refresh_token,
        user,
      );
      queryClient.setQueryData(authKeys().login(), user);
      document.cookie = `is_logged=1; path=/; SameSite=Strict`;
      document.cookie = `user_role=${user.role}; path=/; SameSite=Strict`;
      showSuccess("Logged in successfully");

      // Admin users always go to the admin panel.
      if (user.role === "admin") {
        router.push("/admin/dashboard");
        return;
      }

      // Regular users: honour the ?redirect= param, but never into /admin.
      const encoded = searchParams?.get("redirect") || "";
      let redirectPath = DEFAULT_PAGE_PATH;

      try {
        const decoded = decodeURIComponent(encoded);
        if (
          typeof decoded === "string" &&
          decoded.startsWith("/") &&
          !decoded.startsWith("/login") &&
          !decoded.startsWith("/admin") &&
          !decoded.startsWith("http")
        ) {
          redirectPath = decoded;
        }
      } catch { }

      setTimeout(() => {
        router.push(redirectPath);
      }, 100);
    },
    onError: (error: unknown) => {
      const errorMessage =
        typeof error === "object" && error !== null && "message" in error
          ? (error as { message: string }).message
          : "Login failed. Please try again.";
      showError("Login failed", errorMessage);
    },
    onSettled: () => {
      setLoading(false);
    },
  });
};

export const useLogout = () => {
  const router = useRouter();
  const { logout, setLoading } = useAuthStore();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => authService.logout(),
    onMutate: () => {
      setLoading(true);
    },
    onSuccess: () => {
      logout();
      queryClient.clear();
      document.cookie = "is_logged=; path=/; max-age=0; SameSite=Strict";
      document.cookie = "user_role=; path=/; max-age=0; SameSite=Strict";
      showSuccess("Logged out successfully");
      router.push("/login");
    },
    onError: () => {
      showError("Logout failed", "Please try again.");
    },
    onSettled: () => {
      setLoading(false);
    },
  });
};
