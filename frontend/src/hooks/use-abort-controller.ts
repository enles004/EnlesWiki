import { useRef, useCallback } from "react";

export function useAbortController() {
  const controllerRef = useRef<AbortController | null>(null);

  const createController = useCallback(() => {
    if (controllerRef.current) {
      controllerRef.current.abort();
    }
    controllerRef.current = new AbortController();
    return controllerRef.current;
  }, []);

  const abort = useCallback(() => {
    if (controllerRef.current) {
      controllerRef.current.abort();
      controllerRef.current = null;
    }
  }, []);

  return { createController, abort };
}
