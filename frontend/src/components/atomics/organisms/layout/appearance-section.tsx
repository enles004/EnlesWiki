"use client";

import { Moon, Sun, Check } from "lucide-react";
import { useThemeTransition } from "@/hooks/use-theme-transition";
import { useSettingsStore, applyAppearanceToDocument, type ThemeName, type CodeTheme, type CodeBlockVariant, type Density, type AccentColor } from "@/stores/settings-store";
import { useTranslation } from "@/i18n/use-translation";
import { cn } from "@/libs/utils";
import { SectionHeader, SettingCard, ToggleRow } from "./settings-shared";

const THEME_PREVIEWS: { value: ThemeName; labelKey: string; light: { bg: string; primary: string; fg: string; muted: string }; dark: { bg: string; primary: string; fg: string; muted: string } }[] = [
  {
    value: "claude",
    labelKey: "settings.appearance.theme.claude",
    light: { bg: "#fcfbf8", primary: "#c07a4a", fg: "#4a4038", muted: "#f2f0ec" },
    dark: { bg: "#1f1d1b", primary: "#d4936b", fg: "#e0d8d0", muted: "#2d2a27" },
  },
  {
    value: "default",
    labelKey: "settings.appearance.theme.default",
    light: { bg: "#ffffff", primary: "#3b5eee", fg: "#1a1a2e", muted: "#f0f0f5" },
    dark: { bg: "#16162a", primary: "#6b8aff", fg: "#f0f0f5", muted: "#2a2a45" },
  },
  {
    value: "cafein",
    labelKey: "settings.appearance.theme.cafein",
    light: { bg: "#f9f9f9", primary: "#644a40", fg: "#202020", muted: "#efefef" },
    dark: { bg: "#111111", primary: "#ffe0c2", fg: "#eeeeee", muted: "#222222" },
  },
];

/** Tiny visual mockups of each code block layout for the picker. */
function VariantThumb({ variant }: { variant: CodeBlockVariant }) {
  if (variant === "mac") {
    return (
      <div className="h-9 w-full rounded-md bg-[#0d1117] border border-white/10 overflow-hidden">
        <div className="flex items-center gap-1 px-1.5 h-3 bg-[#161b22]">
          <span className="size-1 rounded-full bg-red-500/80" />
          <span className="size-1 rounded-full bg-yellow-500/80" />
          <span className="size-1 rounded-full bg-green-500/80" />
        </div>
        <div className="p-1.5 space-y-1">
          <div className="h-0.5 w-3/4 rounded bg-gray-500/60" />
          <div className="h-0.5 w-1/2 rounded bg-gray-600/50" />
        </div>
      </div>
    );
  }
  if (variant === "terminal") {
    return (
      <div className="h-9 w-full rounded-md bg-[#0a100c] border border-emerald-500/25 overflow-hidden">
        <div className="flex items-center gap-1 px-1.5 h-3 border-b border-emerald-500/15">
          <span className="text-[6px] text-emerald-400/80 font-mono leading-none">❯_</span>
        </div>
        <div className="p-1.5 space-y-1">
          <div className="h-0.5 w-2/3 rounded bg-emerald-400/40" />
          <div className="h-0.5 w-1/2 rounded bg-emerald-400/25" />
        </div>
      </div>
    );
  }
  if (variant === "minimal") {
    return (
      <div className="h-9 w-full rounded-md bg-muted/50 border border-border/50 p-1.5 space-y-1">
        <div className="h-0.5 w-3/4 rounded bg-foreground/30" />
        <div className="h-0.5 w-1/2 rounded bg-foreground/20" />
        <div className="h-0.5 w-2/3 rounded bg-foreground/25" />
      </div>
    );
  }
  if (variant === "glass") {
    return (
      <div className="h-9 w-full rounded-md bg-gradient-to-br from-primary/15 via-card to-card border border-border/50 overflow-hidden">
        <div className="flex items-center px-1.5 h-3 border-b border-border/30">
          <span className="h-1 w-4 rounded-full bg-primary/40" />
        </div>
        <div className="p-1.5 space-y-1">
          <div className="h-0.5 w-3/4 rounded bg-foreground/30" />
          <div className="h-0.5 w-1/2 rounded bg-foreground/20" />
        </div>
      </div>
    );
  }
  // editor
  return (
    <div className="h-9 w-full rounded-md bg-muted border border-border/60 overflow-hidden">
      <div className="flex items-center px-1.5 h-3 bg-foreground/5 border-b border-border/50">
        <span className="h-0.5 w-5 rounded bg-foreground/30" />
      </div>
      <div className="p-1.5 space-y-1">
        <div className="h-0.5 w-3/4 rounded bg-foreground/30" />
        <div className="h-0.5 w-1/2 rounded bg-foreground/20" />
      </div>
    </div>
  );
}

const ACCENT_COLORS: { value: AccentColor; label: string; light: string; dark: string }[] = [
  { value: "blue", label: "Blue", light: "#3b5eee", dark: "#6b8aff" },
  { value: "purple", label: "Purple", light: "#8b5cf6", dark: "#a78bfa" },
  { value: "green", label: "Green", light: "#16a34a", dark: "#4ade80" },
  { value: "orange", label: "Orange", light: "#ea580c", dark: "#fb923c" },
  { value: "red", label: "Red", light: "#dc2626", dark: "#f87171" },
  { value: "cyan", label: "Cyan", light: "#0891b2", dark: "#22d3ee" },
  { value: "pink", label: "Pink", light: "#db2777", dark: "#f472b6" },
  { value: "yellow", label: "Yellow", light: "#ca8a04", dark: "#facc15" },
  { value: "indigo", label: "Indigo", light: "#4f46e5", dark: "#818cf8" },
  { value: "teal", label: "Teal", light: "#0d9488", dark: "#2dd4bf" },
  { value: "rose", label: "Rose", light: "#e11d48", dark: "#fb7185" },
  { value: "emerald", label: "Emerald", light: "#059669", dark: "#34d399" },
];

export function AppearanceSection() {
  const { t } = useTranslation();
  const { appearance, updateAppearance } = useSettingsStore();
  const { theme: colorMode, setTheme: setColorMode } = useThemeTransition();
  const isDark = colorMode === "dark";

  const update = (partial: Record<string, unknown>) => {
    updateAppearance(partial as Partial<typeof appearance>);
    applyAppearanceToDocument({ ...appearance, ...partial });
  };

  const CODE_THEME_OPTIONS: { value: CodeTheme; labelKey: string }[] = [
    { value: "github", labelKey: "settings.appearance.codeBlockTheme.github" },
    { value: "dracula", labelKey: "settings.appearance.codeBlockTheme.dracula" },
    { value: "monokai", labelKey: "settings.appearance.codeBlockTheme.monokai" },
    { value: "vscode-dark", labelKey: "settings.appearance.codeBlockTheme.vscodeDark" },
    { value: "nord", labelKey: "settings.appearance.codeBlockTheme.nord" },
  ];

  const CODE_BLOCK_VARIANTS: { value: CodeBlockVariant; labelKey: string }[] = [
    { value: "mac", labelKey: "settings.appearance.codeBlockStyle.mac" },
    { value: "editor", labelKey: "settings.appearance.codeBlockStyle.editor" },
    { value: "terminal", labelKey: "settings.appearance.codeBlockStyle.terminal" },
    { value: "minimal", labelKey: "settings.appearance.codeBlockStyle.minimal" },
    { value: "glass", labelKey: "settings.appearance.codeBlockStyle.glass" },
  ];

  const DENSITY_OPTIONS: { value: Density; labelKey: string; descKey: string }[] = [
    { value: "compact", labelKey: "settings.appearance.density.compact", descKey: "settings.appearance.density.compact.desc" },
    { value: "comfortable", labelKey: "settings.appearance.density.comfortable", descKey: "settings.appearance.density.comfortable.desc" },
    { value: "spacious", labelKey: "settings.appearance.density.spacious", descKey: "settings.appearance.density.spacious.desc" },
  ];

  return (
    <div className="space-y-4">
      <SectionHeader title={t("settings.appearance.title")} description={t("settings.appearance.description")} />

      <SettingCard title={t("settings.appearance.colorMode")} description={t("settings.appearance.colorMode.description")}>
        <div className="flex items-center gap-1 bg-muted/60 rounded-lg p-1 w-fit">
          {([
            { value: "light", labelKey: "settings.appearance.colorMode.light", icon: Sun },
            { value: "dark", labelKey: "settings.appearance.colorMode.dark", icon: Moon },
            { value: "system", labelKey: "settings.appearance.colorMode.system", icon: null },
          ] as const).map((opt) => {
            const Icon = opt.icon;
            return (
              <button
                key={opt.value}
                onClick={(e) => setColorMode(opt.value, e)}
                className={cn(
                  "flex items-center gap-1.5 px-3.5 py-1.5 rounded-md text-[13px] font-medium transition-colors cursor-pointer",
                  colorMode === opt.value ? "bg-background shadow-sm text-foreground" : "text-muted-foreground hover:text-foreground"
                )}
              >
                {Icon && <Icon className="h-3.5 w-3.5" />}
                {t(opt.labelKey)}
              </button>
            );
          })}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.appearance.theme")} description={t("settings.appearance.theme.description")}>
        <div className="grid grid-cols-5 gap-2">
          {THEME_PREVIEWS.map((th) => {
            const colors = isDark ? th.dark : th.light;
            const isActive = appearance.themeName === th.value;
            return (
              <button
                key={th.value}
                onClick={() => update({ themeName: th.value })}
                className={cn(
                  "group relative flex flex-col rounded-lg border p-0 transition-all cursor-pointer overflow-hidden",
                  isActive ? "border-primary ring-1 ring-primary" : "border-border/50 hover:border-border"
                )}
              >
                <div className="flex gap-[2px] p-[6px] pb-0">
                  <div className="h-8 flex-1 rounded-md" style={{ backgroundColor: colors.muted }} />
                  <div className="flex flex-col gap-[2px] flex-1">
                    <div className="h-3 flex-1 rounded-sm" style={{ backgroundColor: colors.bg }} />
                    <div className="h-[6px] rounded-sm" style={{ backgroundColor: colors.primary, opacity: 0.7 }} />
                  </div>
                </div>
                <div className="px-2 py-1.5 flex items-center justify-between">
                  <span className={cn(
                    "text-[11px] font-medium truncate",
                    isActive ? "text-primary" : "text-muted-foreground group-hover:text-foreground"
                  )}>
                    {t(th.labelKey)}
                  </span>
                  {isActive && <Check className="h-3 w-3 text-primary shrink-0" />}
                </div>
              </button>
            );
          })}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.appearance.accentColor")} description={t("settings.appearance.accentColor.description")}>
        <div className="grid grid-cols-6 gap-2">
          {ACCENT_COLORS.map((a) => {
            const isActive = appearance.accentColor === a.value;
            return (
              <button
                key={a.value}
                onClick={() => update({ accentColor: a.value })}
                className={cn(
                  "flex flex-col items-center gap-1.5 rounded-lg border p-2 transition-all cursor-pointer",
                  isActive ? "border-primary bg-primary/5" : "border-border/30 hover:border-border"
                )}
              >
                <div
                  className="h-6 w-6 rounded-full"
                  style={{ backgroundColor: isDark ? a.dark : a.light }}
                />
                <span className={cn(
                  "text-[10px] font-medium",
                  isActive ? "text-primary" : "text-muted-foreground"
                )}>
                  {a.label}
                </span>
              </button>
            );
          })}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.appearance.codeBlockTheme")} description={t("settings.appearance.codeBlockTheme.description")}>
        <div className="flex flex-wrap gap-2">
          {CODE_THEME_OPTIONS.map((c) => (
            <button
              key={c.value}
              onClick={() => update({ codeTheme: c.value })}
              className={cn(
                "px-3 py-1.5 rounded-md border text-[13px] font-mono transition-all cursor-pointer",
                appearance.codeTheme === c.value
                  ? "border-primary bg-primary/5 text-primary font-medium"
                  : "border-border/50 text-muted-foreground hover:border-border hover:text-foreground"
              )}
            >
              {t(c.labelKey)}
            </button>
          ))}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.appearance.codeBlockStyle")} description={t("settings.appearance.codeBlockStyle.description")}>
        <div className="grid grid-cols-5 gap-2">
          {CODE_BLOCK_VARIANTS.map((v) => {
            const isActive = (appearance.codeBlockVariant ?? "mac") === v.value;
            return (
              <button
                key={v.value}
                onClick={() => update({ codeBlockVariant: v.value })}
                className={cn(
                  "group flex flex-col gap-1.5 rounded-lg border p-1.5 transition-all cursor-pointer",
                  isActive ? "border-primary ring-1 ring-primary" : "border-border/50 hover:border-border"
                )}
              >
                <VariantThumb variant={v.value} />
                <span className={cn(
                  "flex items-center justify-center gap-1 text-[10px] font-medium",
                  isActive ? "text-primary" : "text-muted-foreground group-hover:text-foreground"
                )}>
                  {t(v.labelKey)}
                  {isActive && <Check className="h-2.5 w-2.5 shrink-0" />}
                </span>
              </button>
            );
          })}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.appearance.density")} description={t("settings.appearance.density.description")}>
        <div className="grid grid-cols-3 gap-2">
          {DENSITY_OPTIONS.map((d) => (
            <button
              key={d.value}
              onClick={() => update({ density: d.value })}
              className={cn(
                "px-3 py-2.5 rounded-lg border text-left transition-all cursor-pointer",
                appearance.density === d.value
                  ? "border-primary bg-primary/5"
                  : "border-border/50 hover:border-border"
              )}
            >
              <div className={cn("text-[13px] font-medium", appearance.density === d.value ? "text-primary" : "text-foreground")}>
                {t(d.labelKey)}
              </div>
              <div className="text-[11px] text-muted-foreground mt-0.5">{t(d.descKey)}</div>
            </button>
          ))}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.appearance.display")} description={t("settings.appearance.display.description")}>
        <div className="space-y-2.5">
          <ToggleRow label={t("settings.appearance.display.showBreadcrumbs")} checked={appearance.showBreadcrumbs} onChange={(v) => update({ showBreadcrumbs: v })} />
          <ToggleRow label={t("settings.appearance.display.showLineNumbers")} checked={appearance.showLineNumbers} onChange={(v) => update({ showLineNumbers: v })} />
          <ToggleRow label={t("settings.appearance.display.wordWrap")} checked={appearance.wordWrap} onChange={(v) => update({ wordWrap: v })} />
          <ToggleRow label={t("settings.appearance.display.showMinimap")} checked={appearance.showMinimap} onChange={(v) => update({ showMinimap: v })} />
          <ToggleRow label={t("settings.appearance.display.dotGrid")} checked={appearance.dotGrid} onChange={(v) => update({ dotGrid: v })} />
        </div>
      </SettingCard>
    </div>
  );
}
