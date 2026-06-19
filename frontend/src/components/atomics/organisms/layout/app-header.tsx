"use client";

import { RepoSwitcher } from "./repo-switcher";

export function AppHeader() {
  // Active chat-stream / ingestion indicators now live in the global
  // <IngestionDock /> (top-right), so the header no longer renders its own.
  return (
    <header className="sticky top-0 z-50 flex h-12 items-center gap-2 px-3 rounded-tl-xl bg-transparent">
      <div className="flex-1 flex justify-center">
        <RepoSwitcher />
      </div>
    </header>
  );
}
