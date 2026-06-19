"use client";

import { FileCode2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/libs/utils";
import type { Citation } from "@/types/chat.types";

interface CitationCardProps {
  citation: Citation;
  onClick?: (citation: Citation) => void;
}

export function CitationCard({ citation, onClick }: CitationCardProps) {
  const label =
    citation.file_path.length > 28
      ? "…" + citation.file_path.slice(-27)
      : citation.file_path;

  return (
    <Badge
      variant="secondary"
      className={cn(
        "inline-flex max-w-[150px] cursor-pointer items-center gap-1 truncate transition-colors hover:bg-primary hover:text-primary-foreground",
        onClick && "cursor-pointer",
      )}
      onClick={onClick ? () => onClick(citation) : undefined}
    >
      <FileCode2 className="h-3 w-3 shrink-0" />
      <span className="truncate">{label}</span>
      {citation.start_line != null && (
        <span className="shrink-0 text-[10px] opacity-60">
          :{citation.start_line}
        </span>
      )}
    </Badge>
  );
}
