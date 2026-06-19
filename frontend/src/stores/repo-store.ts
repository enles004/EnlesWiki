import { create } from "zustand";
import {
  createJSONStorage,
  devtools as zustandDevtools,
  persist,
} from "zustand/middleware";
import { RepoState } from "@/types/repo.types";

export const useRepoStore = create<RepoState>()(
  zustandDevtools(
    persist(
      (set) => ({
        selectedRepo: null,
        selectedRepoId: null,
        setSelectedRepo: (repo) => set({
          selectedRepo: repo,
          selectedRepoId: repo ? repo.id : null
        }),
      }),
      {
        name: "repo-store",
        storage: createJSONStorage(() =>
          typeof window !== "undefined"
            ? localStorage
            : {
              getItem: () => null,
              setItem: () => { },
              removeItem: () => { },
            },
        ),
      },
    ),
  ),
);


