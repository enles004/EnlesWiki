"use client";

import { useEffect, useMemo, useState } from "react";
import { useWikiDocsContext } from "@/contexts/wiki-docs-context";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Check, MessageSquare, ShieldCheck, ExternalLink, Globe, ChevronLeft, ChevronRight, Github } from "lucide-react";
import type { WikiDocSectionFull } from "@/types/wiki.types";
import { registerSectionNav, unregisterSectionNav, navigateBySlug } from "@/stores/wiki-navigation-store";
import { useRepositories } from "@/hooks/use-repositories";
import { MermaidDiagram } from "@/components/ui/mermaid-diagram";
import { CodeBlock } from "@/components/atomics/organisms/shared/code-block";

/** A single navigable entry — either a parent section or one of its children. */
interface FlatEntry {
  num: string;           // display number: "1", "1.1", "2.3" …
  title: string;
  content_markdown: string;
  parentTitle?: string;  // set for children
  isChild: boolean;
  slug: string;
}

function LinkIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" />
      <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
    </svg>
  );
}

function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/g, "d")
    .replace(/[^\w\s-]/g, "")
    .trim()
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-");
}

function extractText(node: React.ReactNode): string {
  if (node == null || typeof node === "boolean") return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(extractText).join("");
  if (typeof node === "object" && "props" in node) {
    return extractText((node as { props: { children?: React.ReactNode } }).props.children);
  }
  return "";
}

function sanitizeMermaidChart(chart: string): string {
  let cleaned = chart.trim();
  cleaned = cleaned.replace(/<[^>]*>/g, "");
  cleaned = cleaned.replace(/&amp;/g, "&");
  cleaned = cleaned.replace(/&lt;/g, "<");
  cleaned = cleaned.replace(/&gt;/g, ">");
  cleaned = cleaned.replace(/&quot;/g, '"');
  cleaned = cleaned.replace(/&#39;/g, "'");
  cleaned = cleaned.replace(/&#x27;/g, "'");
  cleaned = cleaned.replace(/&#x2F;/g, "/");

  const isFlowchart = /^(flowchart|graph)\s/.test(cleaned);

  if (isFlowchart) {
    cleaned = cleaned.replace(/[\u2018\u2019]/g, "'");
    cleaned = cleaned.replace(/[\u201C\u201D]/g, '"');

    cleaned = cleaned.replace(
      /(\w+)\[([^\]]*?)\]/g,
      (match: string, id: string, label: string) => {
        const needsQuoting = /[xX'"&<>(){}]/.test(label);
        if (needsQuoting && !label.startsWith('"')) {
          return `${id}["${label.replace(/"/g, "&quot;")}"]`;
        }
        return match;
      }
    );

    cleaned = cleaned.replace(
      /(\w+)\(([^)]*?)\)/g,
      (match: string, id: string, label: string) => {
        const needsQuoting = /[xX'"&<>(){}]/.test(label);
        if (needsQuoting && !label.startsWith('"')) {
          return `${id}("${label.replace(/"/g, "&quot;")}")`;
        }
        return match;
      }
    );
  }

  return cleaned;
}


function MarkdownRenderer({ content, sectionNumber }: { content: string; sectionNumber: number }) {
  const [copiedHeading, setCopiedHeading] = useState<string | null>(null);
  const { repoName } = useWikiDocsContext();

  const handleAskInChat = () => {
    const firstLine = content.split("\n").find((l) => l.trim())?.replace(/^#+\s*/, "") || "this wiki section";
    const sectionText = content.slice(0, 200).replace(/[#*`\n]/g, " ").trim();
    const question = `Tell me more about "${firstLine}" from the ${repoName || ""} wiki docs. Here's what I know: ${sectionText}...`;
    window.location.href = `/chat?question=${encodeURIComponent(question)}`;
  };

  let h2Count = 0;
  let h3Count = 0;
  let h4Count = 0;

  const getHeadingId = (tag: string, text: string) => {
    const slug = slugify(text);
    const suffix = slug ? `-${slug}` : "";
    if (tag === "h1") return `${sectionNumber}${suffix}`;
    if (tag === "h2") { h2Count++; h3Count = 0; h4Count = 0; return `${sectionNumber}.${h2Count}${suffix}`; }
    if (tag === "h3") { h3Count++; h4Count = 0; return `${sectionNumber}.${h2Count}.${h3Count}${suffix}`; }
    if (tag === "h4") { h4Count++; return `${sectionNumber}.${h2Count}.${h3Count}.${h4Count}${suffix}`; }
    return "";
  };

  const handleHeadingClick = (id: string) => {
    const el = document.getElementById(id);
    if (el) {
      const url = new URL(window.location.href);
      url.hash = id;
      window.history.replaceState(null, "", url.toString());
      navigator.clipboard.writeText(url.toString());
      setCopiedHeading(id);
      setTimeout(() => setCopiedHeading(null), 2000);
    }
  };

  const HeadingWithAnchor = ({ tag, children }: { tag: "h1" | "h2" | "h3" | "h4"; children: React.ReactNode }) => {
    const text = extractText(children);
    const id = getHeadingId(tag, text);
    const Tag = tag;
    return (
      <Tag id={id} className={`wiki-${tag}`} style={{ scrollMarginTop: "80px" }}>
        {children}
        <button
          onClick={() => handleHeadingClick(id)}
          className="wiki-heading-anchor"
          aria-label={`Link to ${String(children)}`}
        >
          {copiedHeading === id ? <Check className="size-3.5" /> : <LinkIcon />}
        </button>
      </Tag>
    );
  };

  return (
    <>
      <div
        className="flex items-center justify-between mb-6 pb-3 border-b"
        style={{
          borderColor: "var(--border)",
          fontFamily: '"Recursive", ui-monospace, monospace',
        }}
      >
        <div className="flex items-baseline gap-4 text-[10px] tracking-[0.22em] uppercase">
          <span style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)" }}>
            § {String(sectionNumber).padStart(2, "0")}
          </span>
          {repoName && (
            <span style={{ color: "var(--foreground)" }}>{repoName}</span>
          )}
        </div>
        <button
          onClick={handleAskInChat}
          className="group inline-flex items-center gap-1.5 px-2.5 py-1 text-[10px] tracking-[0.18em] uppercase rounded-[var(--radius)] border transition-colors cursor-pointer"
          style={{
            borderColor: "var(--border)",
            color: "var(--muted-foreground)",
            background: "transparent",
          }}
        >
          <MessageSquare className="size-3 transition-colors group-hover:[color:var(--primary)]" />
          <span className="transition-colors group-hover:[color:var(--foreground)]">Ask in chat</span>
        </button>
      </div>
      <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        h1: ({ children, ...props }) => <HeadingWithAnchor tag="h1" {...props}>{children}</HeadingWithAnchor>,
        h2: ({ children, ...props }) => <HeadingWithAnchor tag="h2" {...props}>{children}</HeadingWithAnchor>,
        h3: ({ children, ...props }) => <HeadingWithAnchor tag="h3" {...props}>{children}</HeadingWithAnchor>,
        h4: ({ children, ...props }) => <HeadingWithAnchor tag="h4" {...props}>{children}</HeadingWithAnchor>,
        p: ({ children, ...props }) => <p className="wiki-p" {...props}>{children}</p>,
        a: ({ href, children, ...props }) => {
          const hrefStr = href || "";
          if (hrefStr.startsWith("#wiki:")) {
            return <a href={`#${hrefStr.replace("#wiki:", "")}`} className="wiki-cross-link" {...props}>{children}</a>;
          }
          return <a href={hrefStr} className="wiki-link" target="_blank" rel="noopener noreferrer" {...props}>{children}</a>;
        },
        ul: ({ children, ...props }) => <ul className="wiki-ul" {...props}>{children}</ul>,
        ol: ({ children, ...props }) => <ol className="wiki-ol" {...props}>{children}</ol>,
        li: ({ children, ...props }) => <li className="wiki-li" {...props}>{children}</li>,
        blockquote: ({ children, ...props }) => <blockquote className="wiki-blockquote" {...props}>{children}</blockquote>,
        hr: () => null,
        table: (props) => <div className="wiki-table-wrap"><table className="wiki-table" {...props} /></div>,
        thead: (props) => <thead className="wiki-thead" {...props} />,
        th: (props) => <th className="wiki-th" {...props} />,
        td: (props) => <td className="wiki-td" {...props} />,
        tr: (props) => <tr className="wiki-tr" {...props} />,
        img: ({ src, alt, ...props }) => (
          <div className="wiki-img-wrap">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={src} alt={alt || ""} className="wiki-img" {...props} />
            {alt && <span className="wiki-img-caption">{alt}</span>}
          </div>
        ),
        code: ({ className, children, ...props }) => {
          const code = String(children).replace(/\n$/, "");
          const isInline = !className && !code.includes("\n");
          if (isInline) return <code className="wiki-inline-code" {...props}>{children}</code>;
          const language = className?.replace("language-", "");
          if (language === "mermaid") return (
            <div className="flex justify-center my-6">
              <div className="w-full max-w-3xl">
                <MermaidDiagram chart={sanitizeMermaidChart(code)} />
              </div>
            </div>
          );
          return <CodeBlock code={code} language={language} className="my-6" maxHeight={300} />;
        },
        pre: ({ children }) => <div>{children}</div>,
        strong: (props) => <strong className="wiki-strong">{props.children}</strong>,
        em: (props) => <em className="wiki-em">{props.children}</em>,
      }}
    >
      {content}
    </ReactMarkdown>
    </>
  );
}

export default function WikiDocPage() {
  const { docs } = useWikiDocsContext();
  const [activeNum, setActiveNum] = useState("1");
  const { data: repos } = useRepositories();

  // Flat list: parent sections interleaved with their children in order.
  const flatEntries = useMemo<FlatEntry[]>(() => {
    if (!docs?.sections?.length) return [];
    const entries: FlatEntry[] = [];
    const sorted = [...docs.sections].sort((a, b) => a.order - b.order);
    sorted.forEach((s, pIdx) => {
      const parentNum = String(pIdx + 1);
      entries.push({
        num: parentNum,
        title: s.title,
        content_markdown: s.content_markdown,
        isChild: false,
        slug: s.slug,
      });
      (s.children || []).forEach((child, cIdx) => {
        entries.push({
          num: `${parentNum}.${cIdx + 1}`,
          title: child.title,
          content_markdown: child.content_markdown,
          parentTitle: s.title,
          isChild: true,
          slug: child.slug,
        });
      });
    });
    return entries;
  }, [docs?.sections]);

  // Register store navigation.
  // wiki-docs-layout calls replaceState(hash) BEFORE navigateToSection,
  // so by the time this handler fires the URL already has the correct hash
  // (e.g. "#1.1" for a subsection). Read the hash directly instead of
  // trusting the passed integer, which is always the parent section number.
  useEffect(() => {
    registerSectionNav(() => {
      const hash = window.location.hash.slice(1);
      const target = hash ? flatEntries.find((e) => e.num === hash) : null;
      if (target) setActiveNum(target.num);
    });
    return () => unregisterSectionNav();
  }, [flatEntries]);

  // Hash-driven navigation: react to URL hash changes.
  useEffect(() => {
    if (!flatEntries.length) return;

    const applyHash = () => {
      const hash = window.location.hash.slice(1);
      const target = hash && flatEntries.find((e) => e.num === hash);
      setActiveNum(target ? target.num : flatEntries[0].num);
    };

    applyHash();
    window.addEventListener("hashchange", applyHash);
    return () => window.removeEventListener("hashchange", applyHash);
  }, [flatEntries]);

  // Scroll-to-top on section change is handled by wiki-docs-layout.tsx's
  // handleSectionClick, which scrolls scrollRef.current directly.

  if (!docs?.sections?.length || !flatEntries.length) return null;

  const activeIdx = flatEntries.findIndex((e) => e.num === activeNum);
  const entry = flatEntries[activeIdx] ?? flatEntries[0];
  const prevEntry = activeIdx > 0 ? flatEntries[activeIdx - 1] : null;
  const nextEntry = activeIdx < flatEntries.length - 1 ? flatEntries[activeIdx + 1] : null;

  // GitHub edit URL
  const repo = repos?.find((r) => r.name === docs.repo_name || r.id === docs.repo_id);
  const gitHubUrl = repo?.git_url ? repo.git_url.replace(/\.git$/, "") : null;

  const navigate = (num: string) => {
    const entry = flatEntries.find((e) => e.num === num);
    if (entry) {
      navigateBySlug(entry.slug);
    } else {
      window.history.replaceState(null, "", `#${num}`);
      setActiveNum(num);
    }
  };

  // Derive numeric section index for heading IDs (use the integer part of the num)
  const sectionNumber = parseInt(entry.num, 10);

  return (
    <div>
<MarkdownRenderer
        key={entry.slug}
        content={entry.content_markdown}
        sectionNumber={sectionNumber}
      />
      {!entry.isChild && (
        <SectionProvenance section={docs.sections.find((s) => s.slug === entry.slug) ?? docs.sections[0]} />
      )}

      {/* Prev / Next + Edit on GitHub */}
      <div className="mt-12 pt-6 border-t flex items-center justify-between" style={{ borderColor: "var(--border)" }}>
        <div className="flex items-center gap-2">
          {prevEntry && (
            <button
              onClick={() => navigate(prevEntry.num)}
              className="inline-flex items-center justify-center size-8 rounded-lg border transition-all hover:border-foreground/20 cursor-pointer"
              style={{ borderColor: "var(--border)", color: "var(--muted-foreground)" }}
              title={prevEntry.title}
            >
              <ChevronLeft className="size-4" />
            </button>
          )}
        </div>

        <div className="flex items-center gap-2">
          {gitHubUrl && (
            <a
              href={`${gitHubUrl}/tree/main`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[10px] tracking-[0.1em] uppercase rounded-lg border transition-colors hover:border-foreground/20"
              style={{ borderColor: "var(--border)", color: "var(--muted-foreground)" }}
              title="View source on GitHub"
            >
              <Github className="size-3" />
              <span>Edit</span>
            </a>
          )}

          {nextEntry && (
            <button
              onClick={() => navigate(nextEntry.num)}
              className="inline-flex items-center justify-center size-8 rounded-lg border transition-all hover:border-foreground/20 cursor-pointer"
              style={{ borderColor: "var(--border)", color: "var(--muted-foreground)" }}
              title={nextEntry.title}
            >
              <ChevronRight className="size-4" />
            </button>
          )}
        </div>
      </div>

    </div>
  );
}

function SectionProvenance({ section }: { section: WikiDocSectionFull }) {
  const { verified, faithfulness_score, external_sources } = section;
  const hasSources = external_sources && external_sources.length > 0;

  if (!verified && !hasSources) return null;

  const fontMono = '"Recursive", ui-monospace, monospace';

  return (
    <div
      className="mt-10 pt-5 border-t"
      style={{ borderColor: "var(--border)", fontFamily: fontMono }}
    >
      <div
        className="text-[10px] tracking-[0.22em] uppercase mb-3"
        style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)" }}
      >
        ─── Provenance
      </div>
      <div className="flex items-center gap-2 flex-wrap mb-2">
        {verified && (
          <div
            className="inline-flex items-center gap-1.5 px-2 py-1 text-[10px] tracking-[0.16em] uppercase rounded-[var(--radius)] border"
            style={{
              borderColor: "var(--border)",
              background: "color-mix(in oklab, var(--primary) 10%, transparent)",
              color: "var(--primary)",
            }}
          >
            <ShieldCheck className="size-3" />
            <span>Verified</span>
            {faithfulness_score > 0 && (
              <span className="opacity-70 tabular-nums">
                {Math.round(faithfulness_score * 100)}%
              </span>
            )}
          </div>
        )}
        {hasSources && (
          <div
            className="inline-flex items-center gap-1.5 px-2 py-1 text-[10px] tracking-[0.16em] uppercase rounded-[var(--radius)] border"
            style={{
              borderColor: "var(--border)",
              color: "var(--muted-foreground)",
            }}
          >
            <Globe className="size-3" />
            <span className="tabular-nums">{external_sources.length}</span>
            <span>external source{external_sources.length > 1 ? "s" : ""}</span>
          </div>
        )}
      </div>
      {hasSources && (
        <div className="mt-3 space-y-1">
          {external_sources.map((url, i) => (
            <a
              key={i}
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex items-center gap-2 text-[11px] truncate transition-colors hover:[color:var(--primary)]"
              style={{ color: "var(--muted-foreground)", fontFamily: fontMono }}
            >
              <span className="tabular-nums shrink-0" style={{ color: "color-mix(in oklab, var(--foreground) 42%, transparent)" }}>
                [{String(i + 1).padStart(2, "0")}]
              </span>
              <ExternalLink className="size-3 shrink-0" />
              <span className="truncate">{url}</span>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
