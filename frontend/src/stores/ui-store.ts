import { create } from "zustand";

interface UiState {
      highlightedFiles: string[];
      setHighlightedFiles: (files: string[]) => void;
      selectedFile: string | null;
      setSelectedFile: (file: string | null) => void;
}

export const useUiStore = create<UiState>((set) => ({
      highlightedFiles: [],
      setHighlightedFiles: (files) => set({ highlightedFiles: files }),
      selectedFile: null,
      setSelectedFile: (file) => set({ selectedFile: file }),
}));
