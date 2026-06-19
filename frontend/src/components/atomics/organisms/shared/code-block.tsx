"use client";

import { useMemo, useState, type CSSProperties, type ReactNode } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import {
  ghcolors,
  oneDark,
  dracula,
  okaidia,
  vscDarkPlus,
  nord,
} from "react-syntax-highlighter/dist/esm/styles/prism";
import { Check, ChevronDown, ChevronRight, Copy } from "lucide-react";
import { useTheme } from "next-themes";
import { cn } from "@/libs/utils";
import {
  useSettingsStore,
  type CodeBlockVariant,
  type CodeTheme,
} from "@/stores/settings-store";

/**
 * The single shared code block for the whole app (chat, search, wiki,
 * citations, graph…). Layout comes from the user's `codeBlockVariant`
 * setting, syntax colors from `codeTheme` — both overridable via props.
 */

const FONT_MONO = "'JetBrains Mono', 'Fira Code', ui-monospace, monospace";

type PrismStyle = Record<string, CSSProperties>;

// Strip theme backgrounds so the variant chrome controls the surface.
function stripBackground(style: PrismStyle): PrismStyle {
  const next: PrismStyle = { ...style };
  ['pre[class*="language-"]', 'code[class*="language-"]'].forEach((key) => {
    if (next[key]) {
      const { background: _bg, backgroundColor: _bgc, ...rest } = next[key];
      next[key] = rest;
    }
  });
  return next;
}

const CODE_THEME_STYLES: Record<CodeTheme, { light: PrismStyle; dark: PrismStyle }> = {
  github: { light: stripBackground(ghcolors), dark: stripBackground(oneDark) },
  dracula: { light: stripBackground(dracula), dark: stripBackground(dracula) },
  monokai: { light: stripBackground(okaidia), dark: stripBackground(okaidia) },
  "vscode-dark": { light: stripBackground(vscDarkPlus), dark: stripBackground(vscDarkPlus) },
  nord: { light: stripBackground(nord), dark: stripBackground(nord) },
};

const LANGUAGE_ALIASES: Record<string, string> = {
  ts: "typescript",
  tsx: "tsx",
  js: "javascript",
  jsx: "jsx",
  py: "python",
  rb: "ruby",
  rs: "rust",
  kt: "kotlin",
  sh: "bash",
  zsh: "bash",
  shell: "bash",
  yml: "yaml",
  md: "markdown",
  golang: "go",
  "c++": "cpp",
  cs: "csharp",
  dockerfile: "docker",
};

function normalizeLanguage(language?: string): string {
  if (!language) return "text";
  const lower = language.toLowerCase();
  return LANGUAGE_ALIASES[lower] ?? lower;
}

export interface CodeBlockProps {
  code: string;
  language?: string;
  /** Shown in the header instead of the language label (e.g. a file path). */
  filename?: string;
  /** Small extra label next to the title (e.g. a "12:48" line range). */
  meta?: string;
  /** Extra header actions rendered next to the copy button. */
  actions?: ReactNode;
  /** Layout override; defaults to the user's setting. */
  variant?: CodeBlockVariant;
  /** Syntax theme override; defaults to the user's setting. */
  codeTheme?: CodeTheme;
  /** Render only the highlighted code, no chrome / copy button. */
  bare?: boolean;
  showLineNumbers?: boolean;
  startLine?: number;
  wrap?: boolean;
  /** Scroll height limit for the code body. Pass null for unlimited. */
  maxHeight?: number | null;
  /** When set, long code collapses to this many lines with an expand toggle. */
  collapsedLines?: number;
  className?: string;
}

function CopyButton({ code, tone }: { code: string; tone: "dark" | "adaptive" }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = code;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <button
      onClick={handleCopy}
      aria-label="Copy code"
      className={cn(
        "p-1.5 rounded-md transition-colors cursor-pointer shrink-0",
        tone === "dark"
          ? "text-gray-400 hover:text-white hover:bg-white/10"
          : "text-muted-foreground/60 hover:text-foreground hover:bg-accent"
      )}
    >
      {copied ? <Check className="size-3.5 text-green-400" /> : <Copy className="size-3.5" />}
    </button>
  );
}

export function CodeBlock({
  code,
  language,
  filename,
  meta,
  actions,
  variant,
  codeTheme,
  bare = false,
  showLineNumbers = false,
  startLine = 1,
  wrap = false,
  maxHeight = 360,
  collapsedLines,
  className,
}: CodeBlockProps) {
  const appearance = useSettingsStore((s) => s.appearance);
  const { resolvedTheme } = useTheme();
  const [expanded, setExpanded] = useState(false);

  // `?? fallback` covers settings persisted before these fields existed.
  const activeVariant = variant ?? appearance.codeBlockVariant ?? "mac";
  const activeTheme = codeTheme ?? appearance.codeTheme ?? "github";
  // mac/terminal chrome is always dark, so they always use the dark style.
  const fixedDarkChrome = activeVariant === "mac" || activeVariant === "terminal";
  const isDark = fixedDarkChrome || (resolvedTheme ? resolvedTheme === "dark" : true);

  const prismStyle = useMemo(
    () => CODE_THEME_STYLES[activeTheme]?.[isDark ? "dark" : "light"] ?? CODE_THEME_STYLES.github.dark,
    [activeTheme, isDark]
  );

  const trimmedCode = code.replace(/\n$/, "");
  const lines = useMemo(() => trimmedCode.split("\n"), [trimmedCode]);
  const isCollapsible = collapsedLines != null && lines.length > collapsedLines;
  const visibleCode =
    isCollapsible && !expanded ? lines.slice(0, collapsedLines).join("\n") : trimmedCode;

  const title = filename ?? language ?? "code";

  const body = (
    <SyntaxHighlighter
      language={normalizeLanguage(language)}
      style={prismStyle}
      showLineNumbers={showLineNumbers}
      startingLineNumber={startLine}
      wrapLongLines={wrap}
      customStyle={{
        margin: 0,
        padding: "14px 16px",
        background: "transparent",
        fontSize: "12.5px",
        lineHeight: 1.7,
        fontFamily: FONT_MONO,
        ...(maxHeight != null && !isCollapsible ? { maxHeight, overflow: "auto" } : {}),
      }}
      codeTagProps={{ style: { fontFamily: FONT_MONO } }}
      lineNumberStyle={{
        minWidth: "2.5em",
        paddingRight: "1.25em",
        opacity: 0.35,
        userSelect: "none",
      }}
    >
      {visibleCode}
    </SyntaxHighlighter>
  );

  const expandToggle = isCollapsible && (
    <button
      onClick={() => setExpanded(!expanded)}
      className={cn(
        "flex items-center justify-center gap-1.5 w-full py-1.5 text-[10px] transition-colors cursor-pointer",
        fixedDarkChrome
          ? "text-gray-500 hover:text-gray-300 hover:bg-white/5 border-t border-white/5"
          : "text-muted-foreground/50 hover:text-foreground hover:bg-accent/30 border-t border-border/20"
      )}
    >
      {expanded ? (
        <>
          <ChevronDown className="size-3" />
          Show less
        </>
      ) : (
        <>
          <ChevronRight className="size-3" />+{lines.length - (collapsedLines ?? 0)} more lines
        </>
      )}
    </button>
  );

  if (bare) {
    return (
      <div className={className}>
        {body}
        {expandToggle}
      </div>
    );
  }

  if (activeVariant === "mac") {
    return (
      <div className={cn("group/code rounded-xl border border-border/30 my-4 overflow-hidden bg-[#0d1117]", className)}>
        <div className="flex items-center justify-between gap-2 px-4 py-2.5 bg-[#161b22] border-b border-white/5">
          <div className="flex items-center gap-2 min-w-0">
            <div className="flex gap-1.5 shrink-0">
              <span className="w-2.5 h-2.5 rounded-full bg-red-500/80" />
              <span className="w-2.5 h-2.5 rounded-full bg-yellow-500/80" />
              <span className="w-2.5 h-2.5 rounded-full bg-green-500/80" />
            </div>
            <span className="text-xs font-medium text-gray-400 font-mono ml-2 truncate">{title}</span>
            {meta && <span className="text-[10px] text-gray-500 font-mono tabular-nums shrink-0">{meta}</span>}
          </div>
          <div className="flex items-center gap-0.5 shrink-0">
            {actions}
            <CopyButton code={trimmedCode} tone="dark" />
          </div>
        </div>
        {body}
        {expandToggle}
      </div>
    );
  }

  if (activeVariant === "terminal") {
    return (
      <div className={cn("group/code relative rounded-lg border border-emerald-500/15 my-4 overflow-hidden bg-[#0a100c]", className)}>
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 opacity-[0.04]"
          style={{
            backgroundImage: "repeating-linear-gradient(0deg, #4ade80 0px, #4ade80 1px, transparent 1px, transparent 3px)",
          }}
        />
        <div className="relative flex items-center justify-between gap-2 px-3.5 py-2 border-b border-emerald-500/10">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-emerald-400/80 font-mono text-xs shrink-0">❯_</span>
            <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-emerald-400/60 truncate">{title}</span>
            {meta && <span className="text-[10px] text-emerald-200/30 font-mono tabular-nums shrink-0">{meta}</span>}
          </div>
          <div className="flex items-center gap-0.5 shrink-0">
            {actions}
            <CopyButton code={trimmedCode} tone="dark" />
          </div>
        </div>
        <div className="relative">{body}</div>
        {expandToggle}
      </div>
    );
  }

  if (activeVariant === "minimal") {
    return (
      <div className={cn("group/code relative rounded-lg border border-border/40 bg-muted/30 my-4 overflow-hidden", className)}>
        <div className="absolute top-2 right-2 z-10 flex items-center gap-1">
          <span className="text-[10px] font-mono text-muted-foreground/40 px-1.5 select-none">{title}</span>
          {actions}
          <span className="opacity-0 group-hover/code:opacity-100 transition-opacity">
            <CopyButton code={trimmedCode} tone="adaptive" />
          </span>
        </div>
        {body}
        {expandToggle}
      </div>
    );
  }

  if (activeVariant === "glass") {
    return (
      <div className={cn("group/code relative rounded-2xl border border-border/30 bg-card/40 backdrop-blur-xl shadow-lg my-4 overflow-hidden", className)}>
        <div aria-hidden className="pointer-events-none absolute inset-0 bg-gradient-to-br from-primary/[0.07] via-transparent to-transparent" />
        <div className="relative flex items-center justify-between gap-2 px-4 py-2 border-b border-border/20">
          <div className="flex items-center gap-2 min-w-0">
            <span className="rounded-full px-2.5 py-0.5 text-[10px] font-mono bg-primary/10 text-primary truncate">{title}</span>
            {meta && <span className="text-[10px] text-muted-foreground/50 font-mono tabular-nums shrink-0">{meta}</span>}
          </div>
          <div className="flex items-center gap-0.5 shrink-0">
            {actions}
            <CopyButton code={trimmedCode} tone="adaptive" />
          </div>
        </div>
        <div className="relative">{body}</div>
        {expandToggle}
      </div>
    );
  }

  // "editor" — default theme-aware IDE look
  return (
    <div
      className={cn("group/code rounded-xl overflow-hidden border border-border/50 my-4", className)}
      style={{ background: "var(--muted)" }}
    >
      <div
        className="flex items-center justify-between gap-2 px-3 py-1.5 border-b border-border/50"
        style={{ background: "oklch(from var(--muted) calc(l - 0.02) c h)" }}
      >
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-[11px] font-mono font-medium text-muted-foreground/60 truncate">{title}</span>
          {meta && <span className="text-[10px] text-muted-foreground/40 font-mono tabular-nums shrink-0">{meta}</span>}
        </div>
        <div className="flex items-center gap-0.5 shrink-0">
          {actions}
          <CopyButton code={trimmedCode} tone="adaptive" />
        </div>
      </div>
      {body}
      {expandToggle}
    </div>
  );
}
