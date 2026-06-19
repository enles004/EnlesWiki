"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  useAdminChatSessions,
  useChatSessionMessages,
  useDeleteChatSession,
} from "@/hooks/use-admin-chat";
import { useQuery } from "@tanstack/react-query";
import { adminService } from "@/services/admin.service";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScrollArea } from "@/components/ui/scroll-area";
import { motion } from "framer-motion";
import { ExternalLink, Trash2, Star, MessagesSquare, ThumbsUp, ThumbsDown, Eye } from "lucide-react";
import { cn } from "@/libs/utils";
import {
  AdminPageFrame,
  AdminPageHeader,
  AdminToolbar,
  AdminTableShell,
  AdminEmptyState,
  ActiveFilterChip,
  fontMono,
} from "@/components/atomics/organisms/feature/admin/admin-kit";

const TH = "h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground";
const PAGE_SIZE = 20;

const TABS = [
  { value: "chat", label: "Chat Sessions" },
  { value: "feedback", label: "Feedback" },
];

export default function ChatFeedbackPage() {
  const [tab, setTab] = useState("chat");

  return (
    <AdminPageFrame>
      <AdminPageHeader
        title="Chat & Feedback"
        eyebrow="Conversation history & ratings"
        icon={<MessagesSquare className="size-3" />}
      />

      <AdminToolbar>
        <div
          className="flex items-center gap-1.5 bg-muted/20 border border-border/40 rounded-xl p-1 backdrop-blur-sm"
          style={{ fontFamily: fontMono }}
        >
          {TABS.map((t) => (
            <button
              key={t.value}
              onClick={() => setTab(t.value)}
              className={cn(
                "px-4 py-1.5 text-xs tracking-[0.12em] uppercase rounded-lg transition-all duration-300 font-semibold cursor-pointer",
                tab === t.value
                  ? "text-primary-foreground bg-primary shadow-sm shadow-primary/25"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
      </AdminToolbar>

      {tab === "chat" ? <ChatSessionsTab /> : <FeedbackTab />}
    </AdminPageFrame>
  );
}

function ChatSessionsTab() {
  const searchParams = useSearchParams();
  const [repoFilter, setRepoFilter] = useState(searchParams.get("repo_id") ?? "");
  const [userFilter, setUserFilter] = useState(searchParams.get("user_id") ?? "");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(PAGE_SIZE);
  const { data, isLoading } = useAdminChatSessions({
    page,
    page_size: pageSize,
    repo_id: repoFilter || undefined,
    user_id: userFilter || undefined,
  });
  const deleteMutation = useDeleteChatSession();
  const [selectedSession, setSelectedSession] = useState<string | null>(null);
  const { data: messagesData } = useChatSessionMessages(selectedSession);

  const sessions = (data as any)?.data?.data?.items || [];
  const total = (data as any)?.data?.data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  return (
    <>
      {(repoFilter || userFilter) && (
        <div className="px-8 pt-3 pb-0 flex items-center gap-2 flex-wrap shrink-0 relative z-10">
          {repoFilter && (
            <ActiveFilterChip label="repo" value={repoFilter} onClear={() => { setRepoFilter(""); setPage(1); }} />
          )}
          {userFilter && (
            <ActiveFilterChip label="user" value={userFilter} onClear={() => { setUserFilter(""); setPage(1); }} />
          )}
        </div>
      )}
      <AdminTableShell
        pagination={{
          currentPage: page,
          totalPages,
          pageSize,
          totalItems: total,
          onPageChange: setPage,
          onPageSizeChange: (s) => {
            setPageSize(s);
            setPage(1);
          },
        }}
      >
        <Table>
          <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
            <TableRow className="hover:bg-transparent border-b border-border/30">
              <TableHead className={cn(TH, "pl-6")} style={{ fontFamily: fontMono }}>Title</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Repo</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>User</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Messages</TableHead>
              <TableHead className={TH} style={{ fontFamily: fontMono }}>Created</TableHead>
              <TableHead className={cn(TH, "text-right pr-6")} style={{ fontFamily: fontMono }}>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              [...Array(6)].map((_, i) => (
                <TableRow key={i} className="border-b border-border/20">
                  <TableCell className="pl-6 py-4">
                    <Skeleton className="h-4 w-32 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-20 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-20 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-10 rounded-md" />
                  </TableCell>
                  <TableCell>
                    <Skeleton className="h-4 w-28 rounded-md" />
                  </TableCell>
                  <TableCell className="pr-6">
                    <Skeleton className="h-7 w-16 rounded-lg ml-auto" />
                  </TableCell>
                </TableRow>
              ))
            ) : sessions.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="h-72 text-center">
                  <AdminEmptyState message="No chat sessions found" />
                </TableCell>
              </TableRow>
            ) : (
              sessions.map((session: any, i: number) => (
                <motion.tr
                  key={session.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.25, delay: i * 0.02 }}
                  className="group border-b border-border/20 transition-colors hover:bg-muted/10"
                >
                  <TableCell
                    className="pl-6 py-3.5 text-sm font-semibold text-foreground"
                    style={{ fontFamily: fontMono }}
                  >
                    {session.title || `Session ${session.id.slice(0, 8)}…`}
                  </TableCell>
                  <TableCell>
                    {session.repo_id ? (
                      <a
                        href={`/admin/repositories?focus=${session.repo_id}`}
                        className="text-xs font-semibold text-primary hover:underline underline-offset-2 max-w-[120px] truncate block"
                        style={{ fontFamily: fontMono }}
                      >
                        {session.repo_name || `${session.repo_id.slice(0, 8)}…`}
                      </a>
                    ) : (
                      <span className="text-xs text-muted-foreground/40">—</span>
                    )}
                  </TableCell>
                  <TableCell>
                    {session.user_id && session.user_id !== "Unknown" ? (
                      <button
                        className="text-xs font-semibold text-sky-400 hover:underline underline-offset-2 cursor-pointer max-w-[120px] truncate block"
                        style={{ fontFamily: fontMono }}
                        onClick={() => { setUserFilter(session.user_id); setPage(1); }}
                        title={session.user_id}
                      >
                        {session.user_name || `${session.user_id.slice(0, 8)}…`}
                      </button>
                    ) : (
                      <span className="text-xs text-muted-foreground/40">—</span>
                    )}
                  </TableCell>
                  <TableCell>
                  <span
                    className="font-mono text-xs font-semibold text-foreground bg-muted/20 px-2.5 py-0.5 rounded-md border border-border/20"
                    style={{ fontFamily: fontMono }}
                  >
                    {session.message_count || 0}
                  </span>
                </TableCell>
                <TableCell
                  className="text-xs text-muted-foreground tabular-nums"
                  style={{ fontFamily: fontMono }}
                >
                  {session.created_at ? new Date(session.created_at).toLocaleString() : "—"}
                </TableCell>
                <TableCell className="pr-6 text-right">
                  <div className="flex items-center justify-end gap-1.5">
                    <Sheet>
                      <SheetTrigger asChild>
                        <button
                          onClick={() => setSelectedSession(session.id)}
                          className="inline-flex h-8 w-8 items-center justify-center rounded-xl text-muted-foreground opacity-60 hover:opacity-100 hover:bg-muted/30 hover:text-primary transition-all duration-200 cursor-pointer"
                        >
                          <ExternalLink className="h-4 w-4" />
                        </button>
                      </SheetTrigger>
                      <SheetContent
                        className="w-full sm:max-w-[520px] backdrop-blur-md bg-card/90 border-l border-border/40"
                        style={{ fontFamily: fontMono }}
                      >
                        <SheetHeader>
                          <SheetTitle
                            className="text-lg font-bold tracking-tight"
                            style={{ fontStretch: "80%" }}
                          >
                            Session Transcript
                          </SheetTitle>
                        </SheetHeader>
                        <ScrollArea className="h-[calc(100vh-7rem)] mt-4 pr-4">
                          <div className="space-y-3 px-1">
                            {messagesData?.data?.data?.messages?.map((msg: any) => (
                              <div
                                key={msg.id}
                                className={cn(
                                  "rounded-xl p-3.5 text-sm border",
                                  msg.role === "user"
                                    ? "bg-primary/10 border-primary/20 ml-8"
                                    : "bg-muted/20 border-border/30 mr-8",
                                )}
                              >
                                <div className="text-[10px] tracking-[0.18em] uppercase font-bold text-muted-foreground/70 mb-1.5">
                                  {msg.role}
                                </div>
                                <div className="text-foreground/90 leading-relaxed whitespace-pre-wrap">
                                  {msg.content}
                                </div>
                              </div>
                            ))}
                          </div>
                        </ScrollArea>
                      </SheetContent>
                    </Sheet>
                    <AlertDialog>
                      <AlertDialogTrigger asChild>
                        <button className="inline-flex h-8 w-8 items-center justify-center rounded-xl text-muted-foreground opacity-60 hover:opacity-100 hover:bg-destructive/10 hover:text-destructive transition-all duration-200 cursor-pointer">
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </AlertDialogTrigger>
                      <AlertDialogContent className="backdrop-blur-md bg-card/95 border border-border/40 rounded-2xl">
                        <AlertDialogHeader>
                          <AlertDialogTitle>Delete session?</AlertDialogTitle>
                          <AlertDialogDescription>
                            This will permanently delete this chat session and its transcript.
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>Cancel</AlertDialogCancel>
                          <AlertDialogAction
                            className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                            onClick={() => deleteMutation.mutate(session.id)}
                          >
                            Delete
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </div>
                </TableCell>
              </motion.tr>
            ))
          )}
        </TableBody>
      </Table>
      </AdminTableShell>
    </>
  );
}

function FeedbackTab() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(PAGE_SIZE);
  const { data, isLoading } = useQuery({
    queryKey: ["admin-feedback", { page, page_size: pageSize }],
    queryFn: () => adminService.getFeedback({ page, page_size: pageSize }),
    placeholderData: (prev: any) => prev,
  });

  const feedback = (data as any)?.data?.data?.items || [];
  const total = (data as any)?.data?.data?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  return (
    <AdminTableShell
      pagination={{
        currentPage: page,
        totalPages,
        pageSize,
        totalItems: total,
        onPageChange: setPage,
        onPageSizeChange: (s) => {
          setPageSize(s);
          setPage(1);
        },
      }}
    >
      <Table>
        <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
          <TableRow className="hover:bg-transparent border-b border-border/30">
            {["User", "Query", "User Vote", "RAGAS Score", "Status", "Date", ""].map((h, i) => (
              <TableHead
                key={h || i}
                className={cn(TH, i === 0 && "pl-6", h === "Query" && "w-[250px]", h === "" && "w-12")}
                style={{ fontFamily: fontMono }}
              >
                {h}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {isLoading ? (
            [...Array(6)].map((_, i) => (
              <TableRow key={i} className="border-b border-border/20">
                <TableCell className="pl-6 py-4"><Skeleton className="h-4 w-32 rounded-md" /></TableCell>
                <TableCell><Skeleton className="h-4 w-48 rounded-md" /></TableCell>
                <TableCell><Skeleton className="h-4 w-12 rounded-md" /></TableCell>
                <TableCell><Skeleton className="h-4 w-20 rounded-md" /></TableCell>
                <TableCell><Skeleton className="h-4 w-20 rounded-md" /></TableCell>
                <TableCell><Skeleton className="h-4 w-28 rounded-md" /></TableCell>
                <TableCell><Skeleton className="h-8 w-8 rounded-md" /></TableCell>
              </TableRow>
            ))
          ) : feedback.length === 0 ? (
            <TableRow>
              <TableCell colSpan={7} className="h-72 text-center">
                <AdminEmptyState message="No feedback submitted yet" />
              </TableCell>
            </TableRow>
          ) : (
            feedback.map((item: any, i: number) => {
              const vote = item.user_feedback?.vote;
              const ragas = item.llm_eval;
              return (
                <motion.tr
                  key={item.id || i}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.25, delay: i * 0.02 }}
                  className="group border-b border-border/20 transition-colors hover:bg-muted/10"
                >
                  <TableCell
                    className="pl-6 py-3.5 text-sm font-semibold text-foreground max-w-[150px] truncate"
                    style={{ fontFamily: fontMono }}
                    title={item.user_name || item.user_id}
                  >
                    {item.user_name || (item.user_id ? `${item.user_id.slice(0, 8)}…` : "Unknown")}
                  </TableCell>
                  <TableCell className="max-w-[250px]">
                    <div className="truncate text-sm font-medium text-foreground/90" title={item.query}>
                      {item.query || "—"}
                    </div>
                    {item.answer && (
                      <div className="truncate text-[11px] text-muted-foreground mt-0.5" title={item.answer}>
                        {item.answer}
                      </div>
                    )}
                  </TableCell>
                  <TableCell>
                    {vote === "upvote" ? (
                      <span className="text-emerald-500 font-medium flex items-center gap-1.5"><ThumbsUp className="size-3.5" /> Good</span>
                    ) : vote === "downvote" ? (
                      <span className="text-destructive font-medium flex items-center gap-1.5"><ThumbsDown className="size-3.5" /> Bad</span>
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </TableCell>
                  <TableCell className="text-sm font-medium">
                    {ragas ? (
                      <div className="flex items-center gap-2">
                        <span className={cn(
                          ragas.composite_score >= 0.8 ? "text-emerald-500" :
                          ragas.composite_score >= 0.5 ? "text-amber-500" : "text-destructive"
                        )}>
                          {(ragas.composite_score * 100).toFixed(0)}%
                        </span>
                        <span className="text-[10px] text-muted-foreground font-normal">
                          (F: {ragas.faithfulness?.toFixed(2)} | R: {ragas.relevance?.toFixed(2)})
                        </span>
                      </div>
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </TableCell>
                  <TableCell>
                    {item.needs_correction ? (
                      <span className={cn(
                        "text-xs px-2 py-0.5 rounded-full border",
                        item.correction_status === "completed" 
                          ? "bg-emerald-500/10 text-emerald-500 border-emerald-500/20" 
                          : "bg-amber-500/10 text-amber-500 border-amber-500/20"
                      )}>
                        {item.correction_status === "completed" ? "Fixed" : "Pending Fix"}
                      </span>
                    ) : (
                      <span className="text-xs px-2 py-0.5 rounded-full border bg-muted/50 text-muted-foreground border-border/50">
                        OK
                      </span>
                    )}
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground tabular-nums"
                    style={{ fontFamily: fontMono }}
                  >
                    {item.created_at ? new Date(item.created_at).toLocaleString() : "—"}
                  </TableCell>
                  <TableCell>
                    <Sheet>
                      <SheetTrigger asChild>
                        <button className="inline-flex h-8 w-8 items-center justify-center rounded-xl text-muted-foreground opacity-60 hover:opacity-100 hover:bg-primary/10 hover:text-primary transition-all duration-200 cursor-pointer">
                          <Eye className="size-4" />
                        </button>
                      </SheetTrigger>
                      <SheetContent className="sm:max-w-xl w-full border-l border-border/30 bg-background/95 backdrop-blur-xl flex flex-col p-0">
                        <SheetHeader className="p-6 border-b border-border/30">
                          <SheetTitle className="text-xl font-bold tracking-tight">Feedback Details</SheetTitle>
                        </SheetHeader>
                        <ScrollArea className="flex-1 p-6">
                          <div className="space-y-6">
                            <div>
                              <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">Query</h3>
                              <div className="bg-muted/30 p-4 rounded-xl border border-border/40 text-sm">{item.query}</div>
                            </div>
                            <div>
                              <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">Answer</h3>
                              <div className="bg-muted/30 p-4 rounded-xl border border-border/40 text-sm whitespace-pre-wrap">{item.answer}</div>
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                              <div className="bg-muted/20 p-4 rounded-xl border border-border/40">
                                <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">User Feedback</h3>
                                <div className="space-y-2">
                                  <div className="text-sm"><span className="font-medium">Vote:</span> {item.user_feedback?.vote || "—"}</div>
                                  <div className="text-sm"><span className="font-medium">Text:</span> {item.user_feedback?.text || "—"}</div>
                                </div>
                              </div>
                              <div className="bg-muted/20 p-4 rounded-xl border border-border/40">
                                <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">RAGAS Eval</h3>
                                <div className="space-y-2">
                                  <div className="text-sm"><span className="font-medium">Composite:</span> {ragas?.composite_score ? (ragas.composite_score * 100).toFixed(0) + "%" : "—"}</div>
                                  <div className="text-sm"><span className="font-medium">Faithfulness:</span> {ragas?.faithfulness?.toFixed(2) || "—"}</div>
                                  <div className="text-sm"><span className="font-medium">Relevance:</span> {ragas?.relevance?.toFixed(2) || "—"}</div>
                                </div>
                              </div>
                            </div>
                            {ragas?.issues && ragas.issues.length > 0 && (
                              <div>
                                <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">Issues Identified</h3>
                                <ul className="list-disc pl-5 space-y-1 text-sm text-destructive">
                                  {ragas.issues.map((iss: string, idx: number) => (
                                    <li key={idx}>{iss}</li>
                                  ))}
                                </ul>
                              </div>
                            )}
                            {item.context_used && item.context_used.length > 0 && (
                              <div>
                                <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">Context Used</h3>
                                <div className="space-y-2">
                                  {item.context_used.map((ctx: any, idx: number) => (
                                    <div key={idx} className="bg-muted/20 p-3 rounded-lg border border-border/40 text-xs truncate">
                                      {ctx.metadata?.file_path || ctx.id || "Unknown context"}
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        </ScrollArea>
                      </SheetContent>
                    </Sheet>
                  </TableCell>
                </motion.tr>
              );
            })
          )}
        </TableBody>
      </Table>
    </AdminTableShell>
  );
}
