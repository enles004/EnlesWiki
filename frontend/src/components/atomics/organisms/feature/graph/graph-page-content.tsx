"use client";

import { useEffect } from "react";
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { useActiveRepo } from "@/hooks/use-active-repo";
import GraphPage from "@/components/atomics/organisms/feature/graph/graph-page";
import { buildRepoUrl } from "@/libs/utils";
import { Spinner } from "@/components/ui/spinner";

export function GraphPageContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const repo = useActiveRepo();
  const repoParam = searchParams.get("repo");

  useEffect(() => {
    if (!repoParam && repo) {
      router.replace(buildRepoUrl(pathname, repo.name));
    }
  }, [repoParam, repo, router, pathname]);

  if (!repoParam) {
    return (
      <div className="flex items-center justify-center h-full">
        <Spinner className="size-8" />
      </div>
    );
  }

  return (
    <div className="w-full h-full">
      <GraphPage repoName={repoParam} />
    </div>
  );
}
