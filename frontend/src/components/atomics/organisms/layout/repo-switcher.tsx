"use client"

import { ChevronDown, Loader2 } from "lucide-react"
import {
    Popover,
    PopoverContent,
    PopoverTrigger,
} from "@/components/ui/popover"
import { useRepoStore } from "@/stores/repo-store"
import { useRepositories, useReindexRepository } from "@/hooks/use-repositories"
import { useActiveRepo } from "@/hooks/use-active-repo"
import { useRouter } from "next/navigation"
import { buildRepoUrl, cn } from "@/libs/utils"
import { useTranslation } from "@/i18n/use-translation"
import { useEffect, useState } from "react"
import { Button } from "@/components/ui/button"

function getStatusDotColor(status: string) {
    if (status === "completed" || status === "indexed") return "bg-green-500"
    if (status === "failed") return "bg-red-500"
    if (status === "not_indexed") return "bg-gray-400"
    return "bg-muted-foreground/50"
}

export function RepoSwitcher() {
    const { setSelectedRepo } = useRepoStore()
    const { data: repos } = useRepositories()
    const activeRepo = useActiveRepo()
    const router = useRouter()
    const { t } = useTranslation()
    const [mounted, setMounted] = useState(false)
    const [open, setOpen] = useState(false)
    const [updatingRepo, setUpdatingRepo] = useState<string | null>(null)
    const reindexMutation = useReindexRepository()

    useEffect(() => {
        setMounted(true)
    }, [])

    const handleSelectRepo = (repo: any) => {
        setSelectedRepo(repo)
        setOpen(false)
        router.push(buildRepoUrl("/search", repo.name))
    }

    const handleIndex = async (e: React.MouseEvent, repo: any) => {
        e.stopPropagation()
        setUpdatingRepo(repo.id)
        await reindexMutation.mutateAsync(repo.id)
        setUpdatingRepo(null)
    }

    const getActionForRepo = (repo: any) => {
        if (repo.status === "not_indexed") {
            return {
                label: t("repoSwitcher.index"),
                variant: "default" as const,
            }
        }
        return null
    }

    const triggerButton = (
        <button
            type="button"
            className={cn(
                "inline-flex items-center gap-[7px] rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors",
                "hover:bg-accent hover:text-accent-foreground",
                "focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring",
                activeRepo ? "text-foreground" : "text-muted-foreground"
            )}
        >
            <span
                className={cn(
                    "inline-block size-2 rounded-full",
                    activeRepo ? getStatusDotColor(activeRepo.status) : "bg-muted-foreground/50"
                )}
            />
            <span className="truncate max-w-[180px]">
                {activeRepo?.name || t("repoSwitcher.selectRepository")}
            </span>
            <ChevronDown className="size-3.5 opacity-50" />
        </button>
    )

    if (!mounted) {
        return triggerButton
    }

    return (
        <Popover open={open} onOpenChange={setOpen}>
            <PopoverTrigger asChild>
                {triggerButton}
            </PopoverTrigger>
            <PopoverContent align="center" sideOffset={8} className="w-80 p-1.5 rounded-xl">
                <div className="flex flex-col gap-0.5">
                    {repos && repos.length > 0 ? (
                        repos.map((repo) => {
                            const isActive = activeRepo?.id === repo.id
                            const action = getActionForRepo(repo)
                            const isUpdating = updatingRepo === repo.id

                            return (
                                <div
                                    key={repo.id}
                                    className={cn(
                                        "flex flex-col rounded-lg transition-colors",
                                        "hover:bg-accent hover:text-accent-foreground",
                                        isActive && "bg-primary/10 border border-primary/20"
                                    )}
                                >
                                    <button
                                        type="button"
                                        className="flex items-center gap-[7px] px-2.5 pt-2 pb-1 text-sm w-full text-left transition-colors"
                                        onClick={() => handleSelectRepo(repo)}
                                    >
                                        <span
                                            className={cn(
                                                "inline-block size-2 rounded-full shrink-0",
                                                getStatusDotColor(repo.status)
                                            )}
                                        />
                                        <span className="truncate flex-1 font-medium">
                                            {repo.name}
                                        </span>
                                        {isActive && (
                                            <span className="text-[10px] font-semibold text-primary uppercase tracking-wide">
                                                {t("repoSwitcher.selected") || "selected"}
                                            </span>
                                        )}
                                    </button>
                                    {action && (
                                        <div className="px-2.5 pb-2 pt-0.5">
                                            <Button
                                                variant={action.variant}
                                                size="sm"
                                                className="w-full h-7 text-xs cursor-pointer"
                                                onClick={(e) => handleIndex(e, repo)}
                                                disabled={isUpdating}
                                            >
                                                {isUpdating ? (
                                                    <>
                                                        <Loader2 className="size-3 mr-1 animate-spin" />
                                                        {t("repoSwitcher.indexing")}
                                                    </>
                                                ) : (
                                                    action.label
                                                )}
                                            </Button>
                                        </div>
                                    )}
                                </div>
                            )
                        })
                    ) : (
                        <div className="px-2.5 py-3 text-sm text-muted-foreground text-center">
                            {t("repoSwitcher.noRepositories") || "No repositories"}
                        </div>
                    )}
                </div>
            </PopoverContent>
        </Popover>
    )
}
