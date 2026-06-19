"use client";

import { useEffect, useState, useCallback } from "react";
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useRepositories } from "@/hooks/use-repositories";
import SearchPageForm from "@/components/atomics/organisms/feature/search/search-form";
import { ChatView } from "@/components/atomics/organisms/feature/chat/chat-view";
import { Spinner } from "@/components/ui/spinner";

export function SearchPageContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const repo = useActiveRepo();
  const repoParam = searchParams.get("repo");
  const urlInitialPrompt = searchParams.get("initialPrompt");
  const sessionParam = searchParams.get("session");

  const [chatQuery, setChatQuery] = useState<string | null>(urlInitialPrompt);

  // Reset chatQuery when URL no longer carries a session or initialPrompt,
  // so deleting a session returns to SearchPageForm (greeting + suggestions)
  // instead of re-rendering ChatView with stale query state.
  useEffect(() => {
    if (!sessionParam && !urlInitialPrompt) {
      setChatQuery(null);
    }
  }, [sessionParam, urlInitialPrompt]);

  const { data: repos, isLoading: isLoadingRepos } = useRepositories();

  useEffect(() => {
    if (!repoParam && repo) {
      const params = new URLSearchParams(searchParams.toString());
      params.set("repo", repo.name);
      router.replace(`${pathname}?${params.toString()}`);
    }
  }, [repoParam, repo, router, pathname, searchParams]);

  useEffect(() => {
    if (repoParam && !repo && !isLoadingRepos && repos) {
      router.replace("/search");
    }
  }, [repoParam, repo, isLoadingRepos, repos, router]);

  const handleStartChat = useCallback((query: string) => {
    setChatQuery(query);
  }, []);

  if (!repoParam && !repo && isLoadingRepos) {
    return (
      <div className="flex items-center justify-center h-full">
        <Spinner className="size-8" />
      </div>
    );
  }

  if ((chatQuery || sessionParam) && repoParam) {
    return (
      <div className="w-full h-full overflow-hidden">
        <ChatView repoName={repoParam} initialPromptValue={chatQuery ?? undefined} />
      </div>
    );
  }

  return <SearchPageForm onSubmitOverride={handleStartChat} />;
}
