import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { ChatAnswerResponse, SessionHistory, ChatMessage, QueryMode } from "@/types/chat.types";
import { ApiResponse } from "@/types/common.types";

export const chatService = {
      async answer(repoId: string, query: string, topK: number = 5, socketId?: string, sessionId?: string): Promise<ChatAnswerResponse> {
            const response = await internalApi.post<ApiResponse<ChatAnswerResponse>>(
                  internalEndpoints.chat.answer,
                  {
                        project_id: repoId,
                        query,
                        top_k: topK,
                        socket_id: socketId,
                        session_id: sessionId
                  }
            );
            return response.data.data!;
      },

      async answerStream(
            repoId: string,
            query: string,
            mode: QueryMode = "fast",
            topK: number = 5,
            sessionId?: string,
            signal?: AbortSignal
      ): Promise<Response> {
            return fetch("/api/chat/answer", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                        project_id: repoId,
                        query,
                        mode,
                        top_k: topK,
                        session_id: sessionId,
                  }),
                  signal,
            });
      },

      async getSessions(repoId: string, page: number = 1, limit: number = 20): Promise<SessionHistory[]> {
            const response = await internalApi.get<ApiResponse<SessionHistory[]>>(
                  internalEndpoints.chat.sessions(repoId, page, limit)
            );
            return response.data.data || [];
      },

      async getMessages(sessionId: string): Promise<ChatMessage[]> {
            const response = await internalApi.get<ApiResponse<ChatMessage[]>>(
                  internalEndpoints.chat.messages(sessionId)
            );
            return response.data.data || [];
      },
      async deleteSession(sessionId: string): Promise<void> {
            await internalApi.delete(
                  internalEndpoints.chat.deleteSession(sessionId)
            );
      },
      async getSessionGraph(sessionId: string): Promise<{ nodes: any[]; edges: any[] }> {
            const response = await internalApi.get<ApiResponse<{ nodes: any[]; edges: any[] }>>(
                  internalEndpoints.chat.sessionGraph(sessionId)
            );
            return response.data.data || { nodes: [], edges: [] };
      },

      async submitFeedback(payload: {
            repo_id: string;
            query: string;
            answer: string;
            feedback: string; // 'upvote' or 'downvote'
            comment?: string;
            session_id?: string;
            message_id?: string;
      }): Promise<any> {
            try {
                  const response = await internalApi.post(
                        internalEndpoints.chat.feedback,
                        payload
                  );
                  return response.data;
            } catch (error: any) {
                  if (error.response?.data) {
                        console.error("Feedback error data:", JSON.stringify(error.response.data));
                  }
                  throw error;
            }
      },
};

