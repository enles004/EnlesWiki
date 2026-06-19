import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function buildRepoUrl(base: string, repoName: string, extra?: Record<string, string>) {
  const params = new URLSearchParams({ repo: repoName });
  if (extra) {
    for (const [k, v] of Object.entries(extra)) {
      params.set(k, v);
    }
  }
  return `${base}?${params.toString()}`;
}
