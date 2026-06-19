"use client";

import { useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useRepositories } from "@/hooks/use-repositories";
import { buildRepoUrl } from "@/libs/utils";
import WikiDocsLayout from "@/components/atomics/organisms/wiki-docs-layout";
import WikiDocPage from "./wiki-doc-page";
import { Spinner } from "@/components/ui/spinner";

export default function WikiPageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const repoName = searchParams.get("repo");
  const repo = useActiveRepo();
  const { data: repos, isLoading: isLoadingRepos } = useRepositories();

  useEffect(() => {
    if (repoName) return;
    if (repo) {
      router.replace(buildRepoUrl("/wiki", repo.name));
    } else {
      router.replace("/repositories");
    }
  }, [repoName, repo, router]);

  useEffect(() => {
    if (repoName && !repo && !isLoadingRepos && repos) {
      router.replace("/repositories");
    }
  }, [repoName, repo, isLoadingRepos, repos, router]);

  if (repoName) {
    return (
      <WikiDocsLayout repoName={repoName}>
        <WikiDocPage />
      </WikiDocsLayout>
    );
  }

  return <div className="flex items-center justify-center h-full"><Spinner className="size-8" /></div>;
}
