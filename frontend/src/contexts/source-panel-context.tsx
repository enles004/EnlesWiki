"use client";

import { createContext, useContext, useState, useCallback, useRef } from "react";
import type { Citation } from "@/types/chat.types";

interface SourcePanelState {
  context: Citation[];
  open: boolean;
  sourceIndex: number | null;
  query: string;
  highlightCitationIndex: number | null;
}

interface SourcePanelContextType {
  sourcePanel: SourcePanelState;
  toggleSourcePanel: (context: Citation[], index: number, query?: string) => void;
  closeSourcePanel: () => void;
  scrollToMessage?: (index: number) => void;
  registerScrollToMessage: (fn: (index: number) => void) => void;
  highlightCitation: (context: Citation[], messageIndex: number, citationIndex: number, query?: string) => void;
  clearHighlight: () => void;
}

const SourcePanelContext = createContext<SourcePanelContextType>({
  sourcePanel: { context: [], open: false, sourceIndex: null, query: "", highlightCitationIndex: null },
  toggleSourcePanel: () => {},
  closeSourcePanel: () => {},
  registerScrollToMessage: () => {},
  highlightCitation: () => {},
  clearHighlight: () => {},
});

export function SourcePanelProvider({ children }: { children: React.ReactNode }) {
  const [sourcePanel, setSourcePanel] = useState<SourcePanelState>({ context: [], open: false, sourceIndex: null, query: "", highlightCitationIndex: null });
  const scrollToMessageRef = useRef<((index: number) => void) | null>(null);

  const toggleSourcePanel = useCallback((context: Citation[], index: number, query?: string) => {
    setSourcePanel((prev) => {
      if (prev.open && prev.sourceIndex === index) {
        return { ...prev, open: false, highlightCitationIndex: null };
      }
      return { context, open: true, sourceIndex: index, query: query ?? "", highlightCitationIndex: null };
    });
  }, []);

  const closeSourcePanel = useCallback(() => {
    setSourcePanel((p) => ({ ...p, open: false, sourceIndex: null, query: "", highlightCitationIndex: null }));
  }, []);

  const highlightCitation = useCallback((context: Citation[], messageIndex: number, citationIndex: number, query?: string) => {
    setSourcePanel({ context, open: true, sourceIndex: messageIndex, query: query ?? "", highlightCitationIndex: citationIndex });
  }, []);

  const clearHighlight = useCallback(() => {
    setSourcePanel((p) => ({ ...p, highlightCitationIndex: null }));
  }, []);

  const registerScrollToMessage = useCallback((fn: (index: number) => void) => {
    scrollToMessageRef.current = fn;
  }, []);

  const scrollToMessage = useCallback((index: number) => {
    scrollToMessageRef.current?.(index);
  }, []);

  return (
    <SourcePanelContext.Provider value={{ sourcePanel, toggleSourcePanel, closeSourcePanel, scrollToMessage, registerScrollToMessage, highlightCitation, clearHighlight }}>
      {children}
    </SourcePanelContext.Provider>
  );
}

export function useSourcePanel() {
  return useContext(SourcePanelContext);
}
