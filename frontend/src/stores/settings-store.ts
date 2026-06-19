import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ThemeName = "default" | "claude" | "cafein";
export type ColorMode = "light" | "dark" | "system";
export type FontFamily = "geist" | "inter" | "roboto" | "jetbrains-mono" | "system";
export type FontSize = "small" | "medium" | "large";
export type CodeTheme = "github" | "dracula" | "monokai" | "vscode-dark" | "nord";
export type CodeBlockVariant = "mac" | "editor" | "terminal" | "minimal" | "glass";
export type Density = "compact" | "comfortable" | "spacious";
export type AccentColor = "blue" | "purple" | "green" | "orange" | "red" | "cyan" | "pink" | "yellow" | "indigo" | "teal" | "rose" | "emerald";
export type ContentWidth = "fixed" | "full";
export type Language = "en" | "vi";

export interface RepoUpdatesSettings {
  autoUpdate: boolean;
  askBeforeUpdate: boolean;
}

export interface AppearanceSettings {
  themeName: ThemeName;
  colorMode: ColorMode;
  accentColor: AccentColor;
  fontFamily: FontFamily;
  fontSize: FontSize;
  codeTheme: CodeTheme;
  codeBlockVariant: CodeBlockVariant;
  density: Density;
  contentWidth: ContentWidth;
  language: Language;
  showBreadcrumbs: boolean;
  showLastEdited: boolean;
  showLineNumbers: boolean;
  showMinimap: boolean;
  wordWrap: boolean;
  compactMode: boolean;
  dotGrid: boolean;
}

interface SettingsState {
  appearance: AppearanceSettings;
  repoUpdates: RepoUpdatesSettings;
  updateAppearance: (partial: Partial<AppearanceSettings>) => void;
  updateRepoUpdates: (partial: Partial<RepoUpdatesSettings>) => void;
  resetAppearance: () => void;
}

const DEFAULT_APPEARANCE: AppearanceSettings = {
  themeName: "default",
  colorMode: "dark",
  accentColor: "blue",
  fontFamily: "system",
  fontSize: "medium",
  codeTheme: "github",
  codeBlockVariant: "mac",
  density: "comfortable",
  contentWidth: "full",
  language: "en",
  showBreadcrumbs: true,
  showLastEdited: false,
  showLineNumbers: true,
  showMinimap: false,
  wordWrap: true,
  compactMode: false,
  dotGrid: true,
};

const DEFAULT_REPO_UPDATES: RepoUpdatesSettings = {
  autoUpdate: false,
  askBeforeUpdate: true,
};

const FONT_FAMILY_MAP: Record<FontFamily, string> = {
  geist: "var(--font-geist-sans), sans-serif",
  inter: "'Inter', sans-serif",
  roboto: "'Roboto', sans-serif",
  "jetbrains-mono": "'JetBrains Mono', monospace",
  system: "system-ui, -apple-system, sans-serif",
};

const FONT_SIZE_PX_MAP: Record<FontSize, string> = {
  small: "14px",
  medium: "16px",
  large: "18px",
};

const DENSITY_CLASS_MAP: Record<Density, string> = {
  compact: "density-compact",
  comfortable: "",
  spacious: "density-spacious",
};

export function applyAppearanceToDocument(settings: AppearanceSettings) {
  const root = document.documentElement;

  root.setAttribute("data-theme", settings.themeName);
  root.setAttribute("data-accent", settings.accentColor);
  root.setAttribute("data-code-theme", settings.codeTheme);
  root.setAttribute("data-density", settings.density);
  root.setAttribute("data-content-width", settings.contentWidth);
  root.setAttribute("lang", settings.language);

  root.style.setProperty("font-family", FONT_FAMILY_MAP[settings.fontFamily]);
  root.style.setProperty("font-size", FONT_SIZE_PX_MAP[settings.fontSize]);

  Object.values(DENSITY_CLASS_MAP).forEach((cls) => { if (cls) root.classList.remove(cls); });
  if (DENSITY_CLASS_MAP[settings.density]) root.classList.add(DENSITY_CLASS_MAP[settings.density]);

  root.classList.toggle("compact-mode", settings.compactMode);
  root.classList.toggle("dot-grid-hidden", !settings.dotGrid);
  root.classList.toggle("no-line-numbers", !settings.showLineNumbers);
  root.classList.toggle("no-word-wrap", !settings.wordWrap);
  root.classList.toggle("no-minimap", !settings.showMinimap);
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      appearance: { ...DEFAULT_APPEARANCE },
      repoUpdates: { ...DEFAULT_REPO_UPDATES },
      updateAppearance: (partial) =>
        set((state) => ({
          appearance: { ...state.appearance, ...partial },
        })),
      updateRepoUpdates: (partial) =>
        set((state) => ({
          repoUpdates: { ...state.repoUpdates, ...partial },
        })),
      resetAppearance: () =>
        set({ appearance: { ...DEFAULT_APPEARANCE } }),
    }),
    {
      name: "enleswiki-settings",
      onRehydrateStorage: () => (state) => {
        if (state) {
          applyAppearanceToDocument(state.appearance);
        }
      },
    }
  )
);
