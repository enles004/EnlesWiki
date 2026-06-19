"use client";

import React, { useState, useMemo, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { motion, useInView, useMotionValue, animate as motionAnimate } from "framer-motion";
import { ArrowRight, Code2, GitBranch, Zap, ArrowUpRight, Bird, ChevronDown, Shield, Server, Database, Network, FileCode, Layers, Lock, Workflow, Puzzle, Search, GitFork, Bug, Box, Globe, Cpu, BookOpen } from "lucide-react";
import { PromptInput } from "@/components/atomics/organisms/layout/prompt-input";
import { QueryMode } from "@/types/chat.types";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { useActiveRepo } from "@/hooks/use-active-repo";
import { useRepositories } from "@/hooks/use-repositories";
import { buildRepoUrl, cn } from "@/libs/utils";
import { useTranslation } from "@/i18n/use-translation";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";

/* ────────────────────────────────────────────────────────────────────────────
   SEARCH — empty state · Swiss-Editorial
   ──────────────────────────────────────────────────────────────────────────── */

const FG = "var(--foreground)";
const FG_MUTED = "var(--muted-foreground)";
const FG_SUBTLE = "color-mix(in oklab, var(--foreground) 60%, transparent)";
const FG_FAINT = "color-mix(in oklab, var(--foreground) 42%, transparent)";
const HAIRLINE = "var(--border)";
const BG_ELEV = "var(--card)";
const INV_BG = "var(--foreground)";
const INV_FG = "var(--background)";
const ACCENT = "var(--primary)";

const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontEditorial = `"Recursive", system-ui, sans-serif`;
const fontMono = `"Recursive", ui-monospace, monospace`;

const GREETINGS = {
  morning: [
    "Good morning",
    "Morning",
    "Rise and shine",
    "Early bird",
    "Bright and early",
    "Morning already",
    "Another day, another commit",
    "Ready to break things?",
    "Coffee's ready, sir",
    "Sun's up",
    "Let's make it a good one",
    "Fresh start",
    "Daylight debugging",
    "Hello, you",
    "Greetings, early riser",
    "Morning has broken",
    "The early bird catches the bug",
    "Rise and grind",
    "Time to shine",
    "Good day to code",
    "A new dawn, a new deploy",
    "Bright-eyed and bushy-tailed?",
    "Morning, sunshine",
    "Up and at 'em",
    "The day is young",
    "Let's get this bread",
    "Sunrise session",
    "Dawn patrol",
    "Good morning, captain",
    "Morning, friend",
    "Hello, chief",
    "Ready to ship?",
    "Fresh coffee, fresh code",
    "Another sunrise, another PR",
    "Let's do this",
    "Morning pages? More like morning PRs",
    "Daylight savings? More like daylight coding",
    "The early developer gets the clean merge",
    "Rise and write some code",
    "Good morning, you absolute legend",
    "Morning, boss",
    "Time to make the donuts… and the code",
    "The sun is up, the linter is ready",
    "Wakey wakey, pushy pushy",
    "Buenos días, coder",
    "Goedemorgen",
    "Bonjour",
    "Guten Morgen",
    "Ohayou gozaimasu",
    "Subh prabhat",
    "Dobroye utro",
    "Sawadee tee chao",
    "Selamat pagi",
    "Magandang umaga",
    "Kalimera",
    "Jó reggelt",
    "Dzień dobry",
    "Hyvää huomenta",
    "God morgen",
    "God morgon",
    "Buongiorno",
    "Bom dia",
    "E kaaro",
    "Habari za asubuhi",
    "Zǎo shang hǎo",
    "Annyeong-hi jumusyeosseoyo",
    "Chào buổi sáng",
    "Sun's up, commit's up",
    "Git pull the sunshine",
    "Let the code flow",
    "Deploy before noon?",
    "A cup of coffee and a clean build",
    "The linter is waiting",
    "Fresh start, fresh branch",
    "Today's the day",
    "Let's make it happen",
    "Good vibes only",
    "Drop a commit",
    "Branch new day",
    "Feeling productive? Good.",
    "Let's get that green checkmark",
    "Coding since sunrise",
    "Already three commits in?",
    "The terminal is waiting",
    "Let your code speak",
    "Push it real good",
    "No bugs before breakfast?",
    "Ready for takeoff",
    "A new day, a new feature",
    "First commit of the day",
    "Good morning, and good luck",
  ],
  afternoon: [
    "Good afternoon",
    "Afternoon",
    "Hello there",
    "Hey there",
    "Look who's here",
    "Right on time",
    "Hey, you",
    "How's it going?",
    "Welcome back",
    "Back at it",
    "Productive afternoon?",
    "Let's ship something",
    "Midday code session",
    "Afternoon delight",
    "Post-lunch coding",
    "Second wind",
    "You're on fire today",
    "Keep going",
    "Halfway through, still crushing it",
    "Afternoon, captain",
    "Hello, friend",
    "Greetings and salutations",
    "Look alive",
    "Ready for round two?",
    "The day is half done, the code is half written",
    "Afternoon, boss",
    "Still going strong",
    "No afternoon slump here",
    "Let's finish strong",
    "Time to refactor",
    "Push through the afternoon",
    "Keep calm and commit on",
    "You've got this",
    "Afternoon commits hitting different",
    "Burning through the backlog",
    "The PM hasn't been here yet… enjoy it",
    "Golden hour for coding",
    "When the coffee hits just right",
    "Deep focus hours",
    "Afternoon, you magnificent coder",
    "Buenas tardes",
    "Goeiemiddag",
    "Bon après-midi",
    "Guten Nachmittag",
    "Giorno",
    "Konnichiwa",
    "Namaste",
    "Selamat tengah hari",
    "Magandang hapon",
    "Kalispera",
    "Jó napot",
    "Dzień dobry (po południu)",
    "Hyvää päivää",
    "God eftermiddag",
    "Buon pomeriggio",
    "Boa tarde",
    "E kaasan",
    "Habari za mchana",
    "Xià wǔ hǎo",
    "Annyeong-hi jumusyeosseoyo",
    "Chào buổi chiều",
    "Post-merge glow",
    "Afternoon refactor session",
    "Half the day gone, full the output",
    "Let's hit that milestone",
    "Still early enough to deploy",
    "Coding through the golden hours",
    "The IDE is warm, the mind is sharp",
    "Afternoon session in full swing",
    "Don't stop now",
    "The code doesn't write itself",
    "Another ticket, another triumph",
    "Making progress",
    "Stack traces are fading",
    "The build is green",
    "Keep that momentum",
    "Feature branch or bust",
    "Turning coffee into code",
    "Afternoon wins feel different",
    "Let's wrap this up before standup",
    "You're on a roll",
    "Lunch break over, time to deliver",
    "The afternoon is for shipping",
    "Phase two: cargo",
    "Full throttle",
    "Unstoppable",
    "Code like nobody's watching",
    "Afternoon, you absolute unit",
    "Let's goooo",
  ],
  evening: [
    "Good evening",
    "Evening",
    "Still at it",
    "Late night",
    "Burning the midnight oil",
    "Night owl",
    "Hello from the night shift",
    "It's getting late",
    "Final stretch",
    "One more commit before bed",
    "After dark",
    "Moonlight coding",
    "Still going?",
    "You're dedicated",
    "The night is young",
    "Night session",
    "Commit after dark",
    "Dark mode hours",
    "Sleep is for the weak",
    "Let's get one more in",
    "Last push of the day?",
    "Evening grind",
    "Night, boss",
    "Hello, night rider",
    "Vampire hours",
    "The stars are out, the code is too",
    "Evening, captain",
    "Late night, sharp mind",
    "One more feature before midnight",
    "The night belongs to coders",
    "Evening, you legend",
    "No rest till the tests pass",
    "Dark mode engaged",
    "Silent commits",
    "The night shift is real",
    "After hours",
    "Productivity peaks at midnight",
    "The only one awake? Perfect.",
    "No distractions, just code",
    "Quiet hours are the best hours",
    "Coding by moonlight",
    "Night time is the right time",
    "Evening, friend",
    "Buenas noches",
    "Goeienavond",
    "Bonsoir",
    "Guten Abend",
    "Buonasera",
    "Konbanwa",
    "Subh ratri",
    "Selamat malam",
    "Magandang gabi",
    "Kalispéra",
    "Jó estét",
    "Dobry wieczór",
    "Hyvää iltaa",
    "God kväll",
    "Boa noite",
    "Ka le fe",
    "Habari za jioni",
    "Wǎn shàng hǎo",
    "Annyeong-hi jumusyeosseoyo",
    "Chào buổi tối",
    "Still shipping",
    "Night mode: infinite scroll of PRs",
    "When the city sleeps, you commit",
    "After dark coding sessions hit different",
    "The terminal glows, the mind flows",
    "Pushing at midnight like it's noon",
    "The code compiles… at this hour?",
    "Moonlight sonata and a merge conflict",
    "Another late night, another clean build",
    "The only review that matters is the linter",
    "No meetings, no interruptions",
    "Perfect time for a refactor",
    "Late night production fixes — the classic",
    "Coding under the stars",
    "The midnight commit club",
    "Night shift mode activated",
    "Two AM code hits different",
    "2-space or 4-space at 1 AM?",
    "Forgot what sleep is",
    "The commit timestamp doesn't lie",
    "One more ticket… okay two more",
    "Late night, clean slate",
    "The quiet hours are for big ideas",
    "Night swimming in code",
    "Evening, you absolute machine",
    "Who needs sleep when you have CI?",
    "Stay up, ship up",
    "Final commit of the day? Maybe.",
  ],
};

function pickGreeting(hour: number): { prefix: string; word: string } {
  const pool =
    hour < 5 ? GREETINGS.evening
      : hour < 12 ? GREETINGS.morning
        : hour < 18 ? GREETINGS.afternoon
          : hour < 21 ? GREETINGS.evening
            : GREETINGS.evening;
  const full = pool[Math.floor(Math.random() * pool.length)];
  const idx = full.lastIndexOf(" ");
  if (idx < 0) return { prefix: "", word: full };
  return { prefix: full.slice(0, idx + 1), word: full.slice(idx + 1) };
}

const SUGGESTION_POOL = [
  { text: "Explain the architecture of this project", icon: Layers },
  { text: "How does authentication work end-to-end?", icon: Lock },
  { text: "Where are the performance bottlenecks?", icon: Zap },
  { text: "Show me the main data flow through the system", icon: Network },
  { text: "What design patterns are used here?", icon: Puzzle },
  { text: "Explain the directory structure and module organization", icon: FileCode },
  { text: "How does the CI/CD pipeline work?", icon: Workflow },
  { text: "What database schema is used and why?", icon: Database },
  { text: "How are errors and exceptions handled?", icon: Bug },
  { text: "Show me the key API endpoints and their purpose", icon: Server },
  { text: "What testing strategy does this project use?", icon: Shield },
  { text: "How is dependency injection set up?", icon: Box },
  { text: "Explain the deployment process", icon: Globe },
  { text: "How do background jobs and queues work?", icon: GitBranch },
  { text: "What caching strategies are in place?", icon: Database },
  { text: "How does the event/listener system work?", icon: Zap },
  { text: "Show me the core domain models", icon: Code2 },
  { text: "How is security configured?", icon: Lock },
  { text: "What middleware is used and what does it do?", icon: Workflow },
  { text: "Explain the multi-tenant architecture", icon: Layers },
  { text: "How are WebSockets or real-time features handled?", icon: Network },
  { text: "What third-party integrations exist?", icon: Puzzle },
  { text: "How does the search functionality work?", icon: Search },
  { text: "Show me the main entry points of the application", icon: FileCode },
  { text: "How are feature flags managed?", icon: GitBranch },
  { text: "What monitoring and observability tools are used?", icon: Cpu },
  { text: "Explain how the codebase handles migrations", icon: Database },
  { text: "How does the permission system work?", icon: Lock },
  { text: "What's the request lifecycle from frontend to database?", icon: Network },
  { text: "How are environment configurations managed?", icon: Server },
  { text: "Show me the most complex function in the codebase", icon: Code2 },
  { text: "How does static analysis or linting work here?", icon: Shield },
  { text: "What code generation tools are used?", icon: Zap },
  { text: "Explain the state management approach", icon: Box },
  { text: "How are file uploads handled?", icon: Server },
  { text: "What pagination patterns are used?", icon: GitBranch },
  { text: "How does the logging system work?", icon: FileCode },
  { text: "What's the strategy for handling tech debt?", icon: Bug },
  { text: "How are database transactions managed?", icon: Database },
  { text: "Explain the microservices communication patterns", icon: Network },
  { text: "How are errors reported and tracked?", icon: Bug },
  { text: "What rate limiting mechanisms are in place?", icon: Shield },
  { text: "How does the caching layer work?", icon: Database },
  { text: "Show me how configuration is validated on startup", icon: Server },
  { text: "What strategy is used for graceful shutdowns?", icon: Workflow },
  { text: "How does the A/B testing framework work?", icon: GitBranch },
  { text: "What serialization formats are used across APIs?", icon: Code2 },
  { text: "How are scheduled tasks managed?", icon: Server },
  { text: "Explain the websocket reconnection strategy", icon: Network },
  { text: "What feature toggles exist and how are they controlled?", icon: Puzzle },
  { text: "How does the system auto-scale?", icon: Globe },
  { text: "What data is stored in-memory vs persisted?", icon: Database },
  { text: "How are secrets and credentials managed?", icon: Lock },
  { text: "Show the flow of a typical user request", icon: Network },
  { text: "What code quality metrics are tracked?", icon: Shield },
  { text: "How does the hot-reload development setup work?", icon: Zap },
  { text: "What algorithm is at the core of this system?", icon: Cpu },
  { text: "How are external API calls retried on failure?", icon: Workflow },
  { text: "What SQL or query patterns are most common?", icon: Database },
  { text: "How does the frontend communicate with the backend?", icon: Globe },
];

function pickSuggestions(count = 3): typeof SUGGESTION_POOL {
  const shuffled = [...SUGGESTION_POOL].sort(() => Math.random() - 0.5);
  return shuffled.slice(0, count);
}

function CountUp({ to, duration = 0.8 }: { to: number; duration?: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-20px" });
  const mv = useMotionValue(0);
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!isInView) return;
    const controls = motionAnimate(mv, to, {
      duration,
      ease: [0.16, 1, 0.3, 1],
      onUpdate: (v) => setVal(v),
    });
    return controls.stop;
  }, [isInView, to, duration, mv]);

  return <span ref={ref} className="tabular-nums">{Math.round(val)}</span>;
}

export default function SearchPageForm({ onSubmitOverride }: { onSubmitOverride?: (query: string) => void } = {}) {
  const router = useRouter();
  const { t } = useTranslation();
  const [queryMode, setQueryMode] = useState<QueryMode>("fast");
  const [prompt, setPrompt] = useState("");
  const [showNoRepoDialog, setShowNoRepoDialog] = useState(false);
  const [showIndexingDialog, setShowIndexingDialog] = useState(false);
  const [suggestionsOpen, setSuggestionsOpen] = useState(true);
  const activeRepo = useActiveRepo();
  const { data: repos = [] } = useRepositories();

  const indexedCount = useMemo(
    () => repos.filter((r) => r.status === "indexed" || r.status === "completed").length,
    [repos]
  );

  const [greeting, setGreeting] = useState<{ prefix: string; word: string } | null>(null);
  const [suggestions, setSuggestions] = useState<typeof SUGGESTION_POOL>([]);

  useEffect(() => {
    setGreeting(pickGreeting(new Date().getHours()));
    setSuggestions(pickSuggestions(3));
  }, []);

  const handleSubmit = (value: string) => {
    if (!activeRepo) {
      setShowNoRepoDialog(true);
      return;
    }

    if (activeRepo.status !== "completed" && activeRepo.status !== "indexed") {
      setShowIndexingDialog(true);
      return;
    }

    if (onSubmitOverride) {
      onSubmitOverride(value);
      return;
    }

    router.push(buildRepoUrl("/search", activeRepo.name, { initialPrompt: value }));
  };

  return (
    <div
      className="flex flex-col h-full w-full relative overflow-hidden"
      style={{ color: FG, fontFamily: "\"Recursive\", system-ui, sans-serif" }}
    >
      <div className="relative z-10 flex flex-col items-stretch flex-1 px-6 md:px-10 lg:px-14 max-w-[1100px] w-full mx-auto pt-[clamp(4rem,9vh,7rem)]">
        {/* ─── Section marker ──────────────────────────────────────── */}
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="flex items-end justify-between pb-3 mb-10 border-b"
          style={{ borderColor: HAIRLINE, fontFamily: fontMono }}
        >
          <div className="flex items-baseline gap-4">
            <span className="text-[11px] tracking-[0.22em] uppercase" style={{ color: FG_FAINT }}>§ Query</span>
            <span className="text-[12px] tracking-[0.18em] uppercase font-medium" style={{ color: FG }}>
              {activeRepo ? activeRepo.name : "No repository selected"}
            </span>
            {activeRepo && (
              <span
                className="text-[10px] tracking-[0.18em] uppercase px-2 py-0.5"
                style={{
                  background: activeRepo.status === "indexed" || activeRepo.status === "completed" ? ACCENT : BG_ELEV,
                  color: activeRepo.status === "indexed" || activeRepo.status === "completed" ? "var(--primary-foreground)" : FG_SUBTLE,
                  border: `1px solid ${HAIRLINE}`,
                }}
              >
                {activeRepo.status}
              </span>
            )}
          </div>
          <span className="text-[11px] tracking-[0.18em] uppercase hidden md:inline" style={{ color: FG_FAINT }}>
            <CountUp to={indexedCount} /> indexed · Ask anything
          </span>
        </motion.div>

        {/* ─── Hero: Bird (inline, matches sidebar) + greeting ─────── */}
        <motion.h1
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="flex items-center gap-4 text-[clamp(2.25rem,5.5vw,4rem)] leading-[0.95] tracking-[-0.04em] font-bold"
          style={{ fontFamily: fontDisplay, fontStretch: "78%", color: FG }}
        >
          <motion.span
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
            className="inline-flex items-center justify-center rounded-full bg-primary/10 shrink-0"
            style={{ width: "1.15em", height: "1.15em" }}
          >
            <Bird className="text-primary" style={{ width: "0.6em", height: "0.6em" }} />
          </motion.span>
          <span>
            {greeting ? (
              <>
                {greeting.prefix}
                <span style={{ color: ACCENT }}>{greeting.word}</span>
              </>
            ) : (
              <span style={{ color: ACCENT }}>Hello</span>
            )}
            <span style={{ fontFamily: fontEditorial, fontStyle: "italic", color: ACCENT }}>.</span>
          </span>
        </motion.h1>

        {/* ─── Prompt input ────────────────────────────────────────── */}
        <motion.div
          className="mt-10 lg:mt-14"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
        >
          <PromptInput
            value={prompt}
            onChange={setPrompt}
            onSubmit={handleSubmit}
            placeholder={t("search.placeholder")}
            queryMode={queryMode}
            onModeChange={setQueryMode}
            className="w-full"
          />
        </motion.div>

        {/* ─── Suggestions (collapsible) ───────────────────────────── */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.55 }}
          className="mt-8"
        >
          <Collapsible open={suggestionsOpen} onOpenChange={setSuggestionsOpen}>
            <CollapsibleTrigger asChild>
              <button
                type="button"
                className="group flex w-full items-baseline justify-between pb-2 mb-3 border-b cursor-pointer hover:opacity-80 transition-opacity"
                style={{ borderColor: HAIRLINE, fontFamily: fontMono }}
              >
                <span className="text-[11px] tracking-[0.22em] uppercase" style={{ color: FG_FAINT }}>
                  ─── Try asking
                </span>
                <span className="flex items-center gap-2 text-[10px] tracking-[0.18em] uppercase" style={{ color: FG_FAINT }}>
                  <span className="hidden sm:inline">{suggestionsOpen ? "Hide" : "Show"}</span>
                  <ChevronDown
                    className={cn("size-3.5 transition-transform", suggestionsOpen && "rotate-180")}
                  />
                </span>
              </button>
            </CollapsibleTrigger>
            <CollapsibleContent>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {suggestions.map((s, i) => {
                  const Icon = s.icon;
                  return (
                    <motion.button
                      key={`${i}-${s.text.slice(0, 20)}`}
                      type="button"
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.6 + i * 0.08 }}
                      onClick={() => setPrompt(s.text)}
                      whileHover={{ y: -2 }}
                      className="group relative text-left p-4 border rounded-[var(--radius)] transition-colors cursor-pointer overflow-hidden"
                      style={{
                        background: BG_ELEV,
                        borderColor: HAIRLINE,
                        color: FG,
                      }}
                    >
                      <div className="flex items-center justify-between mb-3" style={{ fontFamily: fontMono, fontSize: 10, letterSpacing: "0.18em" }}>
                        <span className="uppercase" style={{ color: FG_FAINT }}>N° 0{i + 1}</span>
                        <Icon className="size-3.5" style={{ color: FG_SUBTLE }} />
                      </div>
                      <div
                        className="text-[14px] leading-snug font-medium"
                        style={{ fontFamily: "\"Recursive\", system-ui, sans-serif" }}
                      >
                        {s.text}
                      </div>
                      <div
                        className="mt-3 flex items-center gap-1 text-[10px] tracking-[0.18em] uppercase opacity-0 group-hover:opacity-100 transition-opacity"
                        style={{ fontFamily: fontMono, color: ACCENT }}
                      >
                        Use prompt <ArrowUpRight className="size-3" />
                      </div>
                    </motion.button>
                  );
                })}
              </div>
            </CollapsibleContent>
          </Collapsible>
        </motion.div>
      </div>

      {/* ─── Bottom colophon ─────────────────────────────────────── */}
      <div
        className="shrink-0 px-6 md:px-10 lg:px-14 max-w-[1100px] w-full mx-auto pb-6 pt-4"
        style={{ fontFamily: fontMono }}
      >
        <div
          className="flex items-center justify-between pt-3 border-t text-[10px] tracking-[0.22em] uppercase"
          style={{ borderColor: HAIRLINE, color: FG_FAINT }}
        >
          <span>ENLES WIKI · Internal</span>
          <span className="hidden sm:inline">Ask anything · Cite everything</span>
        </div>
      </div>

      {/* ─── Dialogs ─────────────────────────────────────────────── */}
      <Dialog open={showNoRepoDialog} onOpenChange={setShowNoRepoDialog}>
        <DialogContent className="sm:max-w-md rounded-[var(--radius)]">
          <DialogHeader className="space-y-3">
            <div className="text-[10px] tracking-[0.22em] uppercase" style={{ fontFamily: fontMono, color: FG_FAINT }}>
              § Empty selection
            </div>
            <DialogTitle
              className="text-[clamp(1.5rem,3vw,2rem)] leading-[1.05] tracking-[-0.02em] font-bold"
              style={{ fontFamily: fontDisplay, fontStretch: "82%", color: FG }}
            >
              {t("search.noRepo.title")}
            </DialogTitle>
            <DialogDescription className="text-[14px] leading-[1.55]" style={{ color: FG_MUTED }}>
              {t("search.noRepo.description")}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="flex-col sm:flex-row gap-2 pt-2 sm:pt-0">
            <Button
              variant="outline"
              className="w-full sm:w-auto h-10 rounded-[var(--radius)] uppercase text-[12px] tracking-[0.14em]"
              style={{ fontFamily: fontMono }}
              onClick={() => setShowNoRepoDialog(false)}
            >
              {t("common.cancel")}
            </Button>
            <Button
              className="w-full sm:w-auto h-10 rounded-[var(--radius)] uppercase text-[12px] tracking-[0.14em] gap-1.5 relative"
              style={{ background: INV_BG, color: INV_FG, fontFamily: fontMono }}
              onClick={() => { setShowNoRepoDialog(false); router.push("/repositories"); }}
            >
              {t("search.noRepo.goToRepos")}
              <ArrowRight className="size-3.5" />
              <span className="absolute -top-1 -right-1 h-2 w-2 rounded-sm" style={{ background: ACCENT }} />
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={showIndexingDialog} onOpenChange={setShowIndexingDialog}>
        <DialogContent className="sm:max-w-md rounded-[var(--radius)]">
          <DialogHeader className="space-y-3">
            <div className="text-[10px] tracking-[0.22em] uppercase" style={{ fontFamily: fontMono, color: FG_FAINT }}>
              § Indexing in progress
            </div>
            <DialogTitle
              className="text-[clamp(1.5rem,3vw,2rem)] leading-[1.05] tracking-[-0.02em] font-bold"
              style={{ fontFamily: fontDisplay, fontStretch: "82%", color: FG }}
            >
              {t("search.indexing.title")}
            </DialogTitle>
            <DialogDescription className="text-[14px] leading-[1.55]" style={{ color: FG_MUTED }}>
              {t("search.indexing.description")}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="flex-col sm:flex-row gap-2 pt-2 sm:pt-0">
            <Button
              variant="outline"
              className="w-full sm:w-auto h-10 rounded-[var(--radius)] uppercase text-[12px] tracking-[0.14em]"
              style={{ fontFamily: fontMono }}
              onClick={() => setShowIndexingDialog(false)}
            >
              {t("common.cancel")}
            </Button>
            <Button
              className="w-full sm:w-auto h-10 rounded-[var(--radius)] uppercase text-[12px] tracking-[0.14em] gap-1.5 relative"
              style={{ background: INV_BG, color: INV_FG, fontFamily: fontMono }}
              onClick={() => { setShowIndexingDialog(false); router.push("/repositories"); }}
            >
              {t("search.indexing.viewStatus")}
              <ArrowRight className="size-3.5" />
              <span className="absolute -top-1 -right-1 h-2 w-2 rounded-sm" style={{ background: ACCENT }} />
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
