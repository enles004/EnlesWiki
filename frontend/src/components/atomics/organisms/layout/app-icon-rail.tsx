"use client";

import * as React from "react";
import { Plus, MessageSquare, Trash2, Bird, Settings, PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";

import { SIDEBAR_CONFIG } from "@/config/sidebar";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useChatSessions, useDeleteChatSession } from "@/hooks/use-chat-sessions";
import { buildRepoUrl } from "@/libs/utils";

function formatTimeAgo(dateStr: string): string {
  const now = Date.now();
  const then = new Date(dateStr).getTime();
  const diffMs = now - then;
  const mins = Math.floor(diffMs / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return new Date(dateStr).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function groupSessionsByTime(sessions: { id: string; title: string; created_at: string }[]) {
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterday = new Date(today.getTime() - 86400000);
  const weekAgo = new Date(today.getTime() - 7 * 86400000);

  const groups: { label: string; items: typeof sessions }[] = [
    { label: "Today", items: [] },
    { label: "Yesterday", items: [] },
    { label: "Previous 7 days", items: [] },
    { label: "Older", items: [] },
  ];

  for (const s of sessions) {
    const d = new Date(s.created_at);
    if (d >= today) groups[0].items.push(s);
    else if (d >= yesterday) groups[1].items.push(s);
    else if (d >= weekAgo) groups[2].items.push(s);
    else groups[3].items.push(s);
  }

  return groups.filter((g) => g.items.length > 0);
}

interface AppSidebarProps {
  onSettingsOpen: () => void;
}

export function AppSidebar({ onSettingsOpen }: AppSidebarProps) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeRepo = useActiveRepo();
  const [birdHovered, setBirdHovered] = React.useState(false);

  const isActive = (url: string) => pathname === url || pathname.startsWith(url + "/");

  const { data, isLoading, fetchNextPage, hasNextPage, isFetchingNextPage } = useChatSessions(activeRepo?.id);
  const deleteMutation = useDeleteChatSession();
  const sessions = data?.pages.flat() ?? [];
  const { toggleSidebar, state } = useSidebar();
  const currentSessionId = searchParams.get("session");
  const grouped = groupSessionsByTime(sessions);

  const handleNewChat = () => {
    if (activeRepo) router.push(buildRepoUrl("/search", activeRepo.name));
  };

  const handleSelectSession = (sessionId: string) => {
    if (activeRepo) router.push(buildRepoUrl("/search", activeRepo.name, { session: sessionId }));
  };

  const handleDelete = (e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation();
    deleteMutation.mutate(sessionId);
    if (currentSessionId === sessionId && activeRepo) {
      router.push(buildRepoUrl("/search", activeRepo.name));
    }
  };

  return (
    <Sidebar collapsible="icon" variant="floating" className="border-r-0">
      {/* Header: logo + close sidebar */}
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem className="relative">
            <SidebarMenuButton
              size="lg"
              onClick={state === "collapsed" ? toggleSidebar : handleNewChat}
              disabled={state === "expanded" && !activeRepo}
              tooltip={state === "collapsed" ? "Expand sidebar" : undefined}
              onMouseEnter={() => setBirdHovered(true)}
              onMouseLeave={() => setBirdHovered(false)}
              className="hover:bg-transparent active:bg-transparent data-[active=true]:bg-transparent"
            >
              <div className="flex size-8 items-center justify-center rounded-full bg-primary/10 shrink-0">
                {birdHovered && state === "collapsed" ? (
                  <PanelLeftOpen className="size-4 text-primary" />
                ) : (
                  <Bird className="size-4 text-primary" />
                )}
              </div>
              <span className="font-semibold text-sm group-data-[collapsible=icon]:hidden">EnlesWiki</span>
            </SidebarMenuButton>
            <Button
              variant="ghost"
              size="icon"
              className="absolute right-1 top-1/2 -translate-y-1/2 size-7 z-10 cursor-pointer group-data-[collapsible=icon]:hidden"
              onClick={(e) => { e.stopPropagation(); toggleSidebar(); }}
            >
              <PanelLeftClose className="size-4" />
            </Button>
          </SidebarMenuItem>
        </SidebarMenu>

        {/* Nav */}
        <SidebarMenu>
          {SIDEBAR_CONFIG.navMain.map((item) => {
            if (item.requiresRepo && !activeRepo) return null;
            const Icon = item.icon;
            const active = isActive(item.url);
            return (
              <SidebarMenuItem key={item.url}>
                <SidebarMenuButton
                  tooltip={item.title}
                  isActive={active}
                  onClick={() => {
                    if (item.requiresRepo && activeRepo) {
                      router.push(buildRepoUrl(item.url, activeRepo.name));
                    } else {
                      router.push(item.url);
                    }
                  }}
                >
                  <Icon className="size-4" />
                  <span>{item.title}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            );
          })}
        </SidebarMenu>
      </SidebarHeader>

      {/* Chat sessions - hidden when collapsed */}
      <SidebarContent className="group-data-[collapsible=icon]:hidden overflow-x-hidden">
        <SidebarGroup>
          <SidebarGroupLabel>Chats</SidebarGroupLabel>
          <SidebarMenu className="mb-2">
            <SidebarMenuItem>
              <SidebarMenuButton onClick={handleNewChat} disabled={!activeRepo}>
                <Plus className="size-4" />
                <span>New Chat</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
          <SidebarGroupContent>
            {isLoading ? (
              <div className="space-y-1.5 px-2">
                {[1, 2, 3, 4].map((i) => (
                  <div key={i} className="h-7 rounded-md bg-sidebar-accent/50 animate-pulse" />
                ))}
              </div>
            ) : !activeRepo ? (
              <p className="px-2 py-4 text-xs text-sidebar-foreground/40 italic text-center">
                Select a repository
              </p>
            ) : sessions.length === 0 ? (
              <div className="flex flex-col items-center py-6 gap-2">
                <MessageSquare className="size-4 text-sidebar-foreground/20" />
                <p className="text-xs text-sidebar-foreground/30">No conversations yet</p>
              </div>
            ) : (
              <div className="space-y-3">
                {grouped.map((group) => (
                  <div key={group.label}>
                    <p className="px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-sidebar-foreground/40">
                      {group.label}
                    </p>
                    <SidebarMenu>
                      {group.items.map((session) => {
                        const isActiveSession = currentSessionId === session.id;
                        return (
                          <SidebarMenuItem key={session.id}>
                            <SidebarMenuButton
                              isActive={isActiveSession}
                              onClick={() => handleSelectSession(session.id)}
                              className="group/session h-auto py-2"
                            >
                              <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                                <span className="truncate text-[13px] leading-tight">
                                  {session.title || "Untitled"}
                                </span>
                                <span className="text-[11px] text-sidebar-foreground/40">
                                  {formatTimeAgo(session.created_at)}
                                </span>
                              </div>
                              <span
                                role="button"
                                tabIndex={-1}
                                onClick={(e) => handleDelete(e, session.id)}
                                className="opacity-0 group-hover/session:opacity-100 p-1 rounded-md hover:bg-destructive/15 hover:text-destructive transition-all cursor-pointer"
                              >
                                <Trash2 className="size-3" />
                              </span>
                            </SidebarMenuButton>
                          </SidebarMenuItem>
                        );
                      })}
                    </SidebarMenu>
                  </div>
                ))}
                {hasNextPage && (
                  <button
                    onClick={() => fetchNextPage?.()}
                    disabled={isFetchingNextPage}
                    className="w-full text-xs text-sidebar-foreground/40 hover:text-sidebar-foreground/70 py-2 rounded-md hover:bg-sidebar-accent/50 transition-colors cursor-pointer"
                  >
                    {isFetchingNextPage ? "Loading..." : "Load more"}
                  </button>
                )}
              </div>
            )}
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      {/* Footer */}
      <SidebarFooter className="mt-auto">
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton tooltip="Settings" onClick={onSettingsOpen}>
              <Settings className="size-4" />
              <span>Settings</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>

    </Sidebar>
  );
}
