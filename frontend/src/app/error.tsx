"use client";

import { useEffect } from "react";
import Link from "next/link";
import { RefreshCcw, Home, Bug, MoveLeft } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="relative min-h-screen w-full flex flex-col items-center justify-center overflow-hidden bg-background">
      <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-5%] right-[-5%] w-[35%] h-[35%] rounded-full bg-rose-600/8 blur-[120px] animate-pulse [animation-duration:8s]" />
        <div className="absolute bottom-[-5%] left-[-5%] w-[35%] h-[35%] rounded-full bg-orange-600/8 blur-[120px] animate-pulse [animation-duration:10s] [animation-delay:3s]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full h-full bg-[radial-gradient(circle_at_center,transparent_0%,rgba(0,0,0,0.3)_100%)]" />
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#80808006_1px,transparent_1px),linear-gradient(to_bottom,#80808006_1px,transparent_1px)] bg-[size:32px_32px]" />
      </div>

      <div className="relative z-10 flex flex-col items-center text-center px-6 max-w-2xl">
        <div className="relative mb-8">
          <div className="absolute inset-0 blur-3xl bg-rose-500/15 rounded-full animate-pulse [animation-duration:6s]" />
          <div
            className="text-[10rem] sm:text-[14rem] font-black leading-none tracking-tighter select-none"
            style={{
              fontVariationSettings: '"MONO" 0, "CASL" 0.85, "wght" 900, "slnt" 0',
              background: "linear-gradient(180deg, hsl(var(--foreground)) 30%, hsl(var(--foreground) / 0.15))",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
          >
            500
          </div>
        </div>

        <div className="space-y-4 mb-12">
          <h2
            className="text-2xl sm:text-4xl font-bold tracking-tight"
            style={{
              fontVariationSettings: '"MONO" 0, "CASL" 0.6, "wght" 700, "slnt" 0',
            }}
          >
            Something went wrong.
          </h2>
          <p
            className="text-muted-foreground text-sm sm:text-base max-w-md mx-auto leading-relaxed"
            style={{
              fontVariationSettings: '"MONO" 0, "CASL" 0.3, "wght" 400, "slnt" 0',
            }}
          >
            An unexpected error occurred. Our team has been notified — or
            you can try recovering below.
          </p>
          {error.digest && (
            <p
              className="text-[11px] tracking-[0.2em] uppercase text-muted-foreground/50 mt-4 font-mono"
              style={{ fontVariationSettings: '"MONO" 1, "CASL" 0, "wght" 500, "slnt" 0' }}
            >
              Error ref: {error.digest}
            </p>
          )}
        </div>

        <div className="flex flex-col sm:flex-row items-center gap-4 w-full sm:w-auto">
          <Button
            variant="outline"
            onClick={reset}
            className="w-full sm:w-auto min-w-[160px] h-12 rounded-xl border-border/50 bg-white/5 backdrop-blur-md hover:bg-white/10 transition-all duration-300 gap-2 px-6"
          >
            <RefreshCcw className="h-4 w-4" />
            Try Again
          </Button>

          <Button
            asChild
            className="w-full sm:w-auto min-w-[160px] h-12 rounded-xl bg-gradient-to-r from-rose-600 to-orange-600 hover:from-rose-700 hover:to-orange-700 text-white shadow-lg shadow-rose-500/20 hover:shadow-rose-500/40 transition-all duration-300 gap-2 px-6"
          >
            <Link href="/">
              <Home className="h-4 w-4" />
              Back Home
            </Link>
          </Button>
        </div>

        <div className="mt-24 pt-8 border-t border-white/5 w-full max-w-xs flex items-center justify-center gap-6">
          <Link
            href="javascript:history.back()"
            className="text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
          >
            <MoveLeft className="h-3 w-3" />
            Go Back
          </Link>
          <Link
            href="https://github.com/anomalyco/opencode/issues"
            className="text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
          >
            <Bug className="h-3 w-3" />
            Report
          </Link>
        </div>
      </div>

      <div className="absolute top-1/3 right-1/4 animate-bounce [animation-duration:12s]">
        <div className="h-2 w-2 rounded-full bg-rose-400/20 blur-sm" />
      </div>
      <div className="absolute bottom-1/4 left-1/4 animate-bounce [animation-duration:18s] [animation-delay:3s]">
        <div className="h-3 w-3 rounded-full bg-orange-400/15 blur-sm" />
      </div>
    </div>
  );
}
