"use client";

import { useState, useEffect } from "react";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
  SheetFooter,
  SheetClose,
} from "@/components/ui/sheet";
import { Badge } from "@/components/ui/badge";
import { AdminUser, adminService, type LLMUsageItem } from "@/services/admin.service";
import { repoService } from "@/services/repo.service";
import { type Repo } from "@/types/repo.types";
import {
  Calendar,
  Mail,
  User,
  Shield,
  Github,
  Database,
  TrendingUp,
  Activity,
  Terminal,
  Cpu,
  Coins,
  FolderGit2,
  CheckCircle2,
  Loader2,
  AlertTriangle,
  FileCode,
  MessageSquare,
} from "lucide-react";
import { format } from "date-fns";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface ViewUserDetailDialogProps {
  user: AdminUser | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const fontMono = `"Recursive", ui-monospace, monospace`;

export function ViewUserDetailDialog({ user, open, onOpenChange }: ViewUserDetailDialogProps) {
  const [llmUsage, setLlmUsage] = useState<LLMUsageItem[]>([]);
  const [userRepos, setUserRepos] = useState<Repo[]>([]);
  const [loadingUsage, setLoadingUsage] = useState(false);
  const [loadingRepos, setLoadingRepos] = useState(false);
  const [chatSessions, setChatSessions] = useState<any[]>([]);
  const [chatTotal, setChatTotal] = useState(0);
  const [loadingChat, setLoadingChat] = useState(false);

  // Fetch real LLM usage and real repositories for the specific user
  useEffect(() => {
    if (!open || !user) return;

    setLoadingUsage(true);
    setLoadingRepos(true);

    // Fetch real LLM logs for this user (up to 100 logs)
    adminService.getLLMUsage({ user_id: user.id, page_size: 100 })
      .then((res) => {
        setLlmUsage(res.data?.data || []);
      })
      .catch((err) => {
        console.error("Failed to fetch real user LLM usage:", err);
      })
      .finally(() => {
        setLoadingUsage(false);
      });

    // Fetch all repositories and filter by user_id
    repoService.list()
      .then((res) => {
        const filtered = (res.data || []).filter((r) => r.user_id === user.id);
        setUserRepos(filtered);
      })
      .catch((err) => {
        console.error("Failed to fetch real user repositories:", err);
      })
      .finally(() => {
        setLoadingRepos(false);
      });

    // Fetch chat sessions for this user
    setLoadingChat(true);
    adminService.getChatSessions({ user_id: user.id, page_size: 5 })
      .then((res) => {
        const payload = (res as any).data?.data;
        setChatSessions(payload?.items || []);
        setChatTotal(payload?.total ?? 0);
      })
      .catch(() => {})
      .finally(() => setLoadingChat(false));
  }, [open, user]);

  if (!user) return null;

  // Process real LLM data for timeline chart (group by month)
  const getTimelineChartData = (usageLogs: LLMUsageItem[]) => {
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const monthlyData: Record<string, { queries: number; cost: number }> = {};
    
    // Initialize last 6 months dynamically
    const now = new Date();
    const last6Months: string[] = [];
    for (let i = 5; i >= 0; i--) {
      const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
      const monthLabel = months[d.getMonth()];
      last6Months.push(monthLabel);
      monthlyData[monthLabel] = { queries: 0, cost: 0 };
    }

    usageLogs.forEach((item) => {
      const date = new Date(item.created_at);
      const monthLabel = months[date.getMonth()];
      if (monthlyData[monthLabel] !== undefined) {
        monthlyData[monthLabel].queries += 1;
        monthlyData[monthLabel].cost += item.estimated_cost;
      }
    });

    return last6Months.map((m) => ({
      month: m,
      queries: monthlyData[m].queries,
      cost: monthlyData[m].cost,
    }));
  };

  const chartData = getTimelineChartData(llmUsage);
  
  // Calculate average cost & trending metrics on real data
  const totalCalls = llmUsage.length;
  const totalTokens = llmUsage.reduce((sum, item) => sum + item.total_tokens, 0);
  const totalCost = llmUsage.reduce((sum, item) => sum + item.estimated_cost, 0);

  const lastMonthData = chartData[5];
  const secondLastData = chartData[4];
  const isTrendingUp = lastMonthData.queries > secondLastData.queries;
  const trendPercentage = secondLastData.queries > 0 
    ? Math.round(((lastMonthData.queries - secondLastData.queries) / secondLastData.queries) * 100)
    : 0;

  // Calculate real LLM model distribution based on user logs
  const getModelDistribution = (usageLogs: LLMUsageItem[]) => {
    if (usageLogs.length === 0) {
      return { gpt: 0, claude: 0, llama: 0, other: 0 };
    }
    let gpt = 0;
    let claude = 0;
    let llama = 0;
    let other = 0;

    usageLogs.forEach((item) => {
      const model = item.model.toLowerCase();
      if (model.includes("gpt")) gpt++;
      else if (model.includes("claude")) claude++;
      else if (model.includes("llama")) llama++;
      else other++;
    });

    const total = usageLogs.length;
    return {
      gpt: Math.round((gpt / total) * 100),
      claude: Math.round((claude / total) * 100),
      llama: Math.round((llama / total) * 100),
      other: Math.round((other / total) * 100),
    };
  };

  const models = getModelDistribution(llmUsage);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent 
        side="right" 
        className="w-full sm:max-w-[520px] border-l border-border/40 bg-card/90 backdrop-blur-xl p-0 flex flex-col shadow-2xl text-foreground"
      >
        {/* Sliding Ambient Accents */}
        <div className="absolute top-[10%] right-[5%] size-[280px] rounded-full bg-primary/5 blur-[90px] pointer-events-none" />
        <div className="absolute bottom-[20%] left-[-10%] size-[320px] rounded-full bg-blue-500/4 blur-[100px] pointer-events-none" />

        {/* Header Profile Section */}
        <div className="px-6 pt-8 pb-4 shrink-0 relative z-10 border-b border-border/30">
          <SheetHeader className="p-0 gap-1.5 align-top">
            <div className="flex items-center gap-3.5">
              <div className="p-3 rounded-2xl border border-border/30 bg-muted/20 text-primary">
                <User className="size-6" />
              </div>
              <div>
                <SheetTitle className="text-2xl font-bold tracking-tight">{user.username}</SheetTitle>
                <SheetDescription className="text-sm text-muted-foreground">
                  User Detail Summary & System Telemetry
                </SheetDescription>
              </div>
            </div>
          </SheetHeader>
        </div>

        {/* Content Wrapper (Expandable tabs) */}
        <div className="flex-1 overflow-y-auto px-6 py-6 flex flex-col gap-6 relative z-10">
          
          <Tabs defaultValue="overview" className="w-full flex flex-col gap-5">
            <TabsList className="grid grid-cols-4 w-full bg-muted/20 border border-border/30 rounded-xl p-1 shrink-0">
              <TabsTrigger value="overview" className="text-xs font-mono font-bold cursor-pointer rounded-lg">Overview</TabsTrigger>
              <TabsTrigger value="llm" className="text-xs font-mono font-bold cursor-pointer rounded-lg">LLM Telemetry</TabsTrigger>
              <TabsTrigger value="repos" className="text-xs font-mono font-bold cursor-pointer rounded-lg">Connected Repos</TabsTrigger>
              <TabsTrigger value="chat" className="text-xs font-mono font-bold cursor-pointer rounded-lg">Conversations</TabsTrigger>
            </TabsList>

            {/* TAB 1: OVERVIEW */}
            <TabsContent value="overview" className="space-y-6 outline-hidden mt-0">
              {/* HSL Status Pills */}
              <div className="flex items-center justify-between gap-4 bg-muted/20 border border-border/30 rounded-2xl p-5">
                <div className="space-y-1.5">
                  <span className="text-[10px] tracking-[0.2em] uppercase font-bold text-muted-foreground/60 block font-mono">
                    Status
                  </span>
                  <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs tracking-wider uppercase border font-mono font-bold ${
                    user.active
                      ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                      : "bg-destructive/10 border-destructive/25 text-destructive"
                  }`}>
                    <span className={`size-1.5 rounded-full shrink-0 ${user.active ? "bg-emerald-400" : "bg-destructive"}`} />
                    {user.active ? "Active" : "Blocked"}
                  </span>
                </div>

                <div className="h-10 w-px bg-border/40" />

                <div className="space-y-1.5">
                  <span className="text-[10px] tracking-[0.2em] uppercase font-bold text-muted-foreground/60 block font-mono">
                    Role
                  </span>
                  <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs tracking-widest font-bold uppercase border font-mono ${
                    user.role === "admin"
                      ? "bg-violet-500/10 border-violet-500/20 text-violet-400"
                      : "bg-muted/30 border-border/30 text-muted-foreground"
                  }`}>
                    {user.role}
                  </span>
                </div>

                <div className="h-10 w-px bg-border/40" />

                <div className="space-y-1.5">
                  <span className="text-[10px] tracking-[0.2em] uppercase font-bold text-muted-foreground/60 block font-mono">
                    GitHub Link
                  </span>
                  <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs tracking-wider uppercase border font-mono font-bold ${
                    user.is_github_linked
                      ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                      : "bg-muted/20 border-border/20 text-muted-foreground/60"
                  }`}>
                    <Github className="size-3.5 shrink-0" />
                    {user.is_github_linked ? "Linked" : "None"}
                  </span>
                </div>
              </div>

              {/* Details Metadata Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="p-4.5 rounded-2xl bg-card/25 border border-border/30 flex items-center gap-3.5">
                  <Mail className="size-5 text-muted-foreground/80 shrink-0" />
                  <div className="min-w-0">
                    <span className="text-[10px] tracking-[0.18em] uppercase text-muted-foreground/60 block font-mono">Email Address</span>
                    <span className="text-sm font-semibold truncate block max-w-[190px] text-foreground">{user.email}</span>
                  </div>
                </div>

                <div className="p-4.5 rounded-2xl bg-card/25 border border-border/30 flex items-center gap-3.5">
                  <Database className="size-5 text-muted-foreground/80 shrink-0" />
                  <div className="min-w-0">
                    <span className="text-[10px] tracking-[0.18em] uppercase text-muted-foreground/60 block font-mono">Repositories</span>
                    <span className="text-sm font-semibold block text-foreground">{user.repo_count} connected</span>
                  </div>
                </div>

                <div className="p-4.5 rounded-2xl bg-card/25 border border-border/30 flex items-center gap-3.5 sm:col-span-2">
                  <Calendar className="size-5 text-muted-foreground/80 shrink-0" />
                  <div className="min-w-0">
                    <span className="text-[10px] tracking-[0.18em] uppercase text-muted-foreground/60 block font-mono">Joined Date</span>
                    <span className="text-sm font-semibold block text-foreground">{format(new Date(user.created_at), "PPP p")}</span>
                  </div>
                </div>
              </div>

              {/* Telemetry Chart Section */}
              <div className="border border-border/30 bg-black/10 rounded-2xl p-5 flex flex-col gap-4 relative overflow-hidden">
                {/* Terminal Header Decoration */}
                <div className="pb-2 border-b border-border/20 flex items-center justify-between font-mono text-xs tracking-wider text-muted-foreground">
                  <span className="uppercase tracking-[0.16em] text-muted-foreground font-semibold flex items-center gap-1.5">
                    <Terminal className="size-3.5 text-primary animate-pulse" />
                    user_telemetry_stream
                  </span>
                  <span className="text-primary font-bold">// active_stream</span>
                </div>

                <div className="space-y-1">
                  <h5 className="text-sm font-mono font-semibold uppercase tracking-wider text-muted-foreground/85">
                    Platform Queries (6 months)
                  </h5>
                  <p className="text-xs text-muted-foreground/60 leading-relaxed">
                    Visualizing API activity metrics, chat inputs, and resource usage telemetry.
                  </p>
                </div>

                {/* Loading state for chart */}
                {loadingUsage ? (
                  <div className="h-[150px] w-full flex items-center justify-center">
                    <Loader2 className="size-5 text-primary animate-spin" />
                  </div>
                ) : llmUsage.length === 0 ? (
                  <div className="h-[150px] w-full flex flex-col items-center justify-center gap-2 border border-dashed border-border/20 rounded-xl bg-card/5 font-mono text-xs text-muted-foreground/50">
                    <Activity className="size-6 text-muted-foreground/30" />
                    <span>No platform query logs in database</span>
                  </div>
                ) : (
                  /* Recharts Area Chart */
                  <div className="h-[150px] w-full mt-2 font-mono text-xs">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart
                        data={chartData}
                        margin={{ top: 5, right: 5, left: -25, bottom: 0 }}
                      >
                        <defs>
                          <linearGradient id="colorQueries" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="var(--primary)" stopOpacity={0.4}/>
                            <stop offset="95%" stopColor="var(--primary)" stopOpacity={0.0}/>
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.05)" />
                        <XAxis 
                          dataKey="month" 
                          tickLine={false} 
                          axisLine={false}
                          tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 10 }}
                        />
                        <YAxis 
                          tickLine={false} 
                          axisLine={false}
                          tick={{ fill: 'rgba(255,255,255,0.4)', fontSize: 10 }}
                        />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: 'rgba(15,15,20,0.9)',
                            borderColor: 'rgba(255,255,255,0.1)',
                            borderRadius: '12px',
                            fontSize: '12px',
                            color: 'var(--foreground)',
                            fontFamily: fontMono,
                          }}
                        />
                        <Area
                          type="natural"
                          dataKey="queries"
                          stroke="var(--primary)"
                          strokeWidth={2}
                          fillOpacity={1}
                          fill="url(#colorQueries)"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                )}

                {/* Trending Insights */}
                <div className="pt-3 border-t border-border/20 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-semibold text-foreground">
                    <TrendingUp className={`size-4.5 ${isTrendingUp ? "text-emerald-400" : "text-amber-400"}`} />
                    <span>
                      {isTrendingUp ? "Trending up" : "Trending down"} by {Math.abs(trendPercentage)}%
                    </span>
                  </div>
                  <div className="text-xs text-muted-foreground/60 font-mono">
                    {lastMonthData.queries} calls this month
                  </div>
                </div>
              </div>
            </TabsContent>

            {/* TAB 2: LLM TELEMETRY */}
            <TabsContent value="llm" className="space-y-6 outline-hidden mt-0">
              {/* Cost & Calls Micro-cards */}
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 rounded-xl bg-card/20 border border-border/30 flex flex-col gap-2">
                  <span className="text-[10px] tracking-[0.2em] uppercase font-bold text-muted-foreground/60 font-mono flex items-center gap-1.5">
                    <Cpu className="size-3.5 text-primary" /> Token Consumption
                  </span>
                  <div className="text-xl font-bold tracking-tight text-foreground font-mono">
                    {loadingUsage ? (
                      <Loader2 className="size-4 animate-spin text-muted-foreground" />
                    ) : (
                      totalTokens.toLocaleString()
                    )}{" "}
                    <span className="text-xs text-muted-foreground font-semibold">tkn</span>
                  </div>
                  <span className="text-xs text-muted-foreground/60">Real database total</span>
                </div>

                <div className="p-4 rounded-xl bg-card/20 border border-border/30 flex flex-col gap-2">
                  <span className="text-[10px] tracking-[0.2em] uppercase font-bold text-muted-foreground/60 font-mono flex items-center gap-1.5">
                    <Coins className="size-3.5 text-emerald-400" /> Estimated Billing
                  </span>
                  <div className="text-xl font-bold tracking-tight text-emerald-400 font-mono">
                    {loadingUsage ? (
                      <Loader2 className="size-4 animate-spin text-muted-foreground" />
                    ) : (
                      `$${totalCost.toFixed(4)}`
                    )}
                  </div>
                  <span className="text-xs text-muted-foreground/60">Avg. ${totalCalls > 0 ? (totalCost / totalCalls).toFixed(4) : "0.0000"}/call</span>
                </div>
              </div>

              {/* Model Distribution Progress Bars */}
              <div className="border border-border/30 bg-black/10 rounded-2xl p-5 space-y-4">
                <div className="pb-2 border-b border-border/20 flex items-center justify-between font-mono text-xs tracking-wider text-muted-foreground">
                  <span className="uppercase tracking-[0.16em] font-semibold">
                    Model Usage Breakdown
                  </span>
                  <span className="text-primary font-bold">// distribution</span>
                </div>

                {loadingUsage ? (
                  <div className="py-12 flex items-center justify-center">
                    <Loader2 className="size-5 text-primary animate-spin" />
                  </div>
                ) : llmUsage.length === 0 ? (
                  <div className="py-12 flex flex-col items-center justify-center gap-2 font-mono text-xs text-muted-foreground/50 border border-dashed border-border/20 rounded-xl bg-card/5">
                    <Activity className="size-5 text-muted-foreground/30" />
                    <span>No usage log records to analyze</span>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {/* GPT-4o */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between font-mono text-xs">
                        <span className="font-semibold text-foreground flex items-center gap-1.5">
                          <span className="size-2 rounded-full bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.3)] animate-pulse" />
                          GPT Models (gpt-*)
                        </span>
                        <span className="text-emerald-400 font-bold">{models.gpt}%</span>
                      </div>
                      <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden border border-border/25">
                        <div className="h-full bg-gradient-to-r from-emerald-400 to-teal-500 shadow-sm shadow-emerald-400/20" style={{ width: `${models.gpt}%` }} />
                      </div>
                    </div>

                    {/* Claude 3.5 Sonnet */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between font-mono text-xs">
                        <span className="font-semibold text-foreground flex items-center gap-1.5">
                          <span className="size-2 rounded-full bg-violet-400 shadow-[0_0_8px_rgba(167,139,250,0.3)]" />
                          Claude Models (claude-*)
                        </span>
                        <span className="text-violet-400 font-bold">{models.claude}%</span>
                      </div>
                      <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden border border-border/25">
                        <div className="h-full bg-gradient-to-r from-violet-400 to-fuchsia-500 shadow-sm shadow-violet-400/20" style={{ width: `${models.claude}%` }} />
                      </div>
                    </div>

                    {/* Llama 3 (Meta) */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between font-mono text-xs">
                        <span className="font-semibold text-foreground flex items-center gap-1.5">
                          <span className="size-2 rounded-full bg-sky-400 shadow-[0_0_8px_rgba(56,189,248,0.3)]" />
                          Llama Models (llama-*)
                        </span>
                        <span className="text-sky-400 font-bold">{models.llama}%</span>
                      </div>
                      <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden border border-border/25">
                        <div className="h-full bg-gradient-to-r from-sky-400 to-blue-500 shadow-sm shadow-sky-400/20" style={{ width: `${models.llama}%` }} />
                      </div>
                    </div>

                    {/* Others */}
                    {models.other > 0 && (
                      <div className="space-y-2">
                        <div className="flex items-center justify-between font-mono text-xs">
                          <span className="font-semibold text-foreground flex items-center gap-1.5">
                            <span className="size-2 rounded-full bg-amber-400 shadow-[0_0_8px_rgba(245,158,11,0.3)]" />
                            Other / Custom Models
                          </span>
                          <span className="text-amber-400 font-bold">{models.other}%</span>
                        </div>
                        <div className="h-1.5 w-full bg-muted/40 rounded-full overflow-hidden border border-border/25">
                          <div className="h-full bg-gradient-to-r from-amber-400 to-orange-500 shadow-sm shadow-amber-400/20" style={{ width: `${models.other}%` }} />
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </TabsContent>

            {/* TAB 3: CONNECTED REPOS */}
            <TabsContent value="repos" className="space-y-4 outline-hidden mt-0">
              <div className="flex items-center justify-between mb-2">
                <h5 className="text-xs font-mono font-semibold uppercase tracking-wider text-muted-foreground">
                  Active Connected Codebases ({userRepos.length})
                </h5>
              </div>

              {loadingRepos ? (
                <div className="py-16 flex items-center justify-center">
                  <Loader2 className="size-6 text-primary animate-spin" />
                </div>
              ) : userRepos.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16 gap-3.5 border border-dashed border-border/30 rounded-2xl bg-card/5 font-mono text-xs text-muted-foreground/50">
                  <FolderGit2 className="size-8 text-muted-foreground/30 animate-pulse" />
                  <span>No repositories connected to this account</span>
                </div>
              ) : (
                <div className="space-y-3.5">
                  {userRepos.map((repo) => {
                    let statusColor = "bg-muted/30 border-border/30 text-muted-foreground";
                    let Icon = FileCode;

                    if (repo.status === "indexed" || repo.status === "completed") {
                      statusColor = "bg-emerald-500/10 border-emerald-500/20 text-emerald-400 shadow-[0_0_6px_rgba(16,185,129,0.06)]";
                      Icon = CheckCircle2;
                    } else if ([
                      "pending", "cloning", "scanning", "processing", "indexing", "wiki_generating"
                    ].includes(repo.status)) {
                      statusColor = "bg-primary/10 border-primary/20 text-primary shadow-[0_0_6px_rgba(var(--primary),0.06)]";
                      Icon = Loader2;
                    } else if (repo.status === "failed") {
                      statusColor = "bg-destructive/10 border-destructive/25 text-destructive shadow-[0_0_6px_rgba(239,68,68,0.06)]";
                      Icon = AlertTriangle;
                    }

                    return (
                      <div 
                        key={repo.id} 
                        className="p-4 rounded-xl border border-border/30 bg-card/25 hover:bg-card/45 hover:border-primary/20 transition-all duration-300 flex items-center justify-between gap-4 group/repo"
                      >
                        <div className="flex items-center gap-3.5 min-w-0">
                          <div className="p-2 rounded-xl bg-muted/20 border border-border/30 text-muted-foreground/80 group-hover/repo:text-primary group-hover/repo:border-primary/20 transition-colors">
                            <FolderGit2 className="size-4.5" />
                          </div>
                          <div className="min-w-0">
                            <span className="text-sm font-semibold text-foreground truncate block">{repo.name}</span>
                            <span className="text-xs text-muted-foreground/60 font-mono block truncate max-w-[220px]">
                              {repo.git_url}
                            </span>
                          </div>
                        </div>

                        <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs tracking-wider uppercase border font-mono font-bold shrink-0 ${statusColor}`}>
                          {repo.status === "indexing" || ["cloning", "scanning", "processing", "wiki_generating"].includes(repo.status) ? (
                            <Icon className="size-3 animate-spin shrink-0" />
                          ) : (
                            <Icon className="size-3 shrink-0" />
                          )}
                          {repo.status}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}
            </TabsContent>

            {/* TAB 4: CONVERSATIONS */}
            <TabsContent value="chat" className="space-y-4 outline-hidden mt-0">
              <div className="flex items-center justify-between mb-2">
                <h5 className="text-xs font-mono font-semibold uppercase tracking-wider text-muted-foreground">
                  Chat Sessions ({chatTotal})
                </h5>
                {chatTotal > 0 && (
                  <a
                    href={`/admin/chat-feedback?user_id=${user.id}`}
                    className="text-xs font-semibold text-primary hover:underline underline-offset-2"
                  >
                    View all →
                  </a>
                )}
              </div>

              {loadingChat ? (
                <div className="py-16 flex items-center justify-center">
                  <Loader2 className="size-6 text-primary animate-spin" />
                </div>
              ) : chatSessions.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16 gap-3.5 border border-dashed border-border/30 rounded-2xl bg-card/5 font-mono text-xs text-muted-foreground/50">
                  <MessageSquare className="size-8 text-muted-foreground/30 animate-pulse" />
                  <span>No chat sessions for this user</span>
                </div>
              ) : (
                <div className="space-y-2.5">
                  {chatSessions.map((session: any) => (
                    <div
                      key={session.id}
                      className="p-3.5 rounded-xl border border-border/30 bg-card/25 hover:bg-card/45 hover:border-primary/20 transition-all duration-300 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-foreground truncate">
                          {session.title || `Session ${session.id.slice(0, 8)}…`}
                        </div>
                        <div className="text-[10px] text-muted-foreground/60 mt-0.5 font-mono">
                          {session.message_count || 0} messages
                          {session.created_at ? ` · ${format(new Date(session.created_at), "MMM d, HH:mm")}` : ""}
                        </div>
                      </div>
                      {session.repo_id && (
                        <a
                          href={`/admin/repositories?focus=${session.repo_id}`}
                          className="text-[10px] text-primary/70 hover:text-primary hover:underline underline-offset-2 shrink-0 font-mono"
                        >
                          repo →
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              )}

              <div className="pt-2">
                <a
                  href={`/admin/llm-usage?user_id=${user.id}`}
                  className="block text-xs font-semibold text-primary/80 hover:text-primary underline underline-offset-2"
                >
                  View LLM usage for this user →
                </a>
              </div>
            </TabsContent>
          </Tabs>

          <div className="space-y-1.5 p-4 rounded-xl border border-border/25 bg-muted/5 font-mono text-xs text-muted-foreground/75 mt-auto">
            <p className="truncate">USER ID: {user.id}</p>
            <p>LAST ACTIVE: {format(new Date(user.updated_at), "PPP p")}</p>
          </div>
        </div>

        {/* Footer Actions */}
        <SheetFooter className="p-6 border-t border-border/40 bg-muted/10 shrink-0">
          <SheetClose asChild>
            <Button className="w-full bg-primary text-primary-foreground hover:bg-primary/95 transition-all rounded-xl cursor-pointer py-5 text-sm font-mono tracking-widest uppercase font-bold">
              Done
            </Button>
          </SheetClose>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
