"use client";

import { useState } from "react";
import { Check, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { cn } from "@/libs/utils";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";
import {
  useSettingsStore,
  type CodeBlockVariant,
  type CodeTheme,
} from "@/stores/settings-store";

const SAMPLE_CODE = `import { create } from "zustand";

interface RepoState {
  repos: Repo[];
  selectedId: string | null;
  selectRepo: (id: string) => void;
}

// Hybrid retrieval: Neo4j graph + Qdrant vectors
export async function searchCode(query: string): Promise<Citation[]> {
  const [graphHits, vectorHits] = await Promise.all([
    neo4j.traverse(query, { depth: 2 }),
    qdrant.search(embed(query), { limit: 20 }),
  ]);
  return rerank([...graphHits, ...vectorHits]).slice(0, 10);
}`;

const VARIANTS: { value: CodeBlockVariant; name: string; description: string }[] = [
  {
    value: "mac",
    name: "Mac",
    description: "Cửa sổ macOS với traffic lights — nền tối cố định, nổi bật giữa nội dung. (Kiểu hiện tại của Wiki & Search)",
  },
  {
    value: "editor",
    name: "Editor",
    description: "Kiểu IDE hoà theo theme sáng/tối của app, header gọn với tên ngôn ngữ. (Kiểu hiện tại của Chat)",
  },
  {
    value: "terminal",
    name: "Terminal",
    description: "Phong cách terminal retro — nền đen ánh xanh lá, scanline mờ, label uppercase.",
  },
  {
    value: "minimal",
    name: "Minimal",
    description: "Tối giản — không header, badge ngôn ngữ và nút copy nổi ở góc, hiện khi hover.",
  },
  {
    value: "glass",
    name: "Glass",
    description: "Kính mờ — nền trong suốt blur, viền gradient nhẹ, pill ngôn ngữ màu accent.",
  },
];

const CODE_THEMES: CodeTheme[] = ["github", "dracula", "monokai", "vscode-dark", "nord"];

export default function CodeBlockPreviewPage() {
  const { appearance, updateAppearance } = useSettingsStore();
  const { resolvedTheme, setTheme } = useTheme();
  const [previewTheme, setPreviewTheme] = useState<CodeTheme | null>(null);

  const activeVariant = appearance.codeBlockVariant ?? "mac";
  const activeCodeTheme = previewTheme ?? appearance.codeTheme ?? "github";

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="mx-auto max-w-3xl px-6 py-12">
        {/* Header */}
        <header className="mb-10">
          <p className="text-[11px] font-mono uppercase tracking-[0.3em] text-primary mb-2">
            EnlesWiki · Design gallery
          </p>
          <div className="flex items-start justify-between gap-4">
            <h1 className="text-3xl font-bold tracking-tight">Code Block Styles</h1>
            <button
              onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
              className="p-2 rounded-lg border border-border/50 text-muted-foreground hover:text-foreground hover:border-border transition-colors cursor-pointer"
              aria-label="Toggle color mode"
            >
              {resolvedTheme === "dark" ? <Sun className="size-4" /> : <Moon className="size-4" />}
            </button>
          </div>
          <p className="text-sm text-muted-foreground mt-2 max-w-xl leading-relaxed">
            Chọn kiểu hiển thị code block dùng chung cho toàn bộ app (chat, search, wiki,
            citations, graph). Bấm <span className="text-foreground font-medium">“Dùng kiểu này”</span> để
            áp dụng ngay — lựa chọn được lưu vào Settings → Appearance.
          </p>
        </header>

        {/* Syntax theme switcher */}
        <div className="mb-10">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/60 mb-2">
            Syntax theme
          </p>
          <div className="flex flex-wrap gap-2">
            {CODE_THEMES.map((ct) => {
              const isActive = activeCodeTheme === ct;
              const isSaved = (appearance.codeTheme ?? "github") === ct;
              return (
                <button
                  key={ct}
                  onClick={() => {
                    setPreviewTheme(ct);
                    updateAppearance({ codeTheme: ct });
                  }}
                  className={cn(
                    "px-3 py-1.5 rounded-md border text-[12px] font-mono transition-all cursor-pointer",
                    isActive
                      ? "border-primary bg-primary/5 text-primary font-medium"
                      : "border-border/50 text-muted-foreground hover:border-border hover:text-foreground"
                  )}
                >
                  {ct}
                  {isSaved && " ✓"}
                </button>
              );
            })}
          </div>
        </div>

        {/* Variant gallery */}
        <div className="space-y-12">
          {VARIANTS.map((v, i) => {
            const isActive = activeVariant === v.value;
            return (
              <section key={v.value}>
                <div className="flex items-start justify-between gap-4 mb-1">
                  <div className="flex items-baseline gap-3">
                    <span className="text-[11px] font-mono text-muted-foreground/40 tabular-nums">
                      0{i + 1}
                    </span>
                    <h2 className="text-lg font-semibold tracking-tight">{v.name}</h2>
                    {isActive && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-primary/10 text-primary text-[10px] font-medium px-2 py-0.5">
                        <Check className="size-2.5" />
                        Đang dùng
                      </span>
                    )}
                  </div>
                  <button
                    onClick={() => updateAppearance({ codeBlockVariant: v.value })}
                    disabled={isActive}
                    className={cn(
                      "shrink-0 px-3 py-1.5 rounded-lg text-[12px] font-medium transition-all cursor-pointer",
                      isActive
                        ? "bg-muted text-muted-foreground/50 cursor-default"
                        : "bg-primary text-primary-foreground hover:opacity-90"
                    )}
                  >
                    {isActive ? "Đã chọn" : "Dùng kiểu này"}
                  </button>
                </div>
                <p className="text-[13px] text-muted-foreground ml-[34px] mb-4 max-w-lg leading-relaxed">
                  {v.description}
                </p>
                <CodeBlock
                  code={SAMPLE_CODE}
                  language="typescript"
                  variant={v.value}
                  codeTheme={activeCodeTheme}
                  maxHeight={null}
                />
              </section>
            );
          })}
        </div>

        <footer className="mt-16 pt-6 border-t border-border/30 text-[12px] text-muted-foreground/50">
          Kiểu đã chọn áp dụng cho mọi code block trong app. Có thể đổi lại bất kỳ lúc nào tại
          Settings → Appearance → Code block style.
        </footer>
      </div>
    </div>
  );
}
