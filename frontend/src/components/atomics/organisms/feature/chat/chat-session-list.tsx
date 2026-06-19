"use client";

import { Plus, MessageSquare, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useChatSessions, useDeleteChatSession } from "@/hooks/use-chat-sessions";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useRepoStore } from "@/stores/repo-store";
import { buildRepoUrl, cn } from "@/libs/utils";
import { useRouter, useSearchParams } from "next/navigation";
import { useTranslation } from "@/i18n/use-translation";

export function ChatSessionList() {
  const activeRepo = useActiveRepo();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { setSelectedRepo } = useRepoStore();
  const { t } = useTranslation();

  const { data, isLoading, fetchNextPage, hasNextPage, isFetchingNextPage } =
    useChatSessions(activeRepo?.id);
  const deleteMutation = useDeleteChatSession();

  const currentSessionId = searchParams.get("session");
  const sessions = data?.pages.flat() ?? [];

  if (!activeRepo) {
    return (
      <div className="flex items-center justify-center py-8 px-4">
        <p className="text-xs text-muted-foreground italic">
          {t("chatSessionList.selectRepo")}
        </p>
      </div>
    );
  }

  const handleDelete = (sessionId: string) => {
    deleteMutation.mutate(sessionId);
    if (currentSessionId === sessionId) {
      router.push(buildRepoUrl("/search", activeRepo.name));
    }
  };

  const handleNewChat = () => {
    router.push(buildRepoUrl("/search", activeRepo.name));
  };

  return (
    <div className="flex flex-col h-full">
      <div className="px-3 py-2 shrink-0">
        <Button
          variant="ghost"
          size="sm"
          className="w-full justify-start gap-2 text-xs text-muted-foreground hover:text-primary"
          onClick={handleNewChat}
        >
          <Plus className="size-3.5" />
          {t("chatSessionList.newChat")}
        </Button>
      </div>

      <ScrollArea className="flex-1 px-1.5">
        {isLoading ? (
          <div className="px-1 space-y-1">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="h-8 bg-muted/40 rounded-md animate-pulse"
                style={{ animationDelay: `${i * 75}ms` }}
              />
            ))}
          </div>
        ) : sessions.length === 0 ? (
          <div className="py-6 text-center">
            <p className="text-xs text-muted-foreground italic">
              {t("chatSessionList.noSessions")}
            </p>
          </div>
        ) : (
          <div className="space-y-0.5 pb-2">
            {sessions.map((session) => (
              <div
                key={session.id}
                onClick={() =>
                  router.push(
                    buildRepoUrl("/search", activeRepo.name, {
                      session: session.id,
                    })
                  )
                }
                className={cn(
                  "group relative flex items-center gap-2 rounded-md px-2 py-1.5 cursor-pointer transition-colors duration-150",
                  currentSessionId === session.id
                    ? "bg-accent text-accent-foreground"
                    : "text-muted-foreground hover:bg-primary/10 hover:text-primary"
                )}
              >
                <MessageSquare className="size-3.5 shrink-0" />
                <span className="min-w-0 flex-1 truncate text-xs">
                  {session.title || t("chatSessionList.untitled")}
                </span>
                <Button
                  variant="ghost"
                  size="icon"
                  className="size-6 shrink-0 opacity-0 group-hover:opacity-100 transition-opacity rounded-sm text-muted-foreground hover:text-destructive"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDelete(session.id);
                  }}
                >
                  <Trash2 className="size-3" />
                </Button>
              </div>
            ))}

            {hasNextPage && (
              <button
                className="w-full text-xs text-muted-foreground hover:text-primary hover:bg-primary/10 py-1.5 rounded-md transition-colors disabled:opacity-50 font-medium cursor-pointer"
                onClick={() => fetchNextPage?.()}
                disabled={isFetchingNextPage}
              >
                {isFetchingNextPage
                  ? t("chatSessionList.loading")
                  : t("chatSessionList.loadMore")}
              </button>
            )}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}
