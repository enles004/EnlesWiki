import { create } from "zustand";

export interface ActiveStream {
  id: string;
  sessionId?: string;
  /** Repo the chat belongs to — kept so the activity dock can deep-link back
   *  to the session from any page, regardless of the currently active repo. */
  repoName?: string;
  status: "streaming" | "done" | "error";
  error?: string;
}

interface ActiveStreamStore {
  streams: Record<string, ActiveStream>;
  registerStream: (id: string, sessionId?: string, repoName?: string) => void;
  setStreamSessionId: (id: string, sessionId: string) => void;
  completeStream: (id: string) => void;
  failStream: (id: string, error?: string) => void;
  clearStream: (sessionId: string) => void;
}

export const useActiveStreamStore = create<ActiveStreamStore>((set) => ({
  streams: {},

  registerStream: (id: string, sessionId?: string, repoName?: string) => {
    set((state) => ({
      streams: {
        ...state.streams,
        [id]: { id, sessionId, repoName, status: "streaming" },
      },
    }));
  },

  setStreamSessionId: (id: string, sessionId: string) => {
    set((state) => {
      const stream = state.streams[id];
      if (!stream) return state;
      return {
        streams: {
          ...state.streams,
          [id]: { ...stream, sessionId },
        },
      };
    });
  },

  completeStream: (id: string) => {
    set((state) => {
      if (!state.streams[id]) return state;
      const next = { ...state.streams };
      delete next[id];
      return { streams: next };
    });
  },

  failStream: (id: string, error?: string) => {
    set((state) => {
      if (!state.streams[id]) return state;
      const next = { ...state.streams };
      delete next[id];
      return { streams: next };
    });
  },

  clearStream: (sessionId: string) => {
    set((state) => {
      const next = { ...state.streams };
      const targetKey = Object.keys(next).find(
        (k) => next[k].sessionId === sessionId,
      );
      if (targetKey) delete next[targetKey];
      return { streams: next };
    });
  },
}));
