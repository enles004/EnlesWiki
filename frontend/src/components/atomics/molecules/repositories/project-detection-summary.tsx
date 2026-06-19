"use client";
import { useMemo } from "react";
import { motion } from "framer-motion";
import { ProjectFingerprint } from "@/types/repo.types";
import { Badge } from "@/components/ui/badge";
import { useTranslation } from "@/i18n/use-translation";
import { Code2, Box, Package, Terminal } from "lucide-react";
const fontMono = `"Recursive", ui-monospace, monospace`;

const FG = "var(--foreground)";
const FG_MUTED = "var(--muted-foreground)";
const FG_FAINT = "color-mix(in oklab, var(--foreground) 42%, transparent)";
const FG_SUBTLE = "color-mix(in oklab, var(--foreground) 60%, transparent)";
const HAIRLINE = "var(--border)";
const HAIRLINE_SOFT = "color-mix(in oklab, var(--foreground) 9%, transparent)";

const LANGUAGE_COLORS: Record<string, string> = {
    Python: "#3572A5",
    TypeScript: "#3178C6",
    JavaScript: "#F7DF1E",
    Rust: "#DEA584",
    Go: "#00ADD8",
    Java: "#B07219",
    "C#": "#178600",
    Ruby: "#CC342D",
    Swift: "#F05138",
    Kotlin: "#7F52FF",
    C: "#555555",
    "C++": "#00599C",
    PHP: "#4F5D95",
    Scala: "#C22D40",
    Dart: "#00B4AB",
    Lua: "#000080",
    Elixir: "#4E2A59",
    Zig: "#EC915C",
};

function getLanguageColor(lang: string): string {
    return LANGUAGE_COLORS[lang] || "var(--primary)";
}

/* ────────────────────────────────────────────────────────────
   Badge bar — primary language dot + framework pills
   ──────────────────────────────────────────────────────────── */

interface BadgeBarProps {
    fingerprint: ProjectFingerprint;
}

export function ProjectDetectionBadges({ fingerprint }: BadgeBarProps) {
    const { primary_language, frameworks } = fingerprint;

    if (!primary_language && (!frameworks || frameworks.length === 0)) {
        return null;
    }

    const visibleFrameworks = frameworks?.slice(0, 3) ?? [];
    const overflowCount = (frameworks?.length ?? 0) - 3;

    return (
        <div className="flex items-center flex-wrap gap-1.5 mt-2">
            {primary_language && (
                <span
                    className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[10px] font-medium leading-none"
                    style={{
                        background: `color-mix(in oklab, ${getLanguageColor(primary_language)} 15%, transparent)`,
                        color: getLanguageColor(primary_language),
                        fontFamily: fontMono,
                    }}
                >
                    <span
                        className="size-1.5 rounded-full"
                        style={{ background: getLanguageColor(primary_language) }}
                    />
                    {primary_language}
                </span>
            )}
            {visibleFrameworks.map((fw) => (
                <span
                    key={fw}
                    className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium leading-none"
                    style={{
                        background: `color-mix(in oklab, ${FG} 8%, transparent)`,
                        color: FG_SUBTLE,
                        fontFamily: fontMono,
                    }}
                >
                    ◆ {fw}
                </span>
            ))}
            {overflowCount > 0 && (
                <span
                    className="text-[10px] font-medium"
                    style={{ color: FG_FAINT, fontFamily: fontMono }}
                >
                    +{overflowCount}
                </span>
            )}
        </div>
    );
}

/* ────────────────────────────────────────────────────────────
   Language bar — horizontal bar with label and percentage
   ──────────────────────────────────────────────────────────── */

function LanguageBar({ lang, pct }: { lang: string; pct: number }) {
    const color = getLanguageColor(lang);
    return (
        <div className="flex items-center gap-2.5">
            <span
                className="text-[11px] font-medium w-24 truncate shrink-0"
                style={{ color: FG, fontFamily: fontMono }}
            >
                {lang}
            </span>
            <div className="flex-1 h-[6px] rounded-full overflow-hidden" style={{ background: HAIRLINE_SOFT }}>
                <motion.div
                    className="h-full rounded-full"
                    initial={{ width: 0 }}
                    animate={{ width: `${pct * 100}%` }}
                    transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                    style={{ background: color }}
                />
            </div>
            <span
                className="text-[10px] tabular-nums w-10 text-right shrink-0"
                style={{ color: FG_FAINT, fontFamily: fontMono }}
            >
                {Math.round(pct * 100)}%
            </span>
        </div>
    );
}

/* ────────────────────────────────────────────────────────────
   Info section — full card with languages, frameworks, build, entries
   ──────────────────────────────────────────────────────────── */

interface InfoSectionProps {
    fingerprint: ProjectFingerprint;
}

export function ProjectInfoSection({ fingerprint }: InfoSectionProps) {
    const { t } = useTranslation();
    const { languages, frameworks, build_tools, package_managers, entry_points } = fingerprint;

    const sortedLanguages = useMemo(() => {
        if (!languages) return [];
        return Object.entries(languages)
            .sort(([, a], [, b]) => b - a)
            .slice(0, 8);
    }, [languages]);

    const hasBuildTools = build_tools && Object.keys(build_tools).length > 0;
    const hasPackageManagers = package_managers && Object.keys(package_managers).length > 0;
    const hasEntryPoints = entry_points && entry_points.length > 0;
    const hasFrameworks = frameworks && frameworks.length > 0;

    if (sortedLanguages.length === 0 && !hasFrameworks && !hasBuildTools && !hasPackageManagers && !hasEntryPoints) {
        return null;
    }

    return (
        <div className="mt-4">
            <div
                className="rounded-xl border overflow-hidden"
                style={{ borderColor: HAIRLINE }}
            >
                {/* Header */}
                <div
                    className="flex items-center gap-2 px-4 py-2.5 border-b text-[10px] uppercase tracking-[0.14em]"
                    style={{
                        borderColor: HAIRLINE,
                        fontFamily: fontMono,
                        color: FG_FAINT,
                        background: `color-mix(in oklab, ${FG} 1.5%, transparent)`,
                    }}
                >
                    <Code2 className="size-3" />
                    {t("projectDetection.projectInfo")}
                </div>

                {/* Languages */}
                {sortedLanguages.length > 0 && (
                    <div className="px-4 py-3 space-y-2">
                        <div
                            className="text-[10px] uppercase tracking-[0.14em] mb-2"
                            style={{ fontFamily: fontMono, color: FG_FAINT }}
                        >
                            {t("projectDetection.languages")}
                        </div>
                        {sortedLanguages.map(([lang, pct]) => (
                            <LanguageBar key={lang} lang={lang} pct={pct} />
                        ))}
                    </div>
                )}

                {/* Frameworks */}
                {hasFrameworks && (
                    <div
                        className="px-4 py-3 flex items-start gap-3"
                        style={{ borderTop: sortedLanguages.length > 0 ? `1px solid ${HAIRLINE}` : undefined }}
                    >
                        <span
                            className="text-[10px] uppercase tracking-[0.14em] shrink-0 mt-0.5"
                            style={{ fontFamily: fontMono, color: FG_FAINT, minWidth: 72 }}
                        >
                            {t("projectDetection.frameworks")}
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                            {frameworks.map((fw) => (
                                <Badge key={fw} variant="secondary" className="text-[10px] font-normal h-5">
                                    {fw}
                                </Badge>
                            ))}
                        </div>
                    </div>
                )}

                {/* Build + Package managers */}
                {(hasBuildTools || hasPackageManagers) && (
                    <div
                        className={`grid ${hasBuildTools && hasPackageManagers ? "grid-cols-2" : "grid-cols-1"} ${hasBuildTools && hasPackageManagers ? "divide-x" : ""}`}
                        style={{
                            borderTop: `1px solid ${HAIRLINE}`,
                            borderColor: HAIRLINE,
                        }}
                    >
                        {hasBuildTools && (
                            <div className="px-4 py-3 space-y-1.5">
                                <div
                                    className="text-[10px] uppercase tracking-[0.14em] flex items-center gap-1.5"
                                    style={{ fontFamily: fontMono, color: FG_FAINT }}
                                >
                                    <Box className="size-3" />
                                    {t("projectDetection.build")}
                                </div>
                                {Object.entries(build_tools).map(([lang, tool]) => (
                                    <div key={lang} className="flex items-center gap-2">
                                        <span
                                            className="text-[11px] font-medium"
                                            style={{ color: FG_MUTED, fontFamily: fontMono }}
                                        >
                                            {lang}:
                                        </span>
                                        <span className="text-[11px]" style={{ color: FG, fontFamily: fontMono }}>
                                            {tool}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        )}
                        {hasPackageManagers && (
                            <div className="px-4 py-3 space-y-1.5">
                                <div
                                    className="text-[10px] uppercase tracking-[0.14em] flex items-center gap-1.5"
                                    style={{ fontFamily: fontMono, color: FG_FAINT }}
                                >
                                    <Package className="size-3" />
                                    {t("projectDetection.packageMgr")}
                                </div>
                                {Object.entries(package_managers).map(([lang, pm]) => (
                                    <div key={lang} className="flex items-center gap-2">
                                        <span
                                            className="text-[11px] font-medium"
                                            style={{ color: FG_MUTED, fontFamily: fontMono }}
                                        >
                                            {lang}:
                                        </span>
                                        <span className="text-[11px]" style={{ color: FG, fontFamily: fontMono }}>
                                            {pm}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}

                {/* Entry points */}
                {hasEntryPoints && (
                    <div
                        className="px-4 py-3 flex items-start gap-3"
                        style={{ borderTop: `1px solid ${HAIRLINE}` }}
                    >
                        <span
                            className="text-[10px] uppercase tracking-[0.14em] shrink-0 mt-0.5 flex items-center gap-1.5"
                            style={{ fontFamily: fontMono, color: FG_FAINT, minWidth: 72 }}
                        >
                            <Terminal className="size-3" />
                            {t("projectDetection.entryPoints")}
                        </span>
                        <div className="flex flex-wrap gap-x-2 gap-y-1">
                            {entry_points.map((ep) => (
                                <span
                                    key={ep}
                                    className="text-[11px]"
                                    style={{ color: FG, fontFamily: fontMono }}
                                >
                                    {ep}
                                </span>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
