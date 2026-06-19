import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { useAuthStore } from "@/stores/auth-store";

export const internalApi = axios.create({
  baseURL: process.env.NEXT_APP_API_URL,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

let refreshTokenPromise: Promise<void> | null = null;

internalApi.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
    };
    if (error.response?.status === 403) {
      if (typeof window !== "undefined") {
        window.location.href = "/";
      }
      return Promise.reject(error);
    }

    if (error.response?.status === 401 && !originalRequest._retry) {
      const url = originalRequest.url || "";
      if (
        url.includes("/api/auth/login") ||
        url.includes("/api/auth/refresh")
      ) {
        return Promise.reject(error);
      }

      if (refreshTokenPromise) {
        await refreshTokenPromise;
        return internalApi.request(originalRequest);
      }

      originalRequest._retry = true;
      refreshTokenPromise = internalApi
        .post(internalEndpoints.auth.refresh)
        .then(() => {
          refreshTokenPromise = null;
        })
        .catch((refreshError) => {
          refreshTokenPromise = null;
          // Clear auth store on refresh failure to stop loops
          useAuthStore.getState().logout();

          if (typeof window !== "undefined") {
            const publicPaths = ["/", "/login", "/forgot_password"];
            if (!publicPaths.includes(window.location.pathname)) {
              window.location.href = "/login";
            }
          }
          throw refreshError;
        });
      await refreshTokenPromise;
      return internalApi.request(originalRequest);
    }
    return Promise.reject(error);
  },
);
