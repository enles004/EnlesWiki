"use client";

import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { VisuallyHidden } from "@radix-ui/react-visually-hidden";
import { Search, GitBranch, Book, FolderGit, Sun, Moon, Plus } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRepoStore } from "@/stores/repo-store";
import { useRepositories } from "@/hooks/use-repositories";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useChatSessions } from "@/hooks/use-chat-sessions";
import { useSettingsStore } from "@/stores/settings-store";
import { buildRepoUrl } from "@/libs/utils";
import { useTranslation } from "@/i18n/use-translation";

interface CommandPaletteProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const LABELS: Record<string, string> = {
  "commandPalette.placeholder": "Type a command or search...",
  "commandPalette.noResults": "No results found.",
  "commandPalette.navigation": "Navigation",
  "commandPalette.search": "Search",
  "commandPalette.graph": "Graph",
  "commandPalette.wiki": "Wiki",
  "commandPalette.repositories": "Repositories",
  "commandPalette.recentChats": "Recent Chats",
  "commandPalette.actions": "Actions",
  "commandPalette.lightMode": "Light Mode",
  "commandPalette.darkMode": "Dark Mode",
  "commandPalette.newChat": "New Chat",
};

const NAV_ITEMS = [
  { labelKey: "commandPalette.search", icon: Search, href: "/search" },
  { labelKey: "commandPalette.graph", icon: GitBranch, href: "/graph" },
  { labelKey: "commandPalette.wiki", icon: Book, href: "/wiki" },
  { labelKey: "commandPalette.repositories", icon: FolderGit, href: "/repositories" },
];

export function CommandPalette({ open, onOpenChange }: CommandPaletteProps) {
  const router = useRouter();
  const { setSelectedRepo } = useRepoStore();
  const { data: repos } = useRepositories();
  const activeRepo = useActiveRepo();
  const { t } = useTranslation();
  const colorMode = useSettingsStore((s) => s.appearance.colorMode);
  const updateAppearance = useSettingsStore((s) => s.updateAppearance);

  const { data: sessionsData } = useChatSessions(activeRepo?.id);
  const sessions = sessionsData?.pages?.flat().slice(0, 5) ?? [];

  const close = () => onOpenChange(false);

  const label = (key: string) => {
    const translated = t(key);
    return translated !== key ? translated : (LABELS[key] ?? key);
  };

  const handleToggleTheme = () => {
    close();
    updateAppearance({
      colorMode: colorMode === "dark" ? "light" : "dark",
    });
  };

  const handleNewChat = () => {
    close();
    if (activeRepo) {
      router.push(buildRepoUrl("/search", activeRepo.name));
    } else {
      router.push("/search");
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        className="max-w-lg p-0 shadow-2xl overflow-hidden"
        showCloseButton={false}
      >
        <VisuallyHidden>
          <DialogTitle>Command palette</DialogTitle>
        </VisuallyHidden>
        <Command>
          <CommandInput placeholder={label("commandPalette.placeholder")} />
          <CommandList>
            <CommandEmpty>{label("commandPalette.noResults")}</CommandEmpty>

            <CommandGroup heading={label("commandPalette.navigation")}>
              {NAV_ITEMS.map(({ labelKey, icon: Icon, href }) => (
                <CommandItem
                  key={href}
                  onSelect={() => {
                    close();
                    router.push(href);
                  }}
                >
                  <Icon className="mr-2 size-4" />
                  <span>{label(labelKey)}</span>
                </CommandItem>
              ))}
            </CommandGroup>

            {repos && repos.length > 0 && (
              <>
                <CommandSeparator />
                <CommandGroup heading={label("commandPalette.repositories")}>
                  {repos.slice(0, 5).map((repo) => (
                    <CommandItem
                      key={repo.id}
                      onSelect={() => {
                        close();
                        setSelectedRepo(repo);
                        router.push(buildRepoUrl("/search", repo.name));
                      }}
                    >
                      <FolderGit className="mr-2 size-4" />
                      <span>{repo.name}</span>
                    </CommandItem>
                  ))}
                </CommandGroup>
              </>
            )}

            {sessions.length > 0 && activeRepo && (
              <>
                <CommandSeparator />
                <CommandGroup heading={label("commandPalette.recentChats")}>
                  {sessions.map((session) => (
                    <CommandItem
                      key={session.id}
                      onSelect={() => {
                        close();
                        router.push(
                          buildRepoUrl("/search", activeRepo.name, {
                            session: session.id,
                          })
                        );
                      }}
                    >
                      <Book className="mr-2 size-4" />
                      <span>{session.title}</span>
                    </CommandItem>
                  ))}
                </CommandGroup>
              </>
            )}

            <CommandSeparator />
            <CommandGroup heading={label("commandPalette.actions")}>
              <CommandItem onSelect={handleToggleTheme}>
                {colorMode === "dark" ? (
                  <Sun className="mr-2 size-4" />
                ) : (
                  <Moon className="mr-2 size-4" />
                )}
                <span>
                  {colorMode === "dark"
                    ? label("commandPalette.lightMode")
                    : label("commandPalette.darkMode")}
                </span>
              </CommandItem>
              <CommandItem onSelect={handleNewChat}>
                <Plus className="mr-2 size-4" />
                <span>{label("commandPalette.newChat")}</span>
              </CommandItem>
            </CommandGroup>
          </CommandList>
        </Command>
      </DialogContent>
    </Dialog>
  );
}
