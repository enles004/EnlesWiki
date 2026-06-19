"use client";

import Link from "next/link";
import { MoveLeft, Home, Search, Rocket } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="relative min-h-screen w-full flex flex-col items-center justify-center overflow-hidden bg-background">
      <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-blue-600/10 blur-[120px] animate-pulse [animation-duration:8s]" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] rounded-full bg-violet-600/10 blur-[120px] animate-pulse [animation-duration:10s] [animation-delay:2s]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full h-full bg-[radial-gradient(circle_at_center,transparent_0%,rgba(0,0,0,0.3)_100%)]" />
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#80808006_1px,transparent_1px),linear-gradient(to_bottom,#80808006_1px,transparent_1px)] bg-[size:32px_32px]" />
      </div>

      <div className="relative z-10 flex flex-col items-center text-center px-6 max-w-2xl">
        <div className="relative mb-8">
          <div className="absolute inset-0 blur-3xl bg-blue-500/15 rounded-full animate-pulse [animation-duration:6s]" />
          <div
            className="text-[10rem] sm:text-[14rem] font-black leading-none tracking-tighter select-none"
            style={{
              fontVariationSettings: '"MONO" 0, "CASL" 0.85, "wght" 900, "slnt" 0',
              background: "linear-gradient(180deg, hsl(var(--foreground)) 30%, hsl(var(--foreground) / 0.15))",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
          >
            404
          </div>
        </div>

        <div className="space-y-4 mb-12">
          <h2
            className="text-2xl sm:text-4xl font-bold tracking-tight"
            style={{
              fontVariationSettings: '"MONO" 0, "CASL" 0.6, "wght" 700, "slnt" 0',
            }}
          >
            Lost in the Knowledge Galaxy?
          </h2>
          <p
            className="text-muted-foreground text-sm sm:text-base max-w-md mx-auto leading-relaxed"
            style={{
              fontVariationSettings: '"MONO" 0, "CASL" 0.3, "wght" 400, "slnt" 0',
            }}
          >
            The page you&apos;re searching for has drifted into deep space — or
            never existed in this dimension.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row items-center gap-4 w-full sm:w-auto">
          <Button
            asChild
            variant="outline"
            className="w-full sm:w-auto min-w-[160px] h-12 rounded-xl border-border/50 bg-white/5 backdrop-blur-md hover:bg-white/10 transition-all duration-300 gap-2 px-6"
          >
            <Link href="javascript:history.back()">
              <MoveLeft className="h-4 w-4" />
              Go Back
            </Link>
          </Button>

          <Button
            asChild
            className="w-full sm:w-auto min-w-[160px] h-12 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white shadow-lg shadow-blue-500/20 hover:shadow-blue-500/40 transition-all duration-300 gap-2 px-6"
          >
            <Link href="/">
              <Home className="h-4 w-4" />
              Back Home
            </Link>
          </Button>
        </div>

        <div className="mt-24 pt-8 border-t border-white/5 w-full max-w-xs flex items-center justify-center gap-6">
          <Link
            href="/repositories"
            className="text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
          >
            <Rocket className="h-3 w-3" />
            Repositories
          </Link>
          <Link
            href="/"
            className="text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
          >
            <Search className="h-3 w-3" />
            Search
          </Link>
        </div>
      </div>

      <div className="absolute top-1/4 right-1/4 animate-bounce [animation-duration:12s]">
        <div className="h-2 w-2 rounded-full bg-blue-400/20 blur-sm" />
      </div>
      <div className="absolute bottom-1/3 left-1/3 animate-bounce [animation-duration:18s] [animation-delay:3s]">
        <div className="h-3 w-3 rounded-full bg-violet-400/15 blur-sm" />
      </div>
    </div>
  );
}
