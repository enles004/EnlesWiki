import { QueryClient } from "@tanstack/react-query";
import { chatSessionsKeys } from "@/hooks/use-chat-sessions";

let queryClient: QueryClient | null = null;
let queue: string[][] = [];

export function initSSECacheBridge(qc: QueryClient) {
  queryClient = qc;
}

export function enqueueInvalidation(key: string[]) {
  queue.push(key);
}

export function drainInvalidations() {
  const pending = queue.splice(0);
  for (const key of pending) {
    queryClient?.invalidateQueries({ queryKey: key });
  }
}

export function invalidateChatSessions() {
  enqueueInvalidation([...chatSessionsKeys.all]);
}
