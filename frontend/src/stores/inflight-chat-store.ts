import { create } from "zustand";

/**
 * Holds the live messages of in-flight chat answers in a module-level store so
 * they survive client-side navigation (unlike component state). The streaming
 * loop writes here directly — independent of whether the chat component is
 * mounted — so tokens keep accumulating after the user switches tabs, and the
 * component can re-hydrate (and keep syncing) when they return.
 *
 * `messages` is opaque (the chat component owns the concrete Message shape).
 */
export interface InflightChatEntry {
  streamId: string;
  sessionId?: string;
  repoName?: string;
  messages: unknown[];
  status: "streaming" | "done";
}

interface InflightChatStore {
  entries: Record<string, InflightChatEntry>;
  start: (
    streamId: string,
    sessionId: string | undefined,
    repoName: string | undefined,
    messages: unknown[],
  ) => void;
  update: (streamId: string, messages: unknown[]) => void;
  setSession: (streamId: string, sessionId: string) => void;
  finish: (streamId: string) => void;
  remove: (streamId: string) => void;
}

export const useInflightChatStore = create<InflightChatStore>((set) => ({
  entries: {},

  start: (streamId, sessionId, repoName, messages) =>
    set((s) => {
      // Prune finished entries for the same view: a stale "done" entry would
      // otherwise win findInflightForView and overwrite the new submission's
      // optimistic messages the instant the user presses Enter.
      const next: Record<string, InflightChatEntry> = {};
      for (const e of Object.values(s.entries)) {
        const sameView = sessionId
          ? e.sessionId === sessionId
          : !e.sessionId && e.repoName === repoName;
        if (e.status === "done" && sameView) continue;
        next[e.streamId] = e;
      }
      next[streamId] = {
        streamId,
        sessionId,
        repoName,
        messages,
        status: "streaming",
      };
      return { entries: next };
    }),

  update: (streamId, messages) =>
    set((s) => {
      const entry = s.entries[streamId];
      if (!entry) return s;
      return { entries: { ...s.entries, [streamId]: { ...entry, messages } } };
    }),

  setSession: (streamId, sessionId) =>
    set((s) => {
      const entry = s.entries[streamId];
      if (!entry) return s;
      return { entries: { ...s.entries, [streamId]: { ...entry, sessionId } } };
    }),

  finish: (streamId) =>
    set((s) => {
      const entry = s.entries[streamId];
      if (!entry) return s;
      return {
        entries: { ...s.entries, [streamId]: { ...entry, status: "done" } },
      };
    }),

  remove: (streamId) =>
    set((s) => {
      if (!s.entries[streamId]) return s;
      const next = { ...s.entries };
      delete next[streamId];
      return { entries: next };
    }),
}));

/**
 * Find the in-flight entry for the chat the component is currently showing:
 * by session id when known, otherwise (a brand-new chat) the session-less
 * stream for the same repo. Streaming entries always win over finished ones,
 * and ties resolve to the most recent — `find()` used to return the OLDEST
 * match, so a finished entry from the previous turn would overwrite the new
 * turn's optimistic messages right after submit.
 */
export function findInflightForView(
  entries: Record<string, InflightChatEntry>,
  sessionId: string | undefined,
  repoName: string | undefined,
): InflightChatEntry | undefined {
  const matches = Object.values(entries).filter((e) =>
    sessionId ? e.sessionId === sessionId : !e.sessionId && e.repoName === repoName,
  );
  if (matches.length === 0) return undefined;
  const streaming = matches.filter((e) => e.status === "streaming");
  const pool = streaming.length > 0 ? streaming : matches;
  return pool[pool.length - 1];
}
