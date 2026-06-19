"use client";

import * as React from "react";
import {
  Book,
  Search,
  Command,
  FolderGit,
  Sparkles,
  Zap,
  SquarePen,
  Bird,
  ChevronRight,
} from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useRepositories } from "@/hooks/use-repositories";
import { useMe } from "@/hooks/use-me";
import { toast } from "sonner";
import { SIDEBAR_CONFIG } from "@/config/sidebar";
import { chatService } from "@/services/chat.service";
import { useChatSessions, useDeleteChatSession } from "@/hooks/use-chat-sessions";

import { NavUser } from "@/components/atomics/organisms/layout/nav-user";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";
import { Separator } from "../../../ui/separator";
import { useRepoStore } from "@/stores/repo-store";
import { useEffect, useState } from "react";
import { RepoSwitcher } from "@/components/atomics/organisms/layout/repository-switcher";
import { cn, buildRepoUrl } from "@/libs/utils";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { RecentChatList } from "@/components/atomics/molecules/search/recent-chat-list";
import { useWikiDocsFull } from "@/hooks/use-wiki";


export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const pathname = usePathname();
  const router = useRouter();
  const { selectedRepoId, setSelectedRepo } = useRepoStore();
  const activeRepo = useActiveRepo();
  const searchParams = useSearchParams();
  const currentSessionId = searchParams.get("session");
  const { data: repos, isLoading } = useRepositories();
  const { data: user } = useMe();

  const {
    data,
    isLoading: sessionsLoading,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useChatSessions(activeRepo?.id);

  const sessions = data?.pages.flatMap((page) => page) || [];

  const deleteSessionMutation = useDeleteChatSession();

  const userObject = user ? {
    name: user.username || user.email.split("@")[0],
    email: user.email,
    avatar: user.avatar_url || "",
  } : {
    name: "Loading...",
    email: "...",
    avatar: "",
  };

  // Sync store cleanup (handle deletion)
  useEffect(() => {
    if (isLoading || !repos || !selectedRepoId) return;

    const exists = repos.some((r) => r.id === selectedRepoId);
    if (!exists) {
      setSelectedRepo(null);
    }
  }, [repos, isLoading, selectedRepoId, setSelectedRepo]);

  const handleSelectRepo = (repo: any) => {
    setSelectedRepo(repo);

    const sameNameRepos = repos?.filter((r) => r.name === repo.name) ?? [];
    if (sameNameRepos.length > 1) {
      router.push(buildRepoUrl("/search", repo.id));
    } else {
      router.push(buildRepoUrl("/search", repo.name));
    }
  };

  const handleDeleteSession = async (sessionId: string) => {
    deleteSessionMutation.mutate(sessionId, {
      onSuccess: () => {
        if (currentSessionId === sessionId) {
          router.push(buildRepoUrl("/search", activeRepo?.name ?? ""));
        }
      }
    });
  };

  const isWikiPage = pathname.startsWith("/wiki");
  const isGraphPage = pathname.startsWith("/graph");
  const wikiRepoName = isWikiPage ? searchParams.get("repo") : null;
  const wikiRepo = repos?.find((r) => r.name === wikiRepoName || r.name.toLowerCase().replace(/\s+/g, "-") === wikiRepoName);
  const { data: wikiDocsData, isLoading: wikiDocsLoading } = useWikiDocsFull(isWikiPage && wikiRepo?.id ? wikiRepo.id : null);
  const wikiSections = wikiDocsData?.toc ?? [];
  const [expandedSections, setExpandedSections] = React.useState<Set<string>>(new Set());

  const toggleSection = (slug: string) => {
    setExpandedSections((prev) => {
      const next = new Set(prev);
      if (next.has(slug)) next.delete(slug);
      else next.add(slug);
      return next;
    });
  };

  const scrollToHeading = (text: string) => {
    const normalized = text.toLowerCase().trim();
    const headings = document.querySelectorAll(".wiki-prose h2, .wiki-prose h3");
    for (const h of headings) {
      const hText = (h as HTMLElement).textContent?.toLowerCase().trim() || "";
      if (hText.includes(normalized) || normalized.includes(hText)) {
        (h as HTMLElement).scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
    }
  };

  return (
    <Sidebar
      variant="floating"
      collapsible="icon"
      className="text-sidebar-foreground overflow-hidden"
      {...props}
    >
      <div className="relative z-10 flex flex-row h-full w-full">
        <div
          data-collapsible="icon"
          className="w-[calc(var(--sidebar-width-icon)+1px)] glass-sidebar flex flex-col shrink-0 group"
        >
          <SidebarHeader className="pt-4 pb-2">
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton size="lg" asChild className="md:h-8 md:w-8 md:p-0 hover:bg-sidebar-accent transition-colors group">
                  <div className="flex flex-col items-center justify-center gap-1 cursor-pointer">
                    <div className="bg-gradient-to-br from-blue-600 to-violet-600 text-white flex aspect-square size-8 items-center justify-center rounded-xl shadow-lg shadow-blue-500/20 group-hover:shadow-blue-500/40 transition-all duration-300">
                      <Bird className="size-4" />
                    </div>
                  </div>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarHeader>

          <SidebarContent className="py-4">
            <SidebarGroup>
              <SidebarGroupContent className="px-0">
                <SidebarMenu className="gap-2 items-center">
                  {SIDEBAR_CONFIG.navMain.map((item) => {
                    if (item.requiresRepo && !activeRepo) {
                      return null;
                    }
                    const isActive = pathname === item.url || pathname.startsWith(item.url + "/");

                    return (
                      <SidebarMenuItem key={item.title}>
                        <SidebarMenuButton
                          tooltip={{
                            children: item.title,
                            hidden: false,
                          }}
                          onClick={() => {
                            router.push(item.url);
                          }}
                          isActive={isActive}
                          className={cn(
                            "px-2.5 md:px-2 cursor-pointer h-8 w-8 justify-center rounded-xl transition-all duration-200",
                            isActive
                              ? "glass-sidebar-icon-active text-sidebar-accent-foreground shadow-sm"
                              : "text-muted-foreground hover:text-sidebar-accent-foreground hover:bg-sidebar-accent/50"
                          )}
                        >
                          <item.icon className={cn("size-5", isActive && "stroke-[2.5px]")} />
                        </SidebarMenuButton>
                      </SidebarMenuItem>
                    );
                  })}
                </SidebarMenu>
              </SidebarGroupContent>
            </SidebarGroup>
          </SidebarContent>

          <SidebarFooter className="pb-4">
            <NavUser user={userObject} />
          </SidebarFooter>
        </div>

        <div className="glass-sidebar-panel flex flex-1 min-w-0 flex-col">
          {isWikiPage && wikiRepo ? (
            <>
              <SidebarHeader className="gap-3.5 border-b border-white/10 p-4">
                <RepoSwitcher
                  selectedRepo={activeRepo}
                  repos={repos || []}
                  handleSelectRepo={handleSelectRepo}
                />
              </SidebarHeader>
              <SidebarContent>
                <SidebarGroup>
                  <SidebarGroupContent>
                    {wikiDocsLoading ? (
                      <div className="p-4 text-center text-sm text-muted-foreground">Loading...</div>
                    ) : wikiSections.length > 0 ? (
                      <div className="p-2 space-y-0">
                        <div className="px-3 py-1.5">
                          <span className="text-[10px] font-semibold uppercase tracking-[0.08em] text-muted-foreground/60">Pages</span>
                        </div>
                        {wikiSections.sort((a, b) => a.order - b.order).map((s, sIdx) => {
                          const sectionNum = sIdx + 1;
                          const children = s.children?.sort((a, b) => a.order - b.order) ?? [];
                          const hasChildren = children.length > 0;
                          const isExpanded = expandedSections.has(s.slug);
                          return (
                            <div key={s.slug}>
                              <div className="flex items-center">
                                <span className="shrink-0 w-6 flex items-center justify-center">
                                  <span className="text-[10px] font-mono tabular-nums text-muted-foreground/50">{sectionNum}</span>
                                </span>
                                <a
                                  href={`#${sectionNum}`}
                                  onClick={(e) => {
                                    e.preventDefault();
                                    window.location.hash = String(sectionNum);
                                  }}
                                  className={cn(
                                    "flex-1 rounded-md py-1.5 pr-1 text-left text-sm transition-all duration-150",
                                    "text-muted-foreground hover:bg-sidebar-accent/40 hover:text-foreground",
                                  )}
                                >
                                  <span className="truncate">{s.title}</span>
                                </a>
                                {hasChildren && (
                                  <button
                                    onClick={() => toggleSection(s.slug)}
                                    className="shrink-0 w-6 h-6 flex items-center justify-center rounded hover:bg-sidebar-accent/40 text-muted-foreground/50 transition-transform duration-200"
                                    style={{ transform: isExpanded ? "rotate(90deg)" : "rotate(0deg)" }}
                                  >
                                    <ChevronRight className="size-3.5" />
                                  </button>
                                )}
                              </div>
                              {hasChildren && isExpanded && (
                                <div>
                                  {children.map((child, childIdx) => {
                                    const childNum = `${sectionNum}.${childIdx + 1}`;
                                    return (
                                      <a
                                        key={child.slug}
                                        href={`#${childNum}`}
                                        onClick={(e) => {
                                          e.preventDefault();
                                          const currentHash = window.location.hash.slice(1);
                                          const currentSection = parseInt(currentHash, 10);
                                          if (currentSection === sectionNum) {
                                            scrollToHeading(child.title);
                                          } else {
                                            window.location.hash = String(sectionNum);
                                            setTimeout(() => scrollToHeading(child.title), 300);
                                          }
                                        }}
                                        className="flex items-center gap-2 rounded-md pl-6 pr-3 py-1 text-left text-[13px] transition-all duration-150 text-muted-foreground hover:bg-sidebar-accent/40 hover:text-foreground"
                                      >
                                        <span className="shrink-0 text-[10px] font-mono tabular-nums w-6 text-muted-foreground/50">
                                          {childNum}
                                        </span>
                                        <span className="truncate">{child.title}</span>
                                      </a>
                                    );
                                  })}
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="p-4 text-center space-y-3 opacity-60">
                        <div className="h-10 w-10 rounded-full bg-muted/50 flex items-center justify-center mx-auto">
                          <Book className="size-5 text-muted-foreground" />
                        </div>
                        <p className="text-sm text-muted-foreground">
                          Documentation not generated yet
                        </p>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={async () => {
                            const { wikiService } = await import("@/services/wiki.service");
                            await wikiService.generateDocs(wikiRepo.id);
                          }}
                        >
                          Generate
                        </Button>
                      </div>
                    )}
                  </SidebarGroupContent>
                </SidebarGroup>
              </SidebarContent>
            </>
          ) : isGraphPage ? (
            <div className="p-3 text-center space-y-2 opacity-60">
              <p className="text-xs text-muted-foreground">Graph controls available in the graph page</p>
            </div>
          ) : (
            <>
              <SidebarHeader className="gap-3.5 border-b border-white/10 p-4">
                <RepoSwitcher
                  selectedRepo={activeRepo}
                  repos={repos || []}
                  handleSelectRepo={handleSelectRepo}
                />
                {activeRepo && (
                  <Button
                    variant="outline"
                    className="w-full justify-start gap-2"
                    onClick={() => router.push(buildRepoUrl("/search", activeRepo.name))}
                  >
                    <SquarePen className="size-4" />
                    New Chat
                  </Button>
                )}
              </SidebarHeader>
              <SidebarContent>
                <SidebarGroup>
                  <SidebarGroupContent>
                    {activeRepo ? (
                      <RecentChatList
                        sessions={sessions}
                        isLoading={sessionsLoading}
                        activeRepo={activeRepo}
                        currentSessionId={currentSessionId}
                        onDelete={handleDeleteSession}
                        hasNextPage={hasNextPage}
                        fetchNextPage={fetchNextPage}
                        isFetchingNextPage={isFetchingNextPage}
                      />
                    ) : (
                      <div className="flex flex-col items-center justify-center h-[200px] p-4 text-center space-y-3 opacity-60">
                        <div className="h-10 w-10 rounded-full bg-muted/50 flex items-center justify-center">
                          <Command className="size-5 text-muted-foreground" />
                        </div>
                        <p className="text-sm text-muted-foreground max-w-[180px]">
                          Select a repository to view context details
                        </p>
                      </div>
                    )}
                  </SidebarGroupContent>
                </SidebarGroup>
              </SidebarContent>
            </>
          )}
        </div>
      </div >
    </Sidebar >
  );
}
