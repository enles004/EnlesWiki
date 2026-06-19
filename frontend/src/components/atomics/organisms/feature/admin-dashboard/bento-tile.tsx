"use client";

import Link from "next/link";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/libs/utils";

export type BentoVariant = "default" | "ok" | "err" | "hero";

const VARIANT_CLASSES: Record<BentoVariant, string> = {
  default: "border-border/40 bg-card/20",
  ok: "border-emerald-500/30 bg-gradient-to-br from-emerald-500/[0.07] to-card/20",
  err: "border-destructive/30 bg-gradient-to-br from-destructive/[0.06] to-card/20",
  hero: "border-primary/35 bg-gradient-to-br from-primary/[0.09] to-card/20",
};

interface BentoTileProps {
  span: number;
  variant?: BentoVariant;
  href?: string;
  loading?: boolean;
  label?: React.ReactNode;
  className?: string;
  children: React.ReactNode;
}

export function BentoTile({ span, variant = "default", href, loading, label, className, children }: BentoTileProps) {
  const body = (
    <div
      className={cn(
        "relative h-full rounded-2xl border p-4 backdrop-blur-md transition-all duration-300 overflow-hidden",
        VARIANT_CLASSES[variant],
        href && "hover:border-primary/40 hover:bg-card/40 cursor-pointer",
        className
      )}
    >
      {label && (
        <span className="block text-[10px] uppercase tracking-[0.18em] text-muted-foreground/60 font-mono mb-2">
          {label}
        </span>
      )}
      {loading ? <Skeleton className="h-12 w-full rounded-lg" /> : children}
    </div>
  );

  return (
    <div className="min-w-0" style={{ gridColumn: `span ${span} / span ${span}` }}>
      {href ? <Link href={href} className="block h-full">{body}</Link> : body}
    </div>
  );
}
