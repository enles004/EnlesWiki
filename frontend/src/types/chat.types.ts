export interface Citation {
      node_id: string;
      file_path: string;
      start_line: number;
      end_line: number;
      score: number;
      code_text?: string;
}

export interface ChatAnswerResponse {
      query: string;
      answer: string;
      context: Citation[];
      session_id?: string;
      session_title?: string;
}


export interface SessionHistory {
      id: string;
      title: string;
      query_mode?: "fast" | "thinking";
      created_at: string;
      updated_at: string;
}

export interface DiagramEntry {
  type: string;
  diagram_type?: string;
  mermaid_code: string;
  caption?: string;
}

export interface ChatMessage {
      role: string;
      content: string;
      context?: Citation[];
      diagrams?: DiagramEntry[];
      created_at: string;
}

export type QueryMode = "fast" | "thinking";

export interface SSETokenEvent {
      type: "token";
      content: string;
}

export interface SSEContextEvent {
      type: "context";
      citations: Citation[];
}

export interface SSEDoneEvent {
      type: "done";
      session_id?: string;
      session_title?: string;
      trace?: PipelineStep[];
      duration_ms?: number;
      suggested_questions?: string[];
}

export interface SSEErrorEvent {
      type: "error";
      message: string;
      step?: string;
}

export type PipelineStep = {
  step: string;
  label: string;
  status: "completed" | "in_progress" | "failed" | "need_more";
  meta: Record<string, unknown>;
  timestamp: number;
};

export interface SSEStepEvent {
  type: "step";
  step: string;
  label: string;
  status: string;
  meta: Record<string, unknown>;
  timestamp: number;
}

export interface SSEProgressEvent {
  type: "progress";
  step: string;
  message: string;
  count?: number;
  total?: number;
  timestamp: number;
}

export interface SSEThinkingEvent {
  type: "thinking";
  content: string;
}

export interface SSEGraphEvent {
  type: "graph";
  nodes: Array<{
    id: string;
    label: string;
    type: string;
    file_path: string;
    start_line: number | null;
  }>;
  edges: Array<{
    source: string;
    target: string;
    type: string;
  }>;
}

export interface SSEDiagramEvent {
  type: "diagram";
  diagrams: DiagramEntry[];
}

export type SSEEvent = SSETokenEvent | SSEContextEvent | SSEDoneEvent | SSEErrorEvent | SSEStepEvent | SSEGraphEvent | SSEDiagramEvent | SSEProgressEvent | SSEThinkingEvent;
