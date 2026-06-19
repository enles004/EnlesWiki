"use client";

import { LogOut, Settings, Moon, Sun, User } from "lucide-react";
import { useThemeTransition } from "@/hooks/use-theme-transition";
import { useState } from "react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  SidebarMenu,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar";
import { useLogout } from "@/hooks/use-auth";
import { useTranslation } from "@/i18n/use-translation";
import { SettingsDialog } from "./settings-dialog";

export function NavUser({
  user,
  onOpenSettings,
}: {
  user: {
    name: string;
    email: string;
    avatar: string;
  };
  /** Override the Settings item action (e.g. admin opens AdminSettingsDialog). */
  onOpenSettings?: () => void;
}) {
  const { isMobile } = useSidebar();
  const { mutate: logout, isPending } = useLogout();
  const { theme, setTheme } = useThemeTransition();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const { t } = useTranslation();

  const toggleTheme = (e: React.MouseEvent) => {
    setTheme(theme === "dark" ? "light" : "dark", e);
  };

  return (
    <>
    {!onOpenSettings && (
      <SettingsDialog open={settingsOpen} onOpenChange={setSettingsOpen} />
    )}
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <div className="flex items-center justify-center w-full">
              <button className="flex items-center justify-center size-8 rounded-xl border border-border/40 bg-card/45 text-muted-foreground hover:text-foreground cursor-pointer transition-all hover:bg-muted/30">
                <User className="size-4" />
              </button>
            </div>
          </DropdownMenuTrigger>
          <DropdownMenuContent
            className="w-(--radix-dropdown-menu-trigger-width) min-w-56 rounded-xl border-border/50 bg-popover/95 backdrop-blur-sm shadow-lg"
            side={isMobile ? "bottom" : "right"}
            align="end"
            sideOffset={8}
          >
            <DropdownMenuLabel className="p-0 font-normal">
              <div className="flex items-center gap-3 px-2 py-2 text-left text-sm">
                <div className="flex size-9 items-center justify-center rounded-lg border border-border/30 bg-muted text-muted-foreground">
                  <User className="size-4.5" />
                </div>
                <div className="grid flex-1 text-left text-sm leading-tight">
                  <span className="truncate font-semibold">{user.name}</span>
                  <span className="truncate text-xs text-muted-foreground">{user.email}</span>
                </div>
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator className="bg-border/50" />
            <DropdownMenuGroup>
              <DropdownMenuItem onClick={(e) => toggleTheme(e)} className="cursor-pointer rounded-lg focus:bg-primary/10 focus:text-primary">
                {theme === "dark" ? (
                  <>
                    <Sun className="h-4 w-4 text-amber-500" />
                    <span>{t("navUser.lightMode")}</span>
                  </>
                ) : (
                  <>
                    <Moon className="h-4 w-4 text-indigo-500" />
                    <span>{t("navUser.darkMode")}</span>
                  </>
                )}
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={() => (onOpenSettings ? onOpenSettings() : setSettingsOpen(true))}
                className="cursor-pointer rounded-lg focus:bg-primary/10 focus:text-primary"
              >
                <Settings className="h-4 w-4" />
                <span>{t("navUser.settings")}</span>
              </DropdownMenuItem>
            </DropdownMenuGroup>
            <DropdownMenuSeparator className="bg-border/50" />
            <DropdownMenuItem
              onClick={() => logout()}
              disabled={isPending}
              className="cursor-pointer text-destructive focus:text-destructive focus:bg-destructive/10 rounded-lg"
            >
              <LogOut className="h-4 w-4" />
              {isPending ? t("navUser.loggingOut") : t("navUser.logOut")}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarMenuItem>
    </SidebarMenu>
    </>
  );
}
