/**
 * Persists ephemeral message metadata (queryMode, suggestedQuestions,
 * attachments) to localStorage so they survive page reloads.
 *
 * Key: enleswiki:chat:meta:{sessionId}
 * Value: Record<msgIndex, MessageMeta>
 */

export interface MessageMeta {
  queryMode?: "fast" | "thinking";
  suggestedQuestions?: string[];
  attachments?: { id: string; content: string }[];
  questionText?: string;
}

const KEY = (sid: string) => `enleswiki:chat:meta:${sid}`;

export function loadSessionMeta(sessionId: string): Record<number, MessageMeta> {
  try {
    const raw = localStorage.getItem(KEY(sessionId));
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

export function saveSessionMeta(
  sessionId: string,
  index: number,
  meta: Partial<MessageMeta>,
) {
  try {
    const existing = loadSessionMeta(sessionId);
    existing[index] = { ...existing[index], ...meta };
    localStorage.setItem(KEY(sessionId), JSON.stringify(existing));
  } catch {}
}

export function clearSessionMeta(sessionId: string) {
  try {
    localStorage.removeItem(KEY(sessionId));
  } catch {}
}
