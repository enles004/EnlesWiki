"use client";

import { SessionHistory } from "@/types/chat.types";
import { RecentChatCard } from "./recent-chat-card";
import { useRouter } from "next/navigation";
import { Repo } from "@/types/repo.types";
import { useTranslation } from "@/i18n/use-translation";
import {
      Accordion,
      AccordionContent,
      AccordionItem,
      AccordionTrigger,
} from "@/components/ui/accordion";
import { cn, buildRepoUrl } from "@/libs/utils";
import { ChevronRight } from "lucide-react";

interface RecentChatListProps {
      sessions: SessionHistory[];
      isLoading: boolean;
      activeRepo: Repo;
      currentSessionId: string | null;
      onDelete: (sessionId: string) => void;
      hasNextPage?: boolean;
      fetchNextPage?: () => void;
      isFetchingNextPage?: boolean;
}

function ChatListSkeleton() {
      return (
            <div className="px-0.5 space-y-1.5">
                  {[1, 2, 3, 4].map((i) => (
                        <div key={i} className="flex flex-col gap-1.5 rounded-md px-2 py-2 animate-pulse">
                              <div className="h-4 bg-muted/60 rounded-md w-[85%]" style={{ animationDelay: `${i * 75}ms` }} />
                              <div className="h-3 bg-muted/40 rounded-md w-[35%]" style={{ animationDelay: `${i * 75 + 50}ms` }} />
                        </div>
                  ))}
            </div>
      );
}

export function RecentChatList({
      sessions,
      isLoading,
      activeRepo,
      currentSessionId,
      onDelete,
      hasNextPage,
      fetchNextPage,
      isFetchingNextPage,
}: RecentChatListProps) {
      const router = useRouter();
      const { t } = useTranslation();

      return (
            <Accordion type="single" defaultValue="history" collapsible className="px-3 py-2">
                  <AccordionItem value="history" className="border-none">
                        <AccordionTrigger className={cn(
                                    "group/acc py-1.5 px-2 rounded-md text-[11px] font-semibold text-muted-foreground uppercase tracking-wider history-trigger",
                                    "hover:no-underline hover:text-primary hover:bg-primary/10",
                                    "[&>svg:last-child]:hidden"
                              )}
                        >
                              {t("recentChatList.history")}
                              <span className="ml-auto transition-transform duration-200 inline-flex history-arrow">
                                    <ChevronRight className="size-3 text-muted-foreground" />
                              </span>
                        </AccordionTrigger>
                        <AccordionContent className="pb-0">
                              {isLoading ? (
                                    <ChatListSkeleton />
                              ) : (sessions && Array.isArray(sessions) && sessions.length === 0) ? (
                                    <div className="py-6 text-center">
                                          <p className="text-xs text-muted-foreground italic">{t("recentChatList.noPreviousChats")}</p>
                                    </div>
                              ) : (
                                    <div className="space-y-0.5">
                                          {sessions &&
                                                Array.isArray(sessions) &&
                                                sessions.map((session) => (
                                                      <RecentChatCard
                                                            key={session.id}
                                                            session={session}
                                                            isActive={currentSessionId === session.id}
                                                            onDelete={onDelete}
                                                            onClick={() => {
                                                              router.push(buildRepoUrl("/search", activeRepo.name, { session: session.id }));
                                                            }}
                                                      />
                                                ))}
                                    </div>
                              )}
                              {hasNextPage && (
                                    <div className="pt-1.5">
                                          <button
                                                className="w-full text-xs text-muted-foreground hover:text-primary hover:bg-primary/10 py-1.5 rounded-md transition-colors disabled:opacity-50 font-medium cursor-pointer"
                                                onClick={() => fetchNextPage?.()}
                                                disabled={isFetchingNextPage}
                                          >
                                                {isFetchingNextPage ? t("recentChatList.loading") : t("recentChatList.loadMore")}
                                          </button>
                                    </div>
                              )}
                        </AccordionContent>
                  </AccordionItem>
            </Accordion>
      );
}
