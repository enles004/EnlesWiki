"use client";
 
import { useMe, meKeys } from "@/hooks/use-me";
import { useAuthStore } from "@/stores/auth-store";
import { showError, showSuccess } from "@/libs/toast";
import * as React from "react";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { useSettingsStore } from "@/stores/settings-store";
import { AppHeader } from "@/components/atomics/organisms/layout/app-header";
import { AppSidebar } from "@/components/atomics/organisms/layout/app-icon-rail";
import { SettingsDialog } from "@/components/atomics/organisms/layout/settings-dialog";
import { CommandPalette } from "@/components/atomics/organisms/layout/command-palette";
import { SidebarProvider, SidebarInset } from "@/components/ui/sidebar";
import { SourcePanelProvider, useSourcePanel } from "@/contexts/source-panel-context";
import { SourcePanel } from "@/components/atomics/organisms/feature/chat/source-panel";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { IngestionDock } from "@/components/feature/ingestion/ingestion-dock";

function AuthenticatedLayoutInner({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const { data: user, isLoading, isError } = useMe();
  const { logout, isHydrated } = useAuthStore();
  const contentWidth = useSettingsStore((s) => s.appearance.contentWidth);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const { sourcePanel, closeSourcePanel, clearHighlight } = useSourcePanel();  const repo = useActiveRepo();
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setCommandPaletteOpen((prev) => !prev);
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (!isHydrated || isLoading) return;
    if (!user) {
      if (!isError) {
        logout();
        router.replace("/login");
      }
      return;
    }
    if (user && !user.active) {
      showError("Account deactivated");
      logout();
      router.push("/login");
      return;
    }
    // Admin users should not be in the regular user interface.
    if (user && user.role === "admin") {
      router.replace("/admin/dashboard");
    }
  }, [user, isLoading, logout, router, isHydrated]);

  const queryClient = useQueryClient();
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const githubStatus = params.get("github");
    if (githubStatus === "connected") {
      showSuccess("GitHub account connected");
      queryClient.invalidateQueries({ queryKey: meKeys.all });
      window.history.replaceState({}, "", window.location.pathname);
    } else if (githubStatus === "error") {
      const errorMessage = params.get("error_message") || "Failed to connect GitHub account";
      showError(decodeURIComponent(errorMessage));
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, [queryClient]);

  if (!isHydrated || user?.role === "admin") {
    return null;
  }

  return (
    <SidebarProvider>
      <AppSidebar onSettingsOpen={() => setSettingsOpen(true)} />
      <SidebarInset className="rounded-tl-xl !bg-transparent h-svh overflow-hidden">
        <div className="flex h-full overflow-hidden">
          <div className="flex-1 min-w-0 flex flex-col">
            <AppHeader />
            <div className="flex-1 min-h-0 overflow-hidden relative">

              <div className="relative z-10 h-full">
                <div className={contentWidth === "fixed" ? "max-w-5xl mx-auto h-full" : "h-full"}>
                  {children}
                </div>
              </div>
            </div>
          </div>
          <SourcePanel
            context={sourcePanel.context}
            open={sourcePanel.open}
            onClose={closeSourcePanel}
            repo={repo}
            query={sourcePanel.query}
            sourceIndex={sourcePanel.sourceIndex}
            highlightCitationIndex={sourcePanel.highlightCitationIndex}
            clearHighlight={clearHighlight}
          />
        </div>
      </SidebarInset>
      <SettingsDialog open={settingsOpen} onOpenChange={setSettingsOpen} />
      <CommandPalette open={commandPaletteOpen} onOpenChange={setCommandPaletteOpen} />
      <IngestionDock />
    </SidebarProvider>
  );
}

export default function AuthenticatedLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <SourcePanelProvider>
      <AuthenticatedLayoutInner>{children}</AuthenticatedLayoutInner>
    </SourcePanelProvider>
  );
}
