"use client";

/**
 * Admin design-kit — shared primitives that give every admin page the same
 * voice as the System Overview (stats-dashboard) and Users Management screens:
 * the Recursive variable font, mono uppercase micro-labels, `// 01` section
 * markers, glassmorphic cards, ambient blur fields, count-up numerals and
 * animated status pills.
 *
 * Pages compose these instead of re-stating the aesthetic, so the whole admin
 * surface stays cohesive.
 */

import * as React from "react";
import { useRef, useEffect, useState } from "react";
import { motion, useMotionValue, useInView, animate as motionAnimate } from "framer-motion";
import { Search } from "lucide-react";

import { cn } from "@/libs/utils";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { TablePagination } from "@/components/ui/table-pagination";

/* ── Theme tokens ──────────────────────────────────────────────────────── */
export const fontDisplay = `"Recursive", system-ui, sans-serif`;
export const fontMono = `"Recursive", ui-monospace, monospace`;

const EASE = [0.16, 1, 0.3, 1] as const;

/* ── Count-up numeral ──────────────────────────────────────────────────── */
export function CountUp({
  to,
  prefix = "",
  suffix = "",
  decimals = 0,
  duration = 1.0,
}: {
  to: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  duration?: number;
}) {
  const ref = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-20px" });
  const mv = useMotionValue(0);
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!isInView) return;
    const controls = motionAnimate(mv, to, {
      duration,
      ease: EASE,
      onUpdate: (v) => setVal(v),
    });
    return controls.stop;
  }, [isInView, to, duration, mv]);

  const formatted =
    decimals > 0 ? val.toFixed(decimals) : Math.round(val).toLocaleString("en-US");

  return (
    <span ref={ref} className="tabular-nums font-bold">
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
}

/* ── Ambient backdrop lighting ─────────────────────────────────────────── */
export function AdminAmbience() {
  return (
    <>
      <div className="absolute top-[5%] right-[10%] size-[350px] rounded-full bg-primary/5 blur-[100px] pointer-events-none" />
      <div className="absolute bottom-[10%] left-[-5%] size-[400px] rounded-full bg-blue-500/[0.03] blur-[120px] pointer-events-none" />
    </>
  );
}

/* ── Page header ───────────────────────────────────────────────────────
 * Mirrors the Users Management header: a big count-up figure (or static
 * title), a mono uppercase eyebrow with an icon, and a right-aligned slot
 * for actions.
 */
export function AdminPageHeader({
  count,
  title,
  eyebrow,
  icon,
  loading,
  actions,
}: {
  /** Large count-up figure rendered as the headline. */
  count?: number;
  /** Static headline used when there is no count. */
  title?: string;
  /** Mono uppercase line beneath the headline. */
  eyebrow: string;
  icon?: React.ReactNode;
  loading?: boolean;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex items-end justify-between px-8 pt-8 pb-6 border-b border-border/40 shrink-0 relative z-10 gap-4">
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: EASE }}
      >
        <div
          className="text-[clamp(2.2rem,4vw,3rem)] leading-none font-bold tracking-[-0.03em] mb-1.5"
          style={{ fontFamily: fontDisplay, fontStretch: "80%", color: "var(--foreground)" }}
        >
          {loading ? (
            <span className="opacity-20 animate-pulse">—</span>
          ) : count !== undefined ? (
            <CountUp to={count} />
          ) : (
            title
          )}
        </div>
        <div
          className="text-xs tracking-[0.16em] uppercase text-muted-foreground/80 font-bold flex items-center gap-1.5"
          style={{ fontFamily: fontMono }}
        >
          {icon && <span className="text-primary">{icon}</span>}
          {eyebrow}
        </div>
      </motion.div>

      {actions && <div className="flex items-center gap-2.5 self-end">{actions}</div>}
    </div>
  );
}

/* ── Primary / ghost action buttons ────────────────────────────────────── */
export function PrimaryButton({
  className,
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "flex items-center gap-2 px-5 py-2.5 text-xs tracking-[0.12em] uppercase transition-all duration-300 hover:opacity-90 active:scale-[0.98] rounded-xl font-bold bg-primary text-primary-foreground hover:shadow-lg hover:shadow-primary/20 cursor-pointer relative z-10 disabled:opacity-50 disabled:pointer-events-none",
        className,
      )}
      style={{ fontFamily: fontMono }}
      {...props}
    >
      {children}
    </button>
  );
}

export function GhostButton({
  className,
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "flex items-center gap-2 px-3.5 py-2 text-xs tracking-[0.12em] uppercase transition-all duration-300 hover:opacity-90 active:scale-[0.98] border border-border/40 bg-card/45 rounded-xl text-muted-foreground hover:text-foreground cursor-pointer font-bold disabled:opacity-50 disabled:pointer-events-none",
        className,
      )}
      style={{ fontFamily: fontMono }}
      {...props}
    >
      {children}
    </button>
  );
}

/* ── Section marker (`// 02 · label`) ──────────────────────────────────── */
export function SectionMarker({
  number,
  label,
  right,
}: {
  number: string;
  label: string;
  right?: React.ReactNode;
}) {
  return (
    <div
      className="flex items-end justify-between pb-3 mb-6 border-b border-border/40"
      style={{ fontFamily: fontMono }}
    >
      <div className="flex items-baseline gap-2.5">
        <span className="text-xs tracking-[0.22em] text-primary font-semibold">// {number}</span>
        <span className="text-sm tracking-[0.2em] uppercase font-semibold text-foreground">
          {label}
        </span>
      </div>
      {right && (
        <span className="text-xs tracking-[0.18em] uppercase text-muted-foreground/60">
          {right}
        </span>
      )}
    </div>
  );
}

/* ── Stat tile ─────────────────────────────────────────────────────────── */
export function StatTile({
  label,
  value,
  sub,
  accent,
  loading,
  icon,
  decimals = 0,
  prefix = "",
}: {
  label: string;
  value: number | string;
  sub?: string;
  accent?: boolean;
  loading?: boolean;
  icon?: React.ReactNode;
  decimals?: number;
  prefix?: string;
}) {
  return (
    <div className="relative flex flex-col justify-between p-6 bg-card/25 backdrop-blur-md border border-border/40 rounded-2xl overflow-hidden transition-all duration-300 hover:border-primary/30 hover:bg-card/45 hover:shadow-lg hover:shadow-primary/[0.015] group">
      <div className="absolute top-0 right-0 w-24 h-24 bg-radial from-primary/5 to-transparent rounded-bl-full pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
      <div>
        <div className="flex items-center justify-between mb-4">
          <span
            className="text-xs uppercase tracking-[0.22em] font-semibold text-muted-foreground/80"
            style={{ fontFamily: fontMono }}
          >
            {label}
          </span>
          {icon && (
            <div
              className={cn(
                "p-2 rounded-xl border border-border/30 bg-muted/20 transition-all duration-300 group-hover:border-primary/20 group-hover:bg-primary/5",
                accent
                  ? "text-primary"
                  : "text-muted-foreground/70 group-hover:text-foreground",
              )}
            >
              {icon}
            </div>
          )}
        </div>
        {loading ? (
          <div className="space-y-2.5">
            <Skeleton className="h-9 w-28 rounded-lg" />
            {sub && <Skeleton className="h-3.5 w-36 rounded-md" />}
          </div>
        ) : (
          <div className="space-y-1">
            <div
              className="text-2xl leading-none font-bold tracking-tight"
              style={{
                fontFamily: fontDisplay,
                color: accent ? "var(--primary)" : "var(--foreground)",
              }}
            >
              {typeof value === "number" ? (
                <CountUp to={value} decimals={decimals} prefix={prefix} />
              ) : (
                value
              )}
            </div>
            {sub && (
              <div
                className="mt-1.5 text-xs tracking-[0.08em] text-muted-foreground/60 transition-colors duration-300 group-hover:text-muted-foreground/80"
                style={{ fontFamily: fontMono }}
              >
                {sub}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

/* ── Status pill ───────────────────────────────────────────────────────
 * Tone-driven capsule used for repo status, job status, account state, etc.
 */
export type PillTone = "emerald" | "primary" | "destructive" | "amber" | "sky" | "violet" | "muted";

const TONE_MAP: Record<PillTone, string> = {
  emerald: "bg-emerald-500/10 border-emerald-500/20 text-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.1)]",
  primary: "bg-primary/10 border-primary/20 text-primary shadow-[0_0_8px_rgba(var(--primary),0.1)]",
  destructive: "bg-destructive/10 border-destructive/25 text-destructive shadow-[0_0_8px_rgba(239,68,68,0.1)]",
  amber: "bg-amber-500/10 border-amber-500/20 text-amber-400 shadow-[0_0_8px_rgba(245,158,11,0.1)]",
  sky: "bg-sky-500/10 border-sky-500/20 text-sky-400 shadow-[0_0_8px_rgba(56,189,248,0.1)]",
  violet: "bg-violet-500/10 border-violet-500/20 text-violet-400 shadow-[0_0_8px_rgba(139,92,246,0.1)]",
  muted: "bg-muted/20 border-border/20 text-muted-foreground/70",
};

const DOT_MAP: Record<PillTone, string> = {
  emerald: "bg-emerald-400",
  primary: "bg-primary",
  destructive: "bg-destructive",
  amber: "bg-amber-400",
  sky: "bg-sky-400",
  violet: "bg-violet-400",
  muted: "bg-muted-foreground/50",
};

export function StatusPill({
  tone,
  children,
  dot,
  pulse,
  icon,
  className,
}: {
  tone: PillTone;
  children: React.ReactNode;
  /** Render a leading status dot. */
  dot?: boolean;
  /** Animate the dot with a ping (use for live/active states). */
  pulse?: boolean;
  icon?: React.ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs tracking-wider uppercase border font-semibold",
        TONE_MAP[tone],
        className,
      )}
      style={{ fontFamily: fontMono }}
    >
      {dot && (
        <span className={cn("size-1.5 rounded-full shrink-0 relative", DOT_MAP[tone])}>
          {pulse && (
            <span
              className={cn(
                "animate-ping absolute inline-flex h-full w-full rounded-full opacity-60",
                DOT_MAP[tone],
              )}
            />
          )}
        </span>
      )}
      {icon}
      {children}
    </span>
  );
}

/* ── Filter pill group ─────────────────────────────────────────────────── */
export function FilterPillGroup({
  options,
  value,
  onChange,
}: {
  options: { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="flex items-center gap-1.5 bg-muted/20 border border-border/40 rounded-xl p-1 backdrop-blur-sm">
      {options.map((opt) => (
        <button
          key={opt.value}
          onClick={() => onChange(opt.value)}
          className={cn(
            "px-3.5 py-1.5 text-xs tracking-[0.12em] uppercase rounded-lg transition-all duration-300 font-semibold cursor-pointer",
            value === opt.value
              ? "text-primary bg-primary/10 shadow-[0_0_8px_rgba(var(--primary),0.05)]"
              : "text-muted-foreground hover:text-foreground",
          )}
          style={{ fontFamily: fontMono }}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}

/* ── Search box ────────────────────────────────────────────────────────── */
export function SearchBox({
  value,
  onChange,
  placeholder = "Search…",
  className,
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "relative flex items-center gap-3 px-3.5 py-2 rounded-xl border border-border/40 bg-black/10 focus-within:border-primary/50 focus-within:bg-black/25 focus-within:shadow-[0_0_10px_rgba(var(--primary),0.08)] transition-all duration-300",
        className,
      )}
    >
      <Search className="size-3.5 shrink-0 text-muted-foreground/80" />
      <input
        type="search"
        placeholder={placeholder}
        className="flex-1 bg-transparent text-sm tracking-[0.04em] outline-none text-foreground placeholder:text-muted-foreground/50"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        style={{ fontFamily: fontMono }}
      />
    </div>
  );
}

/* ── Filter / toolbar row ──────────────────────────────────────────────── */
export function AdminToolbar({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-4 px-8 py-4 border-b border-border/40 bg-card/10 backdrop-blur-xs shrink-0 relative z-10">
      {children}
    </div>
  );
}

/* ── Empty state ───────────────────────────────────────────────────────── */
export function AdminEmptyState({ message }: { message: string }) {
  return (
    <div className="flex flex-col items-center justify-center h-72" style={{ fontFamily: fontMono }}>
      <div
        className="text-[4rem] font-bold tracking-[-0.04em] opacity-[0.06] mb-2"
        style={{ fontFamily: fontDisplay }}
      >
        00
      </div>
      <p className="text-xs tracking-[0.14em] uppercase text-muted-foreground/50 font-bold">
        {message}
      </p>
    </div>
  );
}

/* ── Table shell ───────────────────────────────────────────────────────
 * Wraps a <Table> in the glass roster container with a sticky pagination
 * footer, matching Users Management. Pass the table markup as children and
 * the pagination props for the footer.
 */
export function AdminTableShell({
  children,
  pagination,
}: {
  children: React.ReactNode;
  pagination?: {
    currentPage: number;
    totalPages: number;
    pageSize: number;
    totalItems: number;
    onPageChange: (page: number) => void;
    onPageSizeChange: (size: number) => void;
  };
}) {
  return (
    <div className="flex-1 min-h-0 flex flex-col overflow-hidden px-8 py-5 relative z-10">
      <div className="flex-1 min-h-0 border border-border/40 bg-card/15 backdrop-blur-md rounded-2xl overflow-hidden flex flex-col shadow-lg shadow-black/10">
        <div className="flex-1 overflow-auto">{children}</div>
        {pagination && (
          <div className="px-6 py-4 border-t border-border/40 bg-muted/5 mt-auto">
            <TablePagination {...pagination} />
          </div>
        )}
      </div>
    </div>
  );
}

/* ── Scrollable page wrapper (for analytics-style pages) ───────────────── */
export function AdminScrollPage({ children }: { children: React.ReactNode }) {
  return (
    <ScrollArea className="h-full">
      <div className="relative" style={{ fontFamily: fontDisplay }}>
        <AdminAmbience />
        {children}
      </div>
    </ScrollArea>
  );
}

/* ── Full-height page frame (for table pages) ──────────────────────────── */
export function AdminPageFrame({ children }: { children: React.ReactNode }) {
  return (
    <div
      className="flex flex-col w-full h-full relative"
      style={{ fontFamily: fontDisplay }}
    >
      <AdminAmbience />
      {children}
    </div>
  );
}

/* ── Active filter chip (shows current filter with a clear button) ────── */
export function ActiveFilterChip({
  label,
  value,
  onClear,
}: {
  label: string;
  value: string;
  onClear: () => void;
}) {
  return (
    <div
      className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-primary/30 bg-primary/10 text-xs font-semibold text-primary"
      style={{ fontFamily: fontMono }}
    >
      <span className="uppercase tracking-[0.14em]">{label}:</span>
      <span className="max-w-[140px] truncate">{value}</span>
      <button
        onClick={onClear}
        className="ml-1 size-4 flex items-center justify-center rounded-full hover:bg-primary/20 transition-colors cursor-pointer text-primary/70 hover:text-primary"
        aria-label={`Clear ${label} filter`}
      >
        ×
      </button>
    </div>
  );
}

/* ── Relation link — clickable text that navigates to a related entity ── */
export function RelationLink({
  children,
  href,
  className,
}: {
  children: React.ReactNode;
  href: string;
  className?: string;
}) {
  return (
    <a
      href={href}
      className={cn(
        "text-xs font-semibold text-primary hover:underline underline-offset-2 transition-colors cursor-pointer",
        className,
      )}
      style={{ fontFamily: fontMono }}
    >
      {children}
    </a>
  );
}
