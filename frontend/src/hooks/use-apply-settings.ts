"use client";

import { useEffect } from "react";
import { useSettingsStore, applyAppearanceToDocument } from "@/stores/settings-store";

export function useApplySettings() {
  const appearance = useSettingsStore((s) => s.appearance);

  useEffect(() => {
    requestAnimationFrame(() => {
      applyAppearanceToDocument(appearance);
    });
  }, [appearance]);
}
