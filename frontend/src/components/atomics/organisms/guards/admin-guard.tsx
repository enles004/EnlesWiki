"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useMe } from "@/hooks/use-me";
import { useAuthStore } from "@/stores/auth-store";
import { Loader2 } from "lucide-react";

interface AdminGuardProps {
  children: React.ReactNode;
}

export function AdminGuard({ children }: AdminGuardProps) {
  const router = useRouter();
  const { isHydrated, isAuthenticated } = useAuthStore();
  const { data: user, isLoading, isError } = useMe();

  useEffect(() => {
    if (!isHydrated) return;
    if (isAuthenticated && isLoading) return;

    if (!isAuthenticated || (!user && !isError)) {
      if (!isAuthenticated || (!user && !isError)) {
        useAuthStore.getState().logout();
      }
      router.replace("/login");
      return;
    }
    if (!user) {
      return;
    }
    // Authenticated but not admin → send to user home
    if (user.role !== "admin") {
      router.replace("/search");
    }
  }, [user, isLoading, router, isHydrated, isAuthenticated]);

  if (!isHydrated || (isAuthenticated && isLoading)) {
    return (
      <div className="flex items-center justify-center h-screen" style={{ background: "var(--background)" }}>
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-6 w-6 animate-spin" style={{ color: "var(--muted-foreground)" }} />
          <p className="text-xs tracking-widest uppercase" style={{ fontFamily: "ui-monospace, monospace", color: "var(--muted-foreground)" }}>
            Verifying access
          </p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated || !user || user.role !== "admin") {
    return (
      <div className="flex items-center justify-center h-screen" style={{ background: "var(--background)" }}>
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-6 w-6 animate-spin" style={{ color: "var(--muted-foreground)" }} />
          <p className="text-xs tracking-widest uppercase" style={{ fontFamily: "ui-monospace, monospace", color: "var(--muted-foreground)" }}>
            Redirecting
          </p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
