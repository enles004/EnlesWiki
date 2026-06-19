"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { motion, useInView, useScroll, useTransform, useMotionValue, animate } from "framer-motion";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/stores/auth-store";
import { Button } from "@/components/ui/button";
import {
  ArrowRight,
  ArrowUpRight,
  Search,
  MessageSquare,
  Code2,
  GitBranch,
  GitCommitHorizontal,
  Layers,
  Plus,
} from "lucide-react";

/* ────────────────────────────────────────────────────────────────────────────
   ENLES WIKI  —  Vol.01  —  SWISS-EDITORIAL MAXIMALIST
   ----------------------------------------------------------------------------
   Theme-driven. Pulls everything from the design-system tokens defined in
   src/themes/*.css and toggled by AppThemeProvider via data-theme + .dark
   on <html>. Works across default, cafein, dracula, solarized, github,
   high-contrast — no hard-coded palette.
     · Page    →  background / foreground / muted-foreground / border / card
     · Inverted panel (masthead, terminal, AST card, CTA) flips fg ↔ bg
       so it always pops against the page like a newspaper masthead band.
     · Accent  →  primary  /  primary-foreground   (theme brand color)
   ──────────────────────────────────────────────────────────────────────────── */

const BG = "var(--background)";
const BG_ELEV = "var(--card)";
const FG = "var(--foreground)";
const FG_MUTED = "var(--muted-foreground)";
const FG_SUBTLE = "color-mix(in oklab, var(--foreground) 60%, transparent)";
const FG_FAINT = "color-mix(in oklab, var(--foreground) 42%, transparent)";
const HAIRLINE = "var(--border)";
const HAIRLINE_SOFT = "color-mix(in oklab, var(--foreground) 9%, transparent)";

const INV_BG = "var(--foreground)";
const INV_FG = "var(--background)";
const INV_FG_MUTED = "color-mix(in oklab, var(--background) 75%, transparent)";
const INV_FG_SUBTLE = "color-mix(in oklab, var(--background) 60%, transparent)";
const INV_FG_FAINT = "color-mix(in oklab, var(--background) 42%, transparent)";
const INV_HAIRLINE = "color-mix(in oklab, var(--background) 18%, transparent)";

/* Accent maps to the theme's brand color — coffee brown in cafein, violet in
   default dark, dracula-purple in dracula, etc. Text-on-accent uses the
   matching --primary-foreground for guaranteed contrast. */
const ACCENT = "var(--primary)";
const ACCENT_FG = "var(--primary-foreground)";

const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontEditorial = `"Recursive", system-ui, sans-serif`;
const fontMono = `"Recursive", ui-monospace, monospace`;

/* ─── Top masthead bar (always inverted vs page) ──────────────────────────── */
function Masthead({ onSignIn, onDashboard, isAuthenticated }: {
  onSignIn: () => void;
  onDashboard: () => void;
  isAuthenticated: boolean;
}) {
  const [time, setTime] = useState("");

  useEffect(() => {
    const update = () => {
      const d = new Date();
      const hh = d.getUTCHours().toString().padStart(2, "0");
      const mm = d.getUTCMinutes().toString().padStart(2, "0");
      const ss = d.getUTCSeconds().toString().padStart(2, "0");
      setTime(`${hh}:${mm}:${ss} UTC`);
    };
    update();
    const t = setInterval(update, 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="fixed top-0 left-0 right-0 z-50" style={{ background: INV_BG, color: INV_FG }}>
      <div className="border-b" style={{ borderColor: INV_HAIRLINE }}>
        <div className="max-w-[1400px] mx-auto px-6 lg:px-10 flex items-center justify-between h-10 text-[11px]" style={{ fontFamily: fontMono, letterSpacing: "0.04em" }}>
          <div className="flex items-center gap-6">
            <span className="font-bold tracking-[0.2em]">ENLES&nbsp;WIKI</span>
            <span className="hidden sm:inline" style={{ color: INV_FG_SUBTLE }}>VOL.&nbsp;01</span>
            <span className="hidden md:inline" style={{ color: INV_FG_SUBTLE }}>DISPATCH&nbsp;·&nbsp;2026.05.26</span>
            <span className="hidden lg:inline" style={{ color: INV_FG_SUBTLE }}>{time}</span>
          </div>
          <div className="flex items-center gap-4">
            <span className="hidden sm:flex items-center gap-1.5" style={{ color: INV_FG_MUTED }}>
              <span className="relative flex h-1.5 w-1.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full" style={{ background: ACCENT, opacity: 0.6 }} />
                <span className="relative inline-flex h-1.5 w-1.5 rounded-full" style={{ background: ACCENT }} />
              </span>
              ONLINE
            </span>
            <Button
              variant="ghost"
              size="xs"
              onClick={isAuthenticated ? onDashboard : onSignIn}
              className="group h-auto px-2 py-1 rounded-sm bg-transparent hover:bg-white/10 dark:hover:bg-black/10 text-current hover:text-current tracking-[0.04em] font-normal text-[11px]"
              style={{ fontFamily: fontMono }}
            >
              {isAuthenticated ? "DASHBOARD" : "SIGN IN"}
              <ArrowUpRight className="h-3 w-3 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
            </Button>
          </div>
        </div>
      </div>
      <TickerTape />
    </div>
  );
}

/* ─── Ticker tape marquee ─────────────────────────────────────────────────── */
const TICKER_ITEMS = [
  "SEMANTIC SEARCH",
  "TREE-SITTER PARSING",
  "NEO4J KNOWLEDGE GRAPH",
  "INCREMENTAL INDEXING",
  "MULTI-AGENT ORCHESTRATION",
  "RRF FUSION + MMR",
  "PYTHON · JS/TS · JAVA · GO · C# · RUST",
  "HYBRID RETRIEVAL",
];

function TickerTape() {
  return (
    <div className="overflow-hidden border-b" style={{ borderColor: INV_HAIRLINE, background: INV_BG, color: INV_FG }}>
      <div className="flex h-7 items-center">
        <motion.div
          className="flex items-center shrink-0 whitespace-nowrap"
          animate={{ x: ["0%", "-50%"] }}
          transition={{ duration: 38, ease: "linear", repeat: Infinity }}
          style={{ fontFamily: fontMono, fontSize: 11, letterSpacing: "0.12em" }}
        >
          {[...TICKER_ITEMS, ...TICKER_ITEMS, ...TICKER_ITEMS, ...TICKER_ITEMS].map((item, i) => (
            <span key={i} className="flex items-center px-6">
              <span style={{ color: ACCENT }} className="mr-3">●</span>
              <span style={{ color: INV_FG_MUTED }}>{item}</span>
            </span>
          ))}
        </motion.div>
      </div>
    </div>
  );
}

/* ─── Section number + label ──────────────────────────────────────────────── */
function SectionMarker({ number, label, right }: { number: string; label: string; right?: string }) {
  return (
    <div className="flex items-end justify-between mb-8 pb-3 border-b" style={{ borderColor: HAIRLINE, fontFamily: fontMono }}>
      <div className="flex items-baseline gap-4">
        <span className="text-[11px] tracking-[0.2em] uppercase" style={{ color: FG_FAINT }}>§ {number}</span>
        <span className="text-[12px] tracking-[0.18em] uppercase font-medium" style={{ color: FG }}>{label}</span>
      </div>
      {right && (
        <span className="text-[11px] tracking-[0.18em] uppercase hidden sm:inline" style={{ color: FG_FAINT }}>{right}</span>
      )}
    </div>
  );
}

/* ─── Animated count-up numeral ───────────────────────────────────────────── */
function CountUp({ to, duration = 1.4, format }: { to: number; duration?: number; format?: (n: number) => string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-50px" });
  const mv = useMotionValue(0);
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!isInView) return;
    const controls = animate(mv, to, {
      duration,
      ease: [0.16, 1, 0.3, 1],
      onUpdate: (v) => setVal(v),
    });
    return controls.stop;
  }, [isInView, to, duration, mv]);

  return <span ref={ref} className="tabular-nums">{format ? format(val) : Math.round(val).toLocaleString("en-US")}</span>;
}

/* ─── Big display text with editorial italic accent ───────────────────────── */
function DisplayHeading({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <h1
      className={`text-[18vw] sm:text-[14vw] lg:text-[11.5vw] xl:text-[12rem] leading-[0.86] tracking-[-0.045em] font-bold ${className}`}
      style={{ fontFamily: fontDisplay, fontStretch: "75%", color: FG }}
    >
      {children}
    </h1>
  );
}

/* ─── Hero terminal panel (always inverted) ───────────────────────────────── */
const TERMINAL_LINES = [
  { prompt: "$", text: "enles index ./api-service", mut: false },
  { prompt: "›", text: "parsing tree-sitter AST...", mut: true },
  { prompt: "✓", text: "1,247 symbols extracted", acid: true },
  { prompt: "✓", text: "3,891 graph edges resolved", acid: true },
  { prompt: "✓", text: "47 entities → neo4j", acid: true },
  { prompt: "›", text: "ready to query.", mut: false },
];

function HeroTerminal() {
  const [visible, setVisible] = useState(0);
  const [charIdx, setCharIdx] = useState(0);

  useEffect(() => {
    if (visible >= TERMINAL_LINES.length) return;
    const line = TERMINAL_LINES[visible].text;
    if (charIdx < line.length) {
      const t = setTimeout(() => setCharIdx((c) => c + 1), 18);
      return () => clearTimeout(t);
    }
    const t = setTimeout(() => {
      setVisible((v) => v + 1);
      setCharIdx(0);
    }, 240);
    return () => clearTimeout(t);
  }, [visible, charIdx]);

  const lineColor = (l: typeof TERMINAL_LINES[number]) =>
    l.acid ? ACCENT : l.mut ? INV_FG_MUTED : INV_FG;

  return (
    <div className="relative rounded-[var(--radius)]" style={{ background: INV_BG, color: INV_FG, fontFamily: fontMono }}>
      <div className="flex items-center justify-between border-b px-4 py-2.5 rounded-t-[var(--radius)]" style={{ borderColor: INV_HAIRLINE, fontSize: 10, letterSpacing: "0.12em" }}>
        <div className="flex items-center gap-3" style={{ color: INV_FG_MUTED }}>
          <span>~ /enles-wiki</span>
          <span>·</span>
          <span>bash</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="h-1.5 w-1.5 rounded-full" style={{ background: INV_FG_FAINT }} />
          <span className="h-1.5 w-1.5 rounded-full" style={{ background: INV_FG_FAINT }} />
          <span className="h-1.5 w-1.5 rounded-full" style={{ background: ACCENT }} />
        </div>
      </div>
      <div className="p-5 text-[13px] leading-[1.7] min-h-[260px]">
        {TERMINAL_LINES.slice(0, visible).map((line, i) => (
          <div key={i} className="flex gap-3">
            <span className="w-3 shrink-0" style={{ color: INV_FG_FAINT }}>{line.prompt}</span>
            <span style={{ color: lineColor(line) }}>{line.text}</span>
          </div>
        ))}
        {visible < TERMINAL_LINES.length && (
          <div className="flex gap-3">
            <span className="w-3 shrink-0" style={{ color: INV_FG_FAINT }}>{TERMINAL_LINES[visible].prompt}</span>
            <span style={{ color: lineColor(TERMINAL_LINES[visible]) }}>
              {TERMINAL_LINES[visible].text.slice(0, charIdx)}
              <span className="inline-block w-[7px] h-[14px] -mb-0.5 ml-0.5 animate-pulse" style={{ background: ACCENT }} />
            </span>
          </div>
        )}
      </div>
      <div className="absolute -top-2 -right-2 h-2 w-2/3" style={{ background: ACCENT }} />
    </div>
  );
}

/* ─── Hero stat tile ──────────────────────────────────────────────────────── */
function StatTile({ value, label, format, suffix }: { value: number; label: string; format?: (n: number) => string; suffix?: string }) {
  return (
    <div className="flex flex-col">
      <span className="text-[clamp(2.5rem,6vw,4.5rem)] leading-none font-bold tabular-nums" style={{ fontFamily: fontDisplay, fontStretch: "85%", color: FG }}>
        <CountUp to={value} format={format} />
        {suffix && <span style={{ color: FG_FAINT }}>{suffix}</span>}
      </span>
      <span className="mt-2 text-[10px] uppercase tracking-[0.22em]" style={{ fontFamily: fontMono, color: FG_SUBTLE }}>{label}</span>
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════════════════
   FEATURES — 6 cards with mini visualizations
   ═══════════════════════════════════════════════════════════════════════════ */

interface FeatureCard {
  num: string;
  title: string;
  kicker: string;
  desc: string;
  icon: React.ComponentType<{ className?: string }>;
  ink?: boolean;
  viz: React.ReactNode;
  span?: string;
}

function FeatureSearchViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-50px" });
  const [q, setQ] = useState("");
  const [results, setResults] = useState<typeof SEARCH_RESULTS>([]);
  const full = "How does JWT validation work?";

  useEffect(() => {
    if (!inView) return;
    let i = 0;
    const t = setInterval(() => {
      i++;
      setQ(full.slice(0, i));
      if (i >= full.length) {
        clearInterval(t);
        setTimeout(() => setResults(SEARCH_RESULTS), 280);
      }
    }, 28);
    return () => clearInterval(t);
  }, [inView]);

  return (
    <div ref={ref} className="space-y-2" style={{ fontFamily: fontMono }}>
      <div className="flex items-center gap-2.5 border px-3 py-2" style={{ borderColor: HAIRLINE, background: BG }}>
        <Search className="h-3 w-3 shrink-0" style={{ color: FG_SUBTLE }} />
        <span className="text-[11px] truncate" style={{ color: FG }}>{q}</span>
        {q.length < full.length && <span className="inline-block w-[6px] h-[10px] animate-pulse" style={{ background: FG }} />}
      </div>
      <div className="space-y-1">
        {results.map((r, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, x: -6 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.08 }}
            className="flex items-center justify-between gap-2 py-1 border-b"
            style={{ borderColor: HAIRLINE_SOFT }}
          >
            <span className="text-[10px] truncate" style={{ color: FG }}>{r.file}</span>
            <span className="text-[9px] tabular-nums shrink-0" style={{ color: FG_FAINT }}>:{r.line}</span>
            <span className="text-[9px] tabular-nums shrink-0 px-1.5 py-0.5" style={{ background: ACCENT, color: ACCENT_FG }}>{r.score}</span>
          </motion.div>
        ))}
      </div>
    </div>
  );
}

const SEARCH_RESULTS = [
  { file: "src/middleware.ts", line: 26, score: "0.94" },
  { file: "src/auth/jwt.py", line: 42, score: "0.91" },
  { file: "src/auth/service.py", line: 18, score: "0.87" },
];

function FeatureChatViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  const [n, setN] = useState(0);

  useEffect(() => {
    if (!inView) return;
    const t = setInterval(() => {
      setN((v) => (v >= CHAT.length ? (clearInterval(t), v) : v + 1));
    }, 600);
    return () => clearInterval(t);
  }, [inView]);

  return (
    <div ref={ref} className="space-y-1.5" style={{ fontFamily: fontMono }}>
      {CHAT.slice(0, n).map((m, i) => (
        <motion.div
          key={i}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
        >
          <div
            className="text-[10px] px-2.5 py-1.5 max-w-[88%] leading-snug"
            style={
              m.role === "user"
                ? { background: FG, color: BG }
                : { background: BG, color: FG, border: `1px solid ${HAIRLINE}` }
            }
          >
            {m.text}
          </div>
        </motion.div>
      ))}
    </div>
  );
}

const CHAT = [
  { role: "user", text: "Where is JWT validated?" },
  { role: "ai", text: "→ middleware.ts:26 calls verify_token()" },
  { role: "ai", text: "→ then jwt.decode() in jwt.py:42" },
];

/* AST viz — rendered inside an "ink" card → uses INVERTED variables */
function FeatureASTViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  return (
    <div ref={ref} className="space-y-2" style={{ fontFamily: fontMono }}>
      <div className="grid grid-cols-3 gap-1.5">
        {LANGS.map((l, i) => (
          <motion.div
            key={l.code}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={inView ? { opacity: 1, scale: 1 } : {}}
            transition={{ delay: i * 0.06 }}
            className="px-1.5 py-1 text-center border"
            style={{ borderColor: INV_HAIRLINE, color: INV_FG }}
          >
            <div className="text-[10px] font-bold tracking-wider">{l.code}</div>
            <div className="text-[8px] uppercase mt-0.5" style={{ color: INV_FG_SUBTLE }}>{l.name}</div>
          </motion.div>
        ))}
      </div>
      <div className="text-[9px] leading-relaxed pt-2" style={{ color: INV_FG_MUTED }}>
        <div>class AuthService {"{"}</div>
        <div className="pl-3" style={{ color: ACCENT }}>├── verify_token()</div>
        <div className="pl-3" style={{ color: ACCENT }}>├── refresh_session()</div>
        <div className="pl-3" style={{ color: ACCENT }}>└── revoke_token()</div>
        <div>{"}"}</div>
      </div>
    </div>
  );
}

const LANGS = [
  { code: "PY", name: "Python" },
  { code: "TS", name: "TS/JS" },
  { code: "JV", name: "Java" },
  { code: "GO", name: "Go" },
  { code: "C#", name: "C#" },
  { code: "RS", name: "Rust" },
];

/* Graph viz —
   `inverted=false`  → rendered on page bg  (use page FG vars)
   `inverted=true`   → rendered on inverted panel (use INV FG vars) */
function FeatureGraphViz({ inverted = false }: { inverted?: boolean }) {
  const ref = useRef<SVGSVGElement>(null);
  const inView = useInView(ref, { once: true });
  const strokeColor = inverted ? INV_FG_FAINT : FG_FAINT;
  const textColor = inverted ? INV_FG : FG;
  const nodeFill = inverted ? INV_BG : BG_ELEV;

  return (
    <svg ref={ref} viewBox="0 0 320 130" className="w-full">
      {GRAPH_EDGES.map(([a, b], i) => {
        const na = GRAPH_NODES.find((n) => n.id === a)!;
        const nb = GRAPH_NODES.find((n) => n.id === b)!;
        return (
          <motion.line
            key={i}
            x1={na.x} y1={na.y} x2={nb.x} y2={nb.y}
            stroke={strokeColor}
            strokeWidth={0.8}
            strokeDasharray="3 2"
            initial={{ pathLength: 0 }}
            animate={inView ? { pathLength: 1 } : {}}
            transition={{ duration: 0.6, delay: i * 0.08 }}
          />
        );
      })}
      {GRAPH_NODES.map((n, i) => (
        <motion.g
          key={n.id}
          initial={{ opacity: 0, scale: 0 }}
          animate={inView ? { opacity: 1, scale: 1 } : {}}
          transition={{ delay: 0.2 + i * 0.06, type: "spring", stiffness: 220, damping: 18 }}
        >
          <rect
            x={n.x - 32}
            y={n.y - 8}
            width={64}
            height={16}
            fill={nodeFill}
            stroke={n.hot ? ACCENT : strokeColor}
            strokeWidth={n.hot ? 1.2 : 0.7}
          />
          {n.hot && <rect x={n.x - 32} y={n.y - 8} width={3} height={16} fill={ACCENT} />}
          <text
            x={n.x}
            y={n.y + 3}
            textAnchor="middle"
            fontSize={8}
            fontFamily="'JetBrains Mono', monospace"
            fill={textColor}
          >
            {n.label}
          </text>
        </motion.g>
      ))}
    </svg>
  );
}

const GRAPH_NODES = [
  { id: "app", label: "main.py", x: 160, y: 16, hot: true },
  { id: "router", label: "router.py", x: 70, y: 56 },
  { id: "svc", label: "service.py", x: 250, y: 56 },
  { id: "auth", label: "auth.py", x: 40, y: 100, hot: true },
  { id: "db", label: "models.py", x: 160, y: 100 },
  { id: "cache", label: "cache.py", x: 280, y: 100 },
];
const GRAPH_EDGES = [
  ["app", "router"], ["app", "svc"],
  ["router", "auth"], ["router", "db"],
  ["svc", "db"], ["svc", "cache"],
];

function FeatureIncrementalViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  return (
    <div ref={ref} className="space-y-1" style={{ fontFamily: fontMono }}>
      {INDEX_FILES.map((f, i) => (
        <motion.div
          key={f.path}
          initial={{ opacity: 0 }}
          animate={inView ? { opacity: 1 } : {}}
          transition={{ delay: i * 0.1 }}
          className="flex items-center gap-2 text-[10px]"
        >
          <span
            className="w-4 text-center"
            style={{ color: f.s === "M" ? "#FF8800" : f.s === "A" ? ACCENT : FG_FAINT }}
          >
            {f.s === "M" ? "M" : f.s === "A" ? "+" : "·"}
          </span>
          <span style={{ color: f.s === "U" ? FG_FAINT : FG, textDecoration: f.s === "U" ? "line-through" : "none" }}>
            {f.path}
          </span>
          {f.s !== "U" && (
            <motion.div
              className="ml-auto h-0.5"
              style={{ background: ACCENT, width: 0 }}
              initial={{ width: 0 }}
              animate={inView ? { width: 24 } : { width: 0 }}
              transition={{ duration: 0.4, delay: 0.4 + i * 0.08 }}
            />
          )}
        </motion.div>
      ))}
    </div>
  );
}

const INDEX_FILES = [
  { path: "auth/middleware.ts", s: "M" },
  { path: "auth/jwt.py", s: "U" },
  { path: "auth/service.py", s: "M" },
  { path: "auth/new.py", s: "A" },
  { path: "config/auth.py", s: "U" },
];

function FeatureRetrievalViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  return (
    <div ref={ref} className="space-y-1.5" style={{ fontFamily: fontMono }}>
      <div className="flex items-center gap-1.5 text-[9px] uppercase tracking-wider mb-2" style={{ color: FG_SUBTLE }}>
        <span className="px-1.5 py-0.5 border" style={{ borderColor: HAIRLINE }}>VEC</span>
        <span>+</span>
        <span className="px-1.5 py-0.5 border" style={{ borderColor: HAIRLINE }}>BM25</span>
        <span>=</span>
        <span className="px-1.5 py-0.5" style={{ background: FG, color: BG }}>RRF</span>
      </div>
      {RRF.map((r, i) => (
        <motion.div
          key={i}
          initial={{ opacity: 0 }}
          animate={inView ? { opacity: 1 } : {}}
          transition={{ delay: 0.2 + i * 0.08 }}
          className="flex items-center gap-2 text-[10px]"
        >
          <span className="tabular-nums w-3" style={{ color: FG_FAINT }}>{i + 1}</span>
          <span className="truncate flex-1" style={{ color: FG }}>{r.file}</span>
          <div className="h-1 w-16 relative" style={{ background: HAIRLINE }}>
            <motion.div
              className="absolute inset-y-0 left-0"
              style={{ background: FG }}
              initial={{ width: 0 }}
              animate={inView ? { width: `${r.s}%` } : { width: 0 }}
              transition={{ duration: 0.6, delay: 0.4 + i * 0.08 }}
            />
          </div>
        </motion.div>
      ))}
    </div>
  );
}

const RRF = [
  { file: "middleware.ts", s: 95 },
  { file: "jwt.py", s: 87 },
  { file: "service.py", s: 76 },
  { file: "config/auth.py", s: 48 },
];

const FEATURES: FeatureCard[] = [
  {
    num: "01",
    title: "Semantic search.",
    kicker: "Hybrid retrieval",
    desc: "Ask in plain language. Hybrid vector + BM25 + RRF fusion locates the exact lines you mean.",
    icon: Search,
    viz: <FeatureSearchViz />,
    span: "md:col-span-7",
  },
  {
    num: "02",
    title: "Code chat.",
    kicker: "Multi-agent",
    desc: "Conversational answers with file references. Orchestrator routes to chat or analysis agents.",
    icon: MessageSquare,
    viz: <FeatureChatViz />,
    span: "md:col-span-5",
  },
  {
    num: "03",
    title: "Multi-lang AST.",
    kicker: "Tree-sitter",
    desc: "Six languages parsed into a structural index. Symbols, classes, calls, imports — all linked.",
    icon: Code2,
    ink: true,
    viz: <FeatureASTViz />,
    span: "md:col-span-4",
  },
  {
    num: "04",
    title: "Knowledge graph.",
    kicker: "Neo4j-backed",
    desc: "Every dependency, every call chain, every class hierarchy — traversable from any entry point.",
    icon: GitBranch,
    viz: <FeatureGraphViz />,
    span: "md:col-span-8",
  },
  {
    num: "05",
    title: "Incremental indexing.",
    kicker: "Symbol-level diff",
    desc: "Re-index only what moved. No full rebuilds, no waiting. The graph stays fresh continuously.",
    icon: GitCommitHorizontal,
    viz: <FeatureIncrementalViz />,
    span: "md:col-span-6",
  },
  {
    num: "06",
    title: "Smart pipeline.",
    kicker: "RRF + MMR",
    desc: "Reciprocal Rank Fusion merges signals. Maximal Marginal Relevance eliminates redundant results.",
    icon: Layers,
    viz: <FeatureRetrievalViz />,
    span: "md:col-span-6",
  },
];

function FeatureCardComp({ f }: { f: FeatureCard }) {
  const bg = f.ink ? INV_BG : BG_ELEV;
  const fg = f.ink ? INV_FG : FG;
  const subFg = f.ink ? INV_FG_MUTED : FG_MUTED;
  const border = f.ink ? INV_HAIRLINE : HAIRLINE;
  const kickerColor = f.ink ? ACCENT : FG;
  const numColor = f.ink ? INV_FG_SUBTLE : FG_SUBTLE;

  return (
    <motion.article
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-50px" }}
      transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
      className={`relative border rounded-[var(--radius)] overflow-hidden ${f.span} group`}
      style={{ background: bg, color: fg, borderColor: border, minHeight: 340 }}
    >
      <div className="flex items-baseline justify-between px-6 pt-5 pb-3 border-b" style={{ borderColor: border, fontFamily: fontMono, fontSize: 10, letterSpacing: "0.18em" }}>
        <span className="uppercase" style={{ color: numColor }}>N° {f.num}</span>
        <span className="uppercase" style={{ color: kickerColor }}>{f.kicker}</span>
      </div>

      <div className="px-6 pt-5 pb-6">
        <h3
          className="text-[clamp(1.6rem,3.5vw,2.5rem)] leading-[0.95] tracking-[-0.03em] font-bold mb-3"
          style={{ fontFamily: fontDisplay, fontStretch: "82%" }}
        >
          {f.title}
        </h3>
        <p className="text-[13px] leading-relaxed max-w-[42ch]" style={{ color: subFg }}>
          {f.desc}
        </p>
      </div>

      <div className="px-6 pb-6 pt-2 mt-auto">
        {f.viz}
      </div>

      <Plus className="absolute -top-2.5 -left-2.5 h-5 w-5" style={{ color: f.ink ? ACCENT : FG }} strokeWidth={1.5} />
    </motion.article>
  );
}

/* ═══════════════════════════════════════════════════════════════════════════
   PROCESS — 3 steps
   ═══════════════════════════════════════════════════════════════════════════ */

function StepRow({ num, title, body, detail, viz, last }: {
  num: string;
  title: string;
  body: string;
  detail: string;
  viz: React.ReactNode;
  last?: boolean;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: 0.6 }}
      className="grid grid-cols-12 gap-4 py-10 lg:py-14"
      style={{ borderBottom: last ? "none" : `1px solid ${HAIRLINE}` }}
    >
      <div className="col-span-12 md:col-span-2">
        <div
          className="text-[clamp(4rem,9vw,8rem)] leading-none font-bold tabular-nums"
          style={{ fontFamily: fontDisplay, fontStretch: "75%", color: FG }}
        >
          {num}
        </div>
      </div>
      <div className="col-span-12 md:col-span-6 flex flex-col justify-between">
        <div>
          <div className="text-[11px] uppercase tracking-[0.22em] mb-3" style={{ fontFamily: fontMono, color: FG_SUBTLE }}>
            {detail}
          </div>
          <h3
            className="text-[clamp(2rem,4.5vw,3.5rem)] leading-[0.95] tracking-[-0.035em] font-bold mb-4"
            style={{ fontFamily: fontDisplay, fontStretch: "82%", color: FG }}
          >
            {title}
          </h3>
          <p className="text-[15px] leading-relaxed max-w-[48ch]" style={{ color: FG_MUTED }}>
            {body}
          </p>
        </div>
      </div>
      <div className="col-span-12 md:col-span-4">
        <div className="border rounded-[var(--radius)] h-full p-4 lg:p-5" style={{ borderColor: HAIRLINE, background: BG, minHeight: 180 }}>
          {viz}
        </div>
      </div>
    </motion.div>
  );
}

function StepConnectViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  const [p, setP] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const t = setInterval(() => setP((v) => (v >= 100 ? (clearInterval(t), 100) : v + 2)), 30);
    return () => clearInterval(t);
  }, [inView]);
  const status = p < 30 ? "cloning" : p < 60 ? "detecting" : p < 90 ? "parsing AST" : "ready";
  return (
    <div ref={ref} className="space-y-3" style={{ fontFamily: fontMono, fontSize: 11 }}>
      <div className="flex items-center gap-2">
        <GitBranch className="h-3 w-3" style={{ color: FG }} />
        <span style={{ color: FG }}>github.com/team/api</span>
      </div>
      <div className="h-1 w-full" style={{ background: HAIRLINE }}>
        <motion.div className="h-full" style={{ background: FG, width: `${p}%` }} />
      </div>
      <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.15em]">
        <span style={{ color: FG_SUBTLE }}>{status}</span>
        <span className="tabular-nums" style={{ color: FG }}>{p}%</span>
      </div>
    </div>
  );
}

function StepIndexViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  const [phase, setPhase] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const ts = [
      setTimeout(() => setPhase(1), 300),
      setTimeout(() => setPhase(2), 900),
      setTimeout(() => setPhase(3), 1500),
      setTimeout(() => setPhase(4), 2100),
    ];
    return () => ts.forEach(clearTimeout);
  }, [inView]);

  const phases = [
    { label: "AST", value: "1,247 symbols" },
    { label: "NEO4J", value: "3,891 edges" },
    { label: "VECTOR", value: "1,247 embeddings" },
    { label: "LLM", value: "summaries done" },
  ];

  return (
    <div ref={ref} className="space-y-2" style={{ fontFamily: fontMono, fontSize: 11 }}>
      {phases.map((p, i) => (
        <motion.div
          key={p.label}
          initial={{ opacity: 0, x: -6 }}
          animate={phase >= i + 1 ? { opacity: 1, x: 0 } : {}}
          transition={{ duration: 0.25 }}
          className="flex items-center justify-between border-b py-1.5"
          style={{ borderColor: HAIRLINE_SOFT }}
        >
          <div className="flex items-center gap-2">
            <span
              className="px-1.5 py-0.5 text-[9px] tracking-wider"
              style={{
                background: phase >= i + 1 ? FG : HAIRLINE,
                color: phase >= i + 1 ? BG : FG_SUBTLE,
              }}
            >
              {p.label}
            </span>
            <span style={{ color: FG }}>{p.value}</span>
          </div>
          {phase >= i + 1 && (
            <motion.span initial={{ scale: 0 }} animate={{ scale: 1 }} style={{ color: FG }}>✓</motion.span>
          )}
        </motion.div>
      ))}
    </div>
  );
}

function StepAskViz() {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true });
  const [s, setS] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const ts = [
      setTimeout(() => setS(1), 300),
      setTimeout(() => setS(2), 900),
      setTimeout(() => setS(3), 1400),
    ];
    return () => ts.forEach(clearTimeout);
  }, [inView]);
  return (
    <div ref={ref} className="space-y-2" style={{ fontFamily: fontMono, fontSize: 11 }}>
      <div className="flex items-start gap-2 border p-2.5" style={{ borderColor: HAIRLINE, background: BG_ELEV }}>
        <Search className="h-3 w-3 mt-0.5 shrink-0" style={{ color: FG }} />
        <span style={{ color: FG }}>Where is rate limiting?</span>
      </div>
      {s >= 2 && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="pl-2 space-y-1">
          <div className="flex items-center gap-2">
            <span style={{ color: ACCENT }}>▸</span>
            <span style={{ color: FG }}>middleware.ts:42</span>
            <span style={{ color: FG_SUBTLE }}>rate_limit()</span>
          </div>
          {s >= 3 && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2">
              <span style={{ color: ACCENT }}>▸</span>
              <span style={{ color: FG }}>utils/limiter.py:8</span>
              <span style={{ color: FG_SUBTLE }}>TokenBucket</span>
            </motion.div>
          )}
        </motion.div>
      )}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════════════════
   ROOT COMPONENT
   ═══════════════════════════════════════════════════════════════════════════ */

export function DashBoardPage() {
  const router = useRouter();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  const heroRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: heroRef, offset: ["start start", "end start"] });
  const heroY = useTransform(scrollYProgress, [0, 1], [0, 60]);

  const handleStart = useCallback(() => {
    router.push(isAuthenticated ? "/search" : "/login");
  }, [router, isAuthenticated]);

  return (
    <div
      className="min-h-screen relative overflow-x-hidden"
      style={{ background: "transparent", color: FG, fontFamily: "\"Recursive\", system-ui, sans-serif" }}
    >
      <Masthead
        onSignIn={() => router.push("/login")}
        onDashboard={() => router.push("/search")}
        isAuthenticated={isAuthenticated}
      />

      {/* ─── HERO ──────────────────────────────────────────────────────── */}
      <section ref={heroRef} className="relative pt-[88px]">
        <div className="max-w-[1400px] mx-auto px-6 lg:px-10">
          <div className="flex items-end justify-between pt-8 pb-6 border-b" style={{ borderColor: HAIRLINE, fontFamily: fontMono }}>
            <div className="flex items-baseline gap-5">
              <span className="text-[11px] tracking-[0.22em] uppercase" style={{ color: FG_FAINT }}>§ 01</span>
              <span className="text-[12px] tracking-[0.18em] uppercase font-medium" style={{ color: FG }}>Dashboard</span>
            </div>
            <div className="items-center gap-3 text-[11px] tracking-[0.18em] uppercase hidden md:flex" style={{ color: FG_FAINT }}>
              <span>Internal use only</span>
              <span>·</span>
              <span>Engineering platform</span>
            </div>
          </div>

          <motion.div style={{ y: heroY }} className="grid grid-cols-12 gap-6 lg:gap-8 pt-12 lg:pt-20 pb-16 lg:pb-24">
            <div className="col-span-12 lg:col-span-8">
              <motion.div
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
              >
                <DisplayHeading>
                  Stop<br />
                  reading<br />
                  code<span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontStretch: "100%", color: FG }}>.</span>
                </DisplayHeading>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.4 }}
                className="mt-6 lg:mt-10 flex items-baseline gap-4 flex-wrap"
              >
                <span
                  className="text-[clamp(1.8rem,4.5vw,4rem)] leading-none italic"
                  style={{ fontFamily: fontEditorial, color: FG }}
                >
                  Ask it
                </span>
                <span
                  className="text-[clamp(1.6rem,4vw,3.5rem)] leading-none font-bold tracking-tight"
                  style={{ fontFamily: fontDisplay, fontStretch: "82%", color: FG }}
                >
                  instead.
                </span>
                <span className="inline-block h-3 w-12 ml-2 -mb-1" style={{ background: ACCENT }} />
              </motion.div>

              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.7, delay: 0.7 }}
                className="mt-10 lg:mt-14 grid grid-cols-12 gap-4"
              >
                <p className="col-span-12 md:col-span-7 text-[15px] lg:text-[16px] leading-[1.55] max-w-[44ch]" style={{ color: FG_MUTED }}>
                  The company&apos;s codebases — parsed, graphed, and searchable. Tree-sitter for AST, Neo4j for relationships, hybrid retrieval for the answers. Ask in plain English, land on exact lines.
                </p>
                <div className="col-span-12 md:col-span-5 flex flex-col gap-3 self-end">
                  <Button
                    onClick={handleStart}
                    className="group relative w-full justify-between px-6 py-4 h-auto rounded-[var(--radius)] border uppercase hover:opacity-90"
                    style={{ background: INV_BG, color: INV_FG, borderColor: INV_BG, fontFamily: fontMono, fontSize: 13, letterSpacing: "0.14em" }}
                  >
                    <span>{isAuthenticated ? "Open search" : "Sign in"}</span>
                    <ArrowRight className="h-4 w-4 group-hover:translate-x-1 transition-transform" />
                    <span className="absolute -top-1.5 -right-1.5 h-3 w-3 rounded-sm" style={{ background: ACCENT }} />
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => document.getElementById("brief")?.scrollIntoView({ behavior: "smooth" })}
                    className="group w-full justify-between px-6 py-4 h-auto rounded-[var(--radius)] border uppercase hover:opacity-80 bg-transparent hover:bg-transparent"
                    style={{ borderColor: FG, color: FG, fontFamily: fontMono, fontSize: 13, letterSpacing: "0.14em" }}
                  >
                    <span>What you can do</span>
                    <ArrowRight className="h-4 w-4 group-hover:translate-x-1 transition-transform" />
                  </Button>
                </div>
              </motion.div>
            </div>

            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.8, delay: 0.5, ease: [0.16, 1, 0.3, 1] }}
              className="col-span-12 lg:col-span-4 lg:pt-8 relative"
            >
              <div className="text-[11px] tracking-[0.2em] uppercase mb-3 flex items-center justify-between" style={{ fontFamily: fontMono, color: FG_SUBTLE }}>
                <span>Fig.&nbsp;01&nbsp;—&nbsp;Demo</span>
                <span style={{ color: FG }}>●&nbsp;LIVE</span>
              </div>
              <HeroTerminal />
              <div className="mt-3 text-[10px] tracking-[0.18em] uppercase italic" style={{ fontFamily: fontEditorial, color: FG_SUBTLE }}>
                ↑ Indexing a 12k-file repository in 90 seconds.
              </div>
            </motion.div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.6 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-6 lg:gap-12 py-10 border-t border-b"
            style={{ borderColor: HAIRLINE }}
          >
            <StatTile value={23} label="Repos indexed" />
            <StatTile value={847} label="Symbols in graph" suffix="K" />
            <StatTile value={12400} label="Queries this month" />
            <StatTile value={6} label="Languages supported" />
          </motion.div>
        </div>
      </section>

      {/* ─── §02 — THE BRIEF / FEATURES ─────────────────────────────── */}
      <section id="brief" className="relative py-20 lg:py-28">
        <div className="max-w-[1400px] mx-auto px-6 lg:px-10">
          <SectionMarker number="02" label="Capabilities" right="What you can do here" />

          <div className="grid grid-cols-12 gap-6 mb-14 lg:mb-20">
            <div className="col-span-12 lg:col-span-8">
              <h2
                className="text-[clamp(2.8rem,7vw,6rem)] leading-[0.95] tracking-[-0.035em] font-bold"
                style={{ fontFamily: fontDisplay, fontStretch: "78%", color: FG }}
              >
                Six capabilities,
                <br />
                across every
                <br />
                <span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontWeight: 400 }}>internal</span> repo.
              </h2>
            </div>
            <div className="col-span-12 lg:col-span-4 lg:pt-4 flex flex-col justify-end">
              <p className="text-[14px] lg:text-[15px] leading-[1.6] max-w-[34ch]" style={{ color: FG_MUTED }}>
                Everything below is what the platform actually does — for engineers, by engineers. New on the team? Skim the cards to see what&apos;s available.
              </p>
              <div className="mt-4 text-[11px] tracking-[0.2em] uppercase" style={{ fontFamily: fontMono, color: FG_FAINT }}>
                ─── handbook
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-4 lg:gap-6">
            {FEATURES.map((f) => (
              <FeatureCardComp key={f.num} f={f} />
            ))}
          </div>
        </div>
      </section>

      {/* ─── §03 — PROCESS / HOW IT WORKS ────────────────────────────── */}
      <section className="relative py-20 lg:py-28" style={{ background: BG_ELEV, borderTop: `1px solid ${HAIRLINE}`, borderBottom: `1px solid ${HAIRLINE}` }}>
        <div className="max-w-[1400px] mx-auto px-6 lg:px-10">
          <SectionMarker number="03" label="Pipeline" right="What happens behind the scenes" />

          <div className="grid grid-cols-12 gap-6 mb-10 lg:mb-16">
            <div className="col-span-12 lg:col-span-7">
              <h2
                className="text-[clamp(2.5rem,6vw,5.5rem)] leading-[0.92] tracking-[-0.035em] font-bold"
                style={{ fontFamily: fontDisplay, fontStretch: "78%", color: FG }}
              >
                When a repo lands here,
                <br />
                <span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontWeight: 400 }}>here&apos;s what runs.</span>
              </h2>
            </div>
          </div>

          <div>
            <StepRow
              num="01"
              detail="STAGE I · CLONE"
              title="Repo is pulled in."
              body="Once a maintainer drops a GitHub URL into /repositories, the celery worker clones it and detects every language present. Tree-sitter then parses each source file into an AST. Typical: under two minutes."
              viz={<StepConnectViz />}
            />
            <StepRow
              num="02"
              detail="STAGE II · INDEX"
              title="The graph builds itself."
              body="Entity extractors map relationships between symbols, classes, calls, and imports into Neo4j. Embeddings land in Qdrant. LLM agents write summaries. All four stages run in parallel — no blocking."
              viz={<StepIndexViz />}
            />
            <StepRow
              num="03"
              detail="STAGE III · QUERY"
              title="Anyone can ask."
              body="Once indexed, the repo is queryable from /search or /chat by every engineer on the team. Hybrid retrieval picks the right answer; the graph lets you trace call chains in seconds."
              viz={<StepAskViz />}
              last
            />
          </div>
        </div>
      </section>

      {/* ─── §04 — CTA (always inverted) ───────────────────────────────── */}
      <section className="relative py-24 lg:py-36" style={{ background: INV_BG, color: INV_FG }}>
        <div className="max-w-[1400px] mx-auto px-6 lg:px-10">
          <div className="flex items-end justify-between mb-8 pb-3 border-b" style={{ borderColor: INV_HAIRLINE, fontFamily: fontMono }}>
            <div className="flex items-baseline gap-4">
              <span className="text-[11px] tracking-[0.22em] uppercase" style={{ color: INV_FG_SUBTLE }}>§ 04</span>
              <span className="text-[12px] tracking-[0.18em] uppercase font-medium">Invitation</span>
            </div>
            <span className="text-[11px] tracking-[0.18em] uppercase hidden sm:inline" style={{ color: INV_FG_SUBTLE }}>2026 — Vol. 01</span>
          </div>

          <div className="grid grid-cols-12 gap-6 lg:gap-8">
            <div className="col-span-12 lg:col-span-9">
              <motion.h2
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                className="text-[clamp(3.5rem,11vw,12rem)] leading-[0.86] tracking-[-0.045em] font-bold"
                style={{ fontFamily: fontDisplay, fontStretch: "75%", color: INV_FG }}
              >
                Stop reading
                <br />
                code<span style={{ fontFamily: fontEditorial, fontStyle: "italic" }}>.</span>
                <br />
                Start{" "}
                <span style={{ fontFamily: fontEditorial, fontStyle: "italic", fontWeight: 400 }}>asking</span>
                {" "}it.
              </motion.h2>

              <motion.div
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.6, delay: 0.3 }}
                className="mt-12 lg:mt-16 grid grid-cols-12 gap-4"
              >
                <p className="col-span-12 md:col-span-7 text-[16px] leading-[1.55] max-w-[50ch]" style={{ color: INV_FG_MUTED }}>
                  Every internal repo is queryable from here. Sign in with your company account to start —{" "}
                  <span style={{ fontFamily: fontEditorial, fontStyle: "italic" }}>or ping the platform team to onboard your repo.</span>
                </p>
                <div className="col-span-12 md:col-span-5 flex items-end">
                  <Button
                    onClick={handleStart}
                    className="group relative w-full justify-between px-6 py-5 h-auto rounded-[var(--radius)] uppercase font-bold hover:opacity-90"
                    style={{ background: ACCENT, color: ACCENT_FG, fontFamily: fontMono, fontSize: 13, letterSpacing: "0.16em" }}
                  >
                    <span>{isAuthenticated ? "Open search" : "Sign in to start"}</span>
                    <ArrowRight className="h-5 w-5 group-hover:translate-x-1 transition-transform" />
                  </Button>
                </div>
              </motion.div>

              <div className="mt-10 flex flex-wrap items-center gap-x-8 gap-y-2 text-[11px] tracking-[0.18em] uppercase" style={{ fontFamily: fontMono, color: INV_FG_SUBTLE }}>
                <span className="flex items-center gap-2"><span className="h-1 w-1 rounded-full" style={{ background: ACCENT }} /> SSO via company account</span>
                <span className="flex items-center gap-2"><span className="h-1 w-1 rounded-full" style={{ background: ACCENT }} /> 23 repos onboarded</span>
                <span className="flex items-center gap-2"><span className="h-1 w-1 rounded-full" style={{ background: ACCENT }} /> Self-hosted</span>
                <span className="flex items-center gap-2"><span className="h-1 w-1 rounded-full" style={{ background: ACCENT }} /> Slack: #eng-codebase</span>
              </div>
            </div>

            <div className="col-span-12 lg:col-span-3 lg:pt-8">
              <div className="border p-4" style={{ borderColor: INV_HAIRLINE }}>
                <div className="text-[10px] tracking-[0.2em] uppercase mb-3" style={{ fontFamily: fontMono, color: INV_FG_SUBTLE }}>
                  Fig. 02 — Knowledge graph
                </div>
                <FeatureGraphViz inverted />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ─── FOOTER / COLOPHON ──────────────────────────────────────────── */}
      <footer className="py-12 lg:py-16" style={{ background: BG, color: FG }}>
        <div className="max-w-[1400px] mx-auto px-6 lg:px-10">
          <div className="grid grid-cols-12 gap-6 pb-8 border-b" style={{ borderColor: HAIRLINE }}>
            <div className="col-span-12 md:col-span-6">
              <div
                className="text-[clamp(2.5rem,5vw,4rem)] leading-none font-bold tracking-tight"
                style={{ fontFamily: fontDisplay, fontStretch: "78%", color: FG }}
              >
                ENLES WIKI
              </div>
              <p className="mt-3 text-[13px] max-w-[40ch]" style={{ color: FG_MUTED }}>
                Internal code intelligence platform. Tree-sitter, Neo4j, Qdrant, LangGraph orchestration — running on company infra, indexed nightly.
              </p>
            </div>

            <div className="col-span-6 md:col-span-3">
              <div className="text-[10px] uppercase tracking-[0.22em] mb-3" style={{ fontFamily: fontMono, color: FG_FAINT }}>Quick links</div>
              <ul className="space-y-1.5 text-[12px]" style={{ color: FG_MUTED }}>
                <li>/search — semantic queries</li>
                <li>/repositories — manage indexed repos</li>
                <li>/admin — platform settings</li>
                <li>#eng-codebase — Slack channel</li>
              </ul>
            </div>

            <div className="col-span-6 md:col-span-3">
              <div className="text-[10px] uppercase tracking-[0.22em] mb-3" style={{ fontFamily: fontMono, color: FG_FAINT }}>Maintained with</div>
              <ul className="space-y-1.5 text-[12px]" style={{ color: FG_MUTED }}>
                <li>FastAPI · Next.js · LangGraph</li>
                <li>Neo4j · Qdrant · MongoDB</li>
                <li>Tree-sitter for AST parsing</li>
                <li>Set in Recursive (Variable)</li>
              </ul>
            </div>
          </div>

          <div className="mt-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-3 text-[11px] tracking-[0.16em] uppercase" style={{ fontFamily: fontMono, color: FG_SUBTLE }}>
            <span>© 2026 — Internal platform</span>
            <span className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full" style={{ background: ACCENT }} /> All systems operational</span>
            <span>v.04 · 2026</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
