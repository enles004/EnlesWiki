import { AuthState, User } from "@/types/auth.types";
import { create } from "zustand";
import {
  createJSONStorage,
  devtools as zustandDevtools,
  persist,
} from "zustand/middleware";

export const useAuthStore = create<AuthState>()(
  zustandDevtools(
    persist(
      (set, get) => ({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        isHydrated: false,

        login: (token: string, refresh_token: string, user: User) => {
          set({
            user,
            isAuthenticated: true,
            isLoading: true,
          });
        },

        logout: () => {
          if (typeof window !== "undefined") {
            localStorage.removeItem("auth-store");
            document.cookie = "is_logged=; path=/; max-age=0; SameSite=Strict";

            Object.keys(localStorage).forEach((key) => {
              if (key.startsWith("auth-")) {
                localStorage.removeItem(key);
              }
            });
          }
          set({
            user: null,
            isAuthenticated: false,
            isLoading: false,
          });
        },

        setLoading: (loading: boolean) => {
          set({ isLoading: loading });
        },

        setHydrated: (hydrated: boolean) => {
          set({ isHydrated: hydrated });
        },

        setIsAuthenticated: (isAuthenticated: boolean) => {
          set({ isAuthenticated: isAuthenticated });
        },
      }),
      {
        name: "auth-store",
        storage: createJSONStorage(() =>
          typeof window !== "undefined"
            ? localStorage
            : {
              getItem: () => null,
              setItem: () => { },
              removeItem: () => { },
            },
        ),
        partialize: (state) => ({
          user: state.user,
        }),
        onRehydrateStorage: () => (state) => {
          state?.setHydrated(true);
          state?.setIsAuthenticated(!!state?.user);
        },
      },
    ),
  ),
);
