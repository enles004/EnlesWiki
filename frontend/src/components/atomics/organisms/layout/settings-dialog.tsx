"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import {
  User,
  Palette,
  Bell,
  LogOut,
  Languages,
  Bird,
} from "lucide-react";
import { useLogout } from "@/hooks/use-auth";
import { useMe } from "@/hooks/use-me";
import { useTranslation } from "@/i18n/use-translation";
import { cn } from "@/libs/utils";
import { AccountSection } from "./account-section";
import { LanguageSection } from "./language-section";
import { AppearanceSection } from "./appearance-section";
import { NotificationsSection } from "./notifications-section";

type SettingsSection =
  | "account"
  | "appearance"
  | "language"
  | "notifications";

const SETTINGS_NAV: {
  section: SettingsSection;
  labelKey: string;
  icon: React.ElementType;
}[] = [
  { section: "account", labelKey: "settings.nav.account", icon: User },
  { section: "appearance", labelKey: "settings.nav.appearance", icon: Palette },
  { section: "language", labelKey: "settings.language", icon: Languages },
  { section: "notifications", labelKey: "settings.nav.notifications", icon: Bell },
];

interface SettingsDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function SettingsDialog({ open, onOpenChange }: SettingsDialogProps) {
  const [activeSection, setActiveSection] = useState<SettingsSection>("account");
  const { data: user } = useMe();
  const { mutate: logout } = useLogout();
  const { t } = useTranslation();

  const handleLogout = () => {
    onOpenChange(false);
    logout();
  };

  const sectionLabel = t(SETTINGS_NAV.find((s) => s.section === activeSection)?.labelKey || "settings.title");

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="!flex !flex-col overflow-hidden p-0 rounded-2xl border border-border/60 shadow-2xl h-[min(620px,85vh)] md:max-w-[780px] lg:max-w-[860px]">
        <DialogTitle className="sr-only">{t("settings.title")}</DialogTitle>
        <DialogDescription className="sr-only">
          Customize your settings here.
        </DialogDescription>
        <div className="flex h-full">
          <nav className="hidden md:flex w-[200px] shrink-0 flex-col border-r border-border/40 bg-muted/10">
            <div className="flex items-center gap-2 px-4 pt-5 pb-3">
              <div className="bg-gradient-to-br from-primary to-primary/70 text-primary-foreground flex size-7 items-center justify-center rounded-lg">
                <Bird className="size-3.5" />
              </div>
              <span className="text-sm font-semibold tracking-tight">{t("settings.title")}</span>
            </div>
            <div className="flex-1 min-h-0 overflow-y-auto px-2">
              <div className="flex flex-col gap-0.5 py-1">
                {SETTINGS_NAV.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeSection === item.section;
                  return (
                    <button
                      key={item.section}
                      onClick={() => setActiveSection(item.section)}
                      className={cn(
                        "flex items-center gap-2.5 px-3 py-2 rounded-lg text-[13px] transition-colors cursor-pointer w-full text-left",
                        isActive
                          ? "bg-accent text-foreground font-medium"
                          : "text-muted-foreground hover:text-foreground hover:bg-accent/50"
                      )}
                    >
                      <Icon className="size-4 shrink-0" />
                      {t(item.labelKey)}
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="px-2 pb-3 pt-2 border-t border-border/30">
              <button
                onClick={handleLogout}
                className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-[13px] text-destructive/70 hover:text-destructive hover:bg-destructive/8 transition-colors cursor-pointer w-full text-left"
              >
                <LogOut className="size-4 shrink-0" />
                {t("settings.nav.logout")}
              </button>
            </div>
          </nav>
          <main className="flex-1 min-w-0 flex flex-col overflow-hidden">
            <header className="flex h-12 shrink-0 items-center px-6 border-b border-border/30">
              <span className="text-[13px] font-medium text-muted-foreground">{sectionLabel}</span>
            </header>
            <div className="flex-1 overflow-y-auto scroll-smooth p-6">
              {activeSection === "account" && (
                <AccountSection
                  username={user?.username || ""}
                  email={user?.email || ""}
                />
              )}
              {activeSection === "appearance" && <AppearanceSection />}
              {activeSection === "language" && <LanguageSection />}
              {activeSection === "notifications" && <NotificationsSection />}
            </div>
          </main>
        </div>
      </DialogContent>
    </Dialog>
  );
}
