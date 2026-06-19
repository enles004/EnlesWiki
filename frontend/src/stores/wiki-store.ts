import { create } from "zustand";
import { devtools as zustandDevtools } from "zustand/middleware";
import { WikiState } from "@/types/wiki.types";

const initialState = {
  selectedRepoId: null as string | null,
  fileTree: null as WikiState["fileTree"],
  expandedPaths: new Set<string>(),
  selectedEntityId: null as string | null,
};

export const useWikiStore = create<WikiState>()(
  zustandDevtools(
    (set) => ({
      ...initialState,
      setSelectedRepoId: (id) => set({ selectedRepoId: id }),
      setFileTree: (tree) => set({ fileTree: tree }),
      toggleExpandedPath: (path) =>
        set((state) => {
          const next = new Set(state.expandedPaths);
          if (next.has(path)) {
            next.delete(path);
          } else {
            next.add(path);
          }
          return { expandedPaths: next };
        }),
      setSelectedEntityId: (id) => set({ selectedEntityId: id }),
      reset: () => set(initialState),
    }),
    { name: "wiki-store" },
  ),
);
