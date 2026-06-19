"use client";

import { useCallback } from "react";
import { useTheme } from "next-themes";
import { flushSync } from "react-dom";

export function useThemeTransition() {
  const { setTheme, theme } = useTheme();

  const transitionToTheme = useCallback(
    (newTheme: string, e?: React.MouseEvent) => {
      const x = e ? e.clientX : window.innerWidth / 2;
      const y = e ? e.clientY : window.innerHeight / 2;

      document.documentElement.style.setProperty("--transition-x", `${x}px`);
      document.documentElement.style.setProperty("--transition-y", `${y}px`);

      if (!("startViewTransition" in document)) {
        setTheme(newTheme);
        return;
      }

      (document as any).startViewTransition(() => {
        flushSync(() => {
          setTheme(newTheme);
        });
      });
    },
    [setTheme]
  );

  return { theme, setTheme: transitionToTheme };
}
