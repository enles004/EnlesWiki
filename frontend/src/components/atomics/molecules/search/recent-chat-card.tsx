"use client";

import { MoreVertical, Trash, Zap, Brain } from "lucide-react";
import { cn } from "@/libs/utils";
import { SessionHistory } from "@/types/chat.types";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import {
      DropdownMenu,
      DropdownMenuContent,
      DropdownMenuItem,
      DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useTranslation } from "@/i18n/use-translation";

interface RecentChatCardProps {
      session: SessionHistory;
      isActive: boolean;
      onClick: () => void;
      onDelete: (sessionId: string) => void;
}

export function RecentChatCard({
      session,
      isActive,
      onClick,
      onDelete,
}: RecentChatCardProps) {
      const { t } = useTranslation();

      return (
            <div
                  onClick={onClick}
                  className={cn(
                        "group relative flex w-full cursor-pointer flex-col items-start justify-between gap-1 overflow-hidden rounded-md px-2 py-2 text-left transition-all duration-200",
                        isActive
                              ? "bg-primary/15 text-primary font-medium"
                              : "text-muted-foreground hover:bg-primary/10 hover:text-primary"
                  )}
            >
                  <div className="flex w-full items-center justify-between gap-2">
                        <Label className={cn(
                              "min-w-0 flex-1 truncate cursor-pointer font-medium line-clamp-1 text-[13px]",
                        )}>
                              {session.title || t("recentChatCard.newChat")}
                        </Label>

                        <div className="shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
                              <DropdownMenu>
                                    <DropdownMenuTrigger asChild>
                                          <Button
                                                variant="ghost"
                                                size="icon"
                                                className={cn(
                                                "size-7 rounded-lg",
                                                isActive ? "text-white hover:text-white hover:bg-white/10" : "text-muted-foreground hover:text-primary hover:bg-primary/10"
                                                )}
                                                onClick={(e) => e.stopPropagation()}
                                          >
                                                <MoreVertical className="size-3.5" />
                                          </Button>
                                    </DropdownMenuTrigger>
                                    <DropdownMenuContent align="end" className="w-36 rounded-xl border-border/50">
                                          <DropdownMenuItem
                                                className="text-destructive focus:text-destructive focus:bg-destructive/10 rounded-lg cursor-pointer"
                                                onClick={(e) => {
                                                      e.stopPropagation();
                                                      onDelete(session.id);
                                                }}
                                          >
                                                <Trash className="size-4 mr-2" />
                                                {t("recentChatCard.delete")}
                                          </DropdownMenuItem>
                                    </DropdownMenuContent>
                              </DropdownMenu>
                        </div>
                  </div>

                  {session.query_mode && (
                        <div className="flex items-center gap-1">
                              {session.query_mode === "thinking" ? (
                                    <span className={cn(
                                          "inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-medium",
                                          isActive ? "bg-primary/20 text-primary" : "bg-amber-500/10 text-amber-600 dark:text-amber-400"
                                    )}>
                                          <Brain className="size-3" />
                                          {t("searchSession.queryMode.thinking")}
                                    </span>
                              ) : (
                                    <span className={cn(
                                          "inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-medium",
                                          isActive ? "bg-primary/20 text-primary" : "bg-blue-500/10 text-blue-600 dark:text-blue-400"
                                    )}>
                                          <Zap className="size-3" />
                                          {t("searchSession.queryMode.fast")}
                                    </span>
                              )}
                        </div>
                  )}
            </div>
      );
}
