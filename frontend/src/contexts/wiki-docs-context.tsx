"use client";

import { createContext, useContext } from "react";
import { WikiDocsFullResponse } from "@/types/wiki.types";

interface WikiDocsContextValue {
  docs: WikiDocsFullResponse | null;
  repoName: string;
  repoId: string;
  isHistoricalVersion: boolean;
  selectedVersion: number | null;
}

const WikiDocsContext = createContext<WikiDocsContextValue | null>(null);

export function WikiDocsProvider({
  children,
  docs,
  repoName,
  repoId,
  isHistoricalVersion = false,
  selectedVersion = null,
}: {
  children: React.ReactNode;
  docs: WikiDocsFullResponse | null;
  repoName: string;
  repoId: string;
  isHistoricalVersion?: boolean;
  selectedVersion?: number | null;
}) {
  return (
    <WikiDocsContext.Provider
      value={{
        docs,
        repoName,
        repoId,
        isHistoricalVersion,
        selectedVersion,
      }}
    >
      {children}
    </WikiDocsContext.Provider>
  );
}

export function useWikiDocsContext() {
  const ctx = useContext(WikiDocsContext);
  if (!ctx)
    throw new Error("useWikiDocsContext must be used within WikiDocsProvider");
  return ctx;
}
