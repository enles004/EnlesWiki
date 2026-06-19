"use client"

import * as React from "react"
import { Check, ChevronsUpDown, FolderGit, Plus } from "lucide-react"

import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuShortcut,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
    SidebarMenu,
    SidebarMenuButton,
    SidebarMenuItem,
    useSidebar,
} from "@/components/ui/sidebar"
import { useRouter } from "next/navigation";
import { Repo } from "@/types/repo.types";
import { useTranslation } from "@/i18n/use-translation";

interface RepoSwitcherProps {
    selectedRepo: Repo | null;
    repos: Repo[];
    handleSelectRepo: (repo: Repo) => void;
}

export function RepoSwitcher({
    selectedRepo,
    repos,
    handleSelectRepo,
}: RepoSwitcherProps) {
    const { isMobile } = useSidebar()
    const router = useRouter()
    const { t } = useTranslation();

    return (
        <DropdownMenu>
            <DropdownMenuTrigger asChild>
                <SidebarMenuButton
                    size="lg"
                    className="data-[state=open]:bg-primary/10 data-[state=open]:text-primary cursor-pointer hover:bg-primary/10 transition-all duration-200 rounded-xl outline outline-1 outline-primary/15"
                >
                    <div className="flex aspect-square size-9 items-center justify-center rounded-lg">
                        <FolderGit className="size-4 text-muted-foreground" />
                    </div>
                    <div className="flex flex-1 text-left text-sm leading-tight">
                        <span className="truncate font-medium">
                            {selectedRepo?.name || t("repoSwitcher.selectRepository")}
                        </span>
                    </div>
                    <ChevronsUpDown className="ml-auto size-4 opacity-50" />
                </SidebarMenuButton>
            </DropdownMenuTrigger>
            <DropdownMenuContent
                    className="w-(--radix-dropdown-menu-trigger-width) min-w-56 rounded-xl border-2 border-border bg-popover/95 backdrop-blur-sm shadow-lg"
                align="start"
                side={isMobile ? "bottom" : "right"}
                sideOffset={8}
            >
                <DropdownMenuLabel className="text-muted-foreground text-xs font-semibold px-3 py-2">
                    {t("repoSwitcher.repositories")}
                </DropdownMenuLabel>
                <DropdownMenuSeparator className="bg-border/50" />
                {repos && repos.length > 0 && (
                    repos.map((repo) => {
                        const statusColor =
                            repo.status === "completed" || repo.status === "indexed"
                                ? "text-green-500"
                                : repo.status === "failed"
                                    ? "text-red-500"
                                    : "text-muted-foreground";
                        return (
                            <DropdownMenuItem
                                key={repo.id}
                                className="gap-3 p-2.5 m-1 cursor-pointer rounded-lg hover:bg-primary/10 hover:text-primary focus:bg-primary/10 focus:text-primary"
                                onClick={() => handleSelectRepo(repo)}
                            >
                                <div className="flex size-6 items-center justify-center rounded-md border border-border/50">
                                    {selectedRepo?.id === repo.id ? (
                                        <Check className="size-3.5 text-primary" />
                                    ) : (
                                        <FolderGit className="size-3.5 text-muted-foreground" />
                                    )}
                                </div>
                                <span className={`font-medium text-sm truncate ${statusColor}`}>
                                    {repo.name}
                                </span>
                            </DropdownMenuItem>
                        );
                    })
                )}

                <DropdownMenuSeparator className="bg-border/50" />
                <DropdownMenuItem
                    className="cursor-pointer m-1 rounded-lg hover:bg-primary/10 hover:text-primary focus:bg-primary/10 focus:text-primary"
                    onClick={() => router.push("/repositories")}
                >
                    <Plus className="size-4 text-primary" />
                    <span className="font-medium">{t("repoSwitcher.manageRepositories")}</span>
                </DropdownMenuItem>
            </DropdownMenuContent>
        </DropdownMenu>
    )
}
