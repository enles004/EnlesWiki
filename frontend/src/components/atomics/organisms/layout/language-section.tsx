"use client";

import { useTranslation } from "@/i18n/use-translation";
import { useSettingsStore, applyAppearanceToDocument, type Language } from "@/stores/settings-store";
import { cn } from "@/libs/utils";
import { SectionHeader } from "./settings-shared";

export function LanguageSection() {
  const { t } = useTranslation();
  const { appearance, updateAppearance } = useSettingsStore();

  const update = (partial: Record<string, unknown>) => {
    updateAppearance(partial as Partial<typeof appearance>);
    applyAppearanceToDocument({ ...appearance, ...partial });
  };

  const LANG_OPTIONS: { value: Language; label: string; flag: string }[] = [
    { value: "en", label: "English", flag: "\u{1F1FA}\u{1F1F8}" },
    { value: "vi", label: "Ti\u1EBFng Vi\u1EC7t", flag: "\u{1F1FB}\u{1F1F3}" },
  ];

  return (
    <div className="space-y-6">
      <SectionHeader title={t("settings.language")} description={t("settings.language.description")} />
      <div className="grid grid-cols-2 gap-3 max-w-sm">
        {LANG_OPTIONS.map((l) => (
          <button
            key={l.value}
            onClick={() => update({ language: l.value })}
            className={cn(
              "flex items-center gap-3 px-4 py-3 rounded-lg border transition-all cursor-pointer",
              appearance.language === l.value
                ? "border-primary bg-primary/5"
                : "border-border/50 hover:border-border"
            )}
          >
            <span className="text-xl">{l.flag}</span>
            <div className="text-left">
              <div className={cn(
                "text-[13px] font-medium",
                appearance.language === l.value ? "text-primary" : "text-foreground"
              )}>
                {l.label}
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
