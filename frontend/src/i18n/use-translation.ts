import { useSettingsStore, type Language } from "@/stores/settings-store";
import { en } from "@/i18n/en";
import { vi } from "@/i18n/vi";

const dictionaries: Record<Language, Record<string, string>> = { en, vi };

type InterpolationParams = Record<string, string | number>;

export function t(key: string, params?: InterpolationParams, lang?: Language): string {
  const language = lang || (typeof window !== "undefined"
    ? useSettingsStore.getState().appearance.language
    : "en");
  const dict = dictionaries[language] || dictionaries.en;
  let value = dict[key] || dictionaries.en[key] || key;
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      value = value.replace(new RegExp(`\\{${k}\\}`, "g"), String(v));
    });
  }
  return value;
}

export function useTranslation() {
  const language = useSettingsStore((s) => s.appearance.language);
  return {
    t: (key: string, params?: InterpolationParams) => t(key, params, language),
    language,
  };
}
