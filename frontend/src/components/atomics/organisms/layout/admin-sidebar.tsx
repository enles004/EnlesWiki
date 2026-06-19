"use client";

import * as React from "react";
import {
  Users,
  Bot,
  LayoutDashboard,
  Code2,
  Brain,
  MessageSquare,
  Bell,
  ScrollText,
} from "lucide-react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import { useMe } from "@/hooks/use-me";
import { useTranslation } from "@/i18n/use-translation";

import { NavUser } from "@/components/atomics/organisms/layout/nav-user";
import { TeamSwitcher } from "@/components/team-switcher";
import { AdminSettingsDialog } from "@/components/atomics/organisms/layout/admin-settings-dialog";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "@/components/ui/sidebar";

const adminData = {
  teams: [
    {
      name: "EnlesWiki Admin",
      logo: Bot,
      plan: "Superadmin",
    },
  ],
};

type NavItem = {
  title: string;
  url: string;
  icon: React.ElementType;
};

const systemGroup: NavItem[] = [
  { title: "admin.sidebar.dashboard", url: "/admin/dashboard", icon: LayoutDashboard },
  { title: "admin.sidebar.repositories", url: "/admin/repositories", icon: Code2 },
  { title: "admin.sidebar.llmManagement", url: "/admin/llm-usage", icon: Brain },
];

const userGroup: NavItem[] = [
  { title: "admin.sidebar.users", url: "/admin/users", icon: Users },
  { title: "admin.sidebar.chatFeedback", url: "/admin/chat-feedback", icon: MessageSquare },
  { title: "admin.sidebar.notifications", url: "/admin/notifications", icon: Bell },
  { title: "admin.sidebar.auditLog", url: "/admin/audit-log", icon: ScrollText },
];

function NavGroup({ label, items }: { label: string; items: NavItem[] }) {
  const pathname = usePathname();
  const { t } = useTranslation();
  
  return (
    <div className="px-3">
      <div className="mb-1 px-1 text-xs font-medium text-muted-foreground/60 uppercase tracking-wider">
        {t(label)}
      </div>
      <SidebarMenu>
        {items.map((item) => {
          const isActive = pathname === item.url;
          return (
            <SidebarMenuItem key={item.title}>
              <SidebarMenuButton asChild isActive={isActive} className="font-medium cursor-pointer">
                <Link href={item.url}>
                  <item.icon className="size-4" />
                  <span>{t(item.title)}</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          );
        })}
      </SidebarMenu>
    </div>
  );
}

export function AdminSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const { data: user } = useMe();
  const [settingsOpen, setSettingsOpen] = React.useState(false);

  const userObject = user
    ? {
        name: user.username || user.email.split("@")[0],
        email: user.email,
        avatar: "/avatars/default.jpg",
      }
    : { name: "Admin", email: "admin@example.com", avatar: "/avatars/default.jpg" };

  return (
    <Sidebar variant="floating" {...props}>
      <SidebarHeader className="p-4 gap-4">
        <TeamSwitcher teams={adminData.teams} />
      </SidebarHeader>

      <SidebarContent className="px-2 space-y-6">
        <NavGroup label="admin.sidebar.systemManagement" items={systemGroup} />
        <NavGroup label="admin.sidebar.userManagement" items={userGroup} />
      </SidebarContent>

      <SidebarFooter className="p-4 border-t border-border">
        <NavUser user={userObject} onOpenSettings={() => setSettingsOpen(true)} />
      </SidebarFooter>
      <SidebarRail />

      <AdminSettingsDialog open={settingsOpen} onOpenChange={setSettingsOpen} />
    </Sidebar>
  );
}
