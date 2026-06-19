"use client";

import { useState } from "react";
import { Bell, Info, AlertTriangle, CheckCheck } from "lucide-react";
import { useTranslation } from "@/i18n/use-translation";
import { SectionHeader } from "./settings-shared";
import { useNotifications } from "@/hooks/use-notifications";
import { cn } from "@/libs/utils";

const TYPE_ICONS: Record<string, React.ElementType> = {
  system: Info,
  admin: Bell,
  indexing: Info,
  error: AlertTriangle,
};

export function NotificationsSection() {
  const { t } = useTranslation();
  const { notifications, unreadCount, markAsRead, loading } = useNotifications();
  const [tab, setTab] = useState<"all" | "unread">("all");

  const filtered = tab === "unread"
    ? notifications.filter((n) => !n.is_read)
    : notifications;

  return (
    <div className="space-y-6">
      <SectionHeader
        title={
          <span className="flex items-center gap-2">
            {t("settings.notifications.title")}
            {unreadCount > 0 && (
              <span className="inline-flex items-center justify-center min-w-[20px] h-5 px-1.5 rounded-full bg-primary text-primary-foreground text-[11px] font-medium leading-none">
                {unreadCount}
              </span>
            )}
          </span>
        }
        description={t("settings.notifications.description")}
      />

      <div className="flex items-center gap-1 bg-muted/60 rounded-lg p-1 w-fit">
        {(["all", "unread"] as const).map((tabKey) => (
          <button
            key={tabKey}
            onClick={() => setTab(tabKey)}
            className={cn(
              "px-3 py-1.5 rounded-md text-[13px] font-medium transition-colors cursor-pointer",
              tab === tabKey
                ? "bg-background shadow-sm text-foreground"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            {tabKey === "all"
              ? t("settings.notifications.tabAll")
              : t("settings.notifications.tabUnread")}
          </button>
        ))}
      </div>

      <div className="space-y-1 max-h-[400px] overflow-y-auto">
        {loading && (
          <div className="flex items-center justify-center py-12 text-muted-foreground">
            <div className="text-[13px]">{t("common.loading")}</div>
          </div>
        )}
        {!loading && filtered.length === 0 && (
          <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
            <Bell className="size-10 mb-3 opacity-20" />
            <p className="text-[13px]">{t("settings.notifications.empty")}</p>
          </div>
        )}
        {filtered.map((notif) => {
          const Icon = TYPE_ICONS[notif.type] || Bell;
          return (
            <button
              key={notif.id}
              onClick={() => !notif.is_read && markAsRead(notif.id)}
              className={cn(
                "w-full text-left flex items-start gap-3 px-3 py-3 rounded-lg transition-colors cursor-pointer",
                notif.is_read
                  ? "opacity-60 hover:opacity-80"
                  : "bg-accent/30 hover:bg-accent/50"
              )}
            >
              <Icon className="size-4 mt-0.5 shrink-0 text-muted-foreground" />
              <div className="min-w-0 flex-1">
                <div className="text-[13px] font-medium">{notif.title}</div>
                {notif.body && (
                  <div className="text-[12px] text-muted-foreground mt-0.5 line-clamp-2">{notif.body}</div>
                )}
                <div className="text-[11px] text-muted-foreground/60 mt-1">
                  {new Date(notif.created_at).toLocaleDateString(undefined, {
                    month: "short",
                    day: "numeric",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </div>
              </div>
              {notif.is_read && (
                <CheckCheck className="size-3.5 mt-1 text-muted-foreground/40 shrink-0" />
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
