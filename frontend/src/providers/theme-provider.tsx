"use client";

import * as React from "react";
import { ThemeProvider } from "next-themes";
import { useApplySettings } from "@/hooks/use-apply-settings";

export function AppThemeProvider({ children }: { children: React.ReactNode }) {
  useApplySettings();

  return (
    <ThemeProvider attribute="class" defaultTheme="dark" enableSystem>
      {children}
    </ThemeProvider>
  );
}
