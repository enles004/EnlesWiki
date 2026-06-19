"use client";
import { useState } from "react";
import { motion } from "framer-motion";
import { Citation } from "@/types/chat.types";
import { Repo } from "@/types/repo.types";
import { FileCode, FileJson, FileText, Copy, Check, FileType, Code, ChevronRight } from "lucide-react";
import { cn } from "@/libs/utils";
import { showSuccess, showError } from "@/libs/toast";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";

interface ContextSnippetProps {
      context: Citation;
      repo?: Repo;
      highlighted?: boolean;
}

const getFileIcon = (filename: string) => {
      const ext = filename.split(".").pop()?.toLowerCase();
      switch (ext) {
            case "py":
            case "python":
                  return <FileCode className="size-4 text-yellow-500" />;
            case "ts":
            case "tsx":
                  return <FileCode className="size-4 text-blue-500" />;
            case "js":
            case "jsx":
                  return <FileCode className="size-4 text-yellow-300" />;
            case "json":
                  return <FileJson className="size-4 text-green-500" />;
            case "css":
            case "scss":
            case "less":
                  return <FileType className="size-4 text-blue-300" />;
            case "html":
                  return <Code className="size-4 text-orange-500" />;
            case "md":
                  return <FileText className="size-4 text-gray-300" />;
            default:
                  return <FileText className="size-4 text-muted-foreground" />;
      }
};

export const ContextSnippet = ({ context: ctx, repo, highlighted = false }: ContextSnippetProps) => {
      const [copied, setCopied] = useState(false);
      const [isOpen, setIsOpen] = useState(true);

      const handleCopy = async (e: React.MouseEvent) => {
            e.stopPropagation();
            if (!ctx.code_text) return;
            try {
                  await navigator.clipboard.writeText(ctx.code_text);
                  setCopied(true);
                  showSuccess("Copied snippet to clipboard");
                  setTimeout(() => setCopied(false), 2000);
            } catch (err) {
                  showError("Failed to copy");
            }
      };

      const getGitHubUrl = () => {
            if (!repo || !ctx.file_path) return "#";
            let baseUrl = repo.git_url || "";
            if (baseUrl.endsWith(".git")) baseUrl = baseUrl.slice(0, -4);
            if (baseUrl.startsWith("git@")) baseUrl = baseUrl.replace(":", "/").replace("git@", "https://");

            const branch = repo.default_branch || "main";
            let url = `${baseUrl}/blob/${branch}/${ctx.file_path}`;
            if (ctx.start_line) {
                  url += `#L${ctx.start_line}`;
                  if (ctx.end_line && ctx.end_line > ctx.start_line) {
                        url += `-L${ctx.end_line}`;
                  }
            }
            return url;
      };

      return (
            <motion.div
                  animate={
                        highlighted
                              ? { boxShadow: ["0 0 0px #7c3aed", "0 0 12px #7c3aed44", "0 0 0px #7c3aed"] }
                              : { boxShadow: "0 0 0px transparent" }
                  }
                  transition={highlighted ? { duration: 2, repeat: Infinity } : { duration: 0.3 }}
                  className="rounded-xl"
            >
            <Collapsible
                  open={isOpen}
                  onOpenChange={setIsOpen}
                  className="flex flex-col w-full rounded-xl overflow-hidden border border-border/50 bg-card shadow-sm group/snippet transition-all"
            >
                  <div className="flex items-center w-full bg-muted/30 border-b border-border group/trigger overflow-hidden">
                        <CollapsibleTrigger asChild>
                              <button
                                    className="flex items-center gap-2 px-3 py-2 flex-1 min-w-0 hover:bg-muted/50 transition-colors select-none focus:outline-none text-left cursor-pointer"
                                    aria-label={isOpen ? "Collapse snippet" : "Expand snippet"}
                              >
                                    <ChevronRight className={cn(
                                          "size-3.5 text-foreground transition-transform duration-200",
                                          isOpen && "rotate-90"
                                    )} />

                                    {getFileIcon(ctx.file_path || "")}

                                    <span className="text-sm text-foreground/90 font-medium font-mono truncate">
                                          {ctx.file_path}
                                    </span>

                                    {typeof ctx.start_line === 'number' && typeof ctx.end_line === 'number' && ctx.start_line > 0 && (
                                          <span className="text-xs text-muted-foreground font-medium bg-secondary/50 border border-border px-1.5 py-0.5 rounded-md font-mono ml-2">
                                                L{ctx.start_line}-{ctx.end_line}
                                          </span>
                                    )}
                              </button>
                        </CollapsibleTrigger>

                        <div className="flex items-center gap-1.5 ml-auto px-2 shrink-0">
                              <a
                                    href={getGitHubUrl()}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="p-1.5 rounded-md hover:bg-muted text-muted-foreground hover:text-blue-500 transition-colors cursor-pointer"
                                    title="Open in GitHub"
                                    onClick={(e) => e.stopPropagation()}
                              >
                                    <FileCode className="size-3.5" />
                              </a>

                              <Button
                                    variant="ghost"
                                    size="icon-sm"
                                    className="h-7 w-7 text-muted-foreground hover:text-foreground hover:bg-muted opacity-0 group-hover/snippet:opacity-100 transition-opacity cursor-pointer"
                                    onClick={handleCopy}
                                    title="Copy snippet"
                              >
                                    {copied ? <Check className="size-3.5 text-green-400" /> : <Copy className="size-3.5" />}
                              </Button>
                        </div>
                  </div>

                  <CollapsibleContent className="w-full overflow-hidden">
                        <div className="w-full relative group/code max-h-[500px] overflow-y-auto bg-muted/10">
                              <CodeBlock
                                    bare
                                    code={ctx.code_text || "// Content not available"}
                                    language={ctx.file_path?.split(".").pop() || "text"}
                                    showLineNumbers
                                    startLine={ctx.start_line || 1}
                                    maxHeight={null}
                              />

                              {ctx.score !== undefined && (
                                    <div
                                          className={cn(
                                                "absolute top-2 right-2 px-1.5 py-0.5 rounded text-[10px] font-medium backdrop-blur-sm border z-10",
                                                ctx.score >= 0.8
                                                      ? "bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/20"
                                                      : ctx.score >= 0.6
                                                            ? "bg-yellow-500/10 text-yellow-600 dark:text-yellow-400 border-yellow-500/20"
                                                            : "bg-neutral-500/10 text-neutral-600 dark:text-neutral-400 border-neutral-500/20"
                                          )}
                                    >
                                          {Math.round(ctx.score * 100)}% Match
                                    </div>
                              )}
                        </div>
                  </CollapsibleContent>
            </Collapsible>
            </motion.div>
      );
};
