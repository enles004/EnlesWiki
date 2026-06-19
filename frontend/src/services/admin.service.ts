import { internalApi as apiClient } from "@/libs/api/internal-client";

export interface AdminUser {
      id: string;
      username: string;
      email: string;
      active: boolean;
      role: string;
      created_at: string;
      updated_at: string;
      is_github_linked: boolean;
      repo_count: number;
}

export interface PaginationMetadata {
      page: number;
      page_size: number;
      total: number;
      total_pages: number;
}

export interface GenericResponse<T> {
      data: T;
      metadata?: PaginationMetadata;
}

// --- Dashboard Stats Types ---

export interface DashboardStatsResponse {
      users: {
            total: number;
            active: number;
            new_this_period: number;
      };
      repos: {
            total: number;
            indexed: number;
            indexing_in_progress: number;
            indexing_failed: number;
      };
      chat: {
            total_messages: number;
            total_sessions: number;
            active_users: number;
      };
      llm_usage: {
            total_tokens: number;
            total_cost: number;
            total_calls: number;
            by_purpose: Record<string, { calls: number; total_tokens: number; estimated_cost: number }>;
      };
      wiki: {
            total_docs: number;
            total_sections: number;
            verified_sections: number;
            last_generated_at: string | null;
      };
      system_events: {
            unresolved_count: number;
            recent_unresolved: Array<{
                  id: string;
                  event_type: string;
                  severity: string;
                  message: string;
                  created_at: string;
            }>;
      };
      resources: {
            redis_info: Record<string, unknown>;
            celery_queue_sizes: Record<string, number>;
      };
      period_days: number;
}

export interface LLMUsageItem {
      id: string;
      purpose: string;
      model: string;
      provider: string;
      prompt_tokens: number;
      completion_tokens: number;
      total_tokens: number;
      estimated_cost: number;
      user_id: string | null;
      repo_id: string | null;
      created_at: string;
}

export interface LLMUsageSummary {
      total_tokens: number;
      total_cost: number;
      total_calls: number;
      by_purpose: Record<string, { calls: number; total_tokens: number; estimated_cost: number }>;
}

export interface SystemEventItem {
      id: string;
      event_type: string;
      severity: string;
      message: string;
      details: Record<string, unknown> | null;
      created_at: string;
      resolved_at: string | null;
      resolved_by: string | null;
}

export const adminService = {
      getUsers: async (
            page = 1,
            page_size = 10,
            search = "",
            status_account?: boolean,
            status_github_linked?: boolean
      ) => {
            const params = new URLSearchParams();
            params.append("page", page.toString());
            params.append("page_size", page_size.toString());

            if (search) params.append("search", search);
            if (status_account !== undefined) params.append("status_account", status_account.toString());
            if (status_github_linked !== undefined) params.append("status_github_linked", status_github_linked.toString());

            const queryString = params.toString();

            return apiClient.get<GenericResponse<AdminUser[]>>(`/api/admin/users?${queryString}`);
      },

      createUser: async (data: any) => {
            return apiClient.post("/api/admin/users", data);
      },

      toggleStatus: async (userId: string, active: boolean) => {
            return apiClient.put(`/api/admin/users/${userId}/status`, { active });
      },

      deleteUser: async (userId: string) => {
            return apiClient.delete(`/api/admin/users/${userId}`);
      },

      getDashboardStats: async (periodDays = 30) => {
            return apiClient.get<{ data: DashboardStatsResponse }>(
                  `/api/admin/stats/dashboard?period_days=${periodDays}`
            );
      },

      getLLMUsage: async (params: {
            page?: number;
            page_size?: number;
            purpose?: string;
            user_id?: string;
            repo_id?: string;
            from_date?: string;
            to_date?: string;
      } = {}) => {
            const searchParams = new URLSearchParams();
            if (params.page) searchParams.append("page", params.page.toString());
            if (params.page_size) searchParams.append("page_size", params.page_size.toString());
            if (params.purpose) searchParams.append("purpose", params.purpose);
            if (params.user_id) searchParams.append("user_id", params.user_id);
            if (params.repo_id) searchParams.append("repo_id", params.repo_id);
            if (params.from_date) searchParams.append("from_date", params.from_date);
            if (params.to_date) searchParams.append("to_date", params.to_date);
            return apiClient.get<{ data: LLMUsageItem[]; metadata: { page: number; page_size: number; total: number } }>(
                  `/api/admin/stats/llm-usage?${searchParams.toString()}`
            );
      },

      getLLMUsageSummary: async (periodDays = 30) => {
            return apiClient.get<{ data: LLMUsageSummary }>(
                  `/api/admin/stats/llm-usage/summary?period_days=${periodDays}`
            );
      },

      getSystemEvents: async (params: {
            page?: number;
            page_size?: number;
            event_type?: string;
            severity?: string;
            unresolved_only?: boolean;
      } = {}) => {
            const searchParams = new URLSearchParams();
            if (params.page) searchParams.append("page", params.page.toString());
            if (params.page_size) searchParams.append("page_size", params.page_size.toString());
            if (params.event_type) searchParams.append("event_type", params.event_type);
            if (params.severity) searchParams.append("severity", params.severity);
            if (params.unresolved_only) searchParams.append("unresolved_only", "true");
            return apiClient.get<{ data: SystemEventItem[]; metadata: { page: number; page_size: number; total: number } }>(
                  `/api/admin/stats/system-events?${searchParams.toString()}`
            );
      },

      resolveSystemEvent: async (eventId: string) => {
            return apiClient.post(`/api/admin/stats/system-events/${eventId}/resolve`);
      },

      // --- Repositories ---
      getRepos: async (params?: { search?: string; status?: string; page?: number; page_size?: number }) => {
            const searchParams = new URLSearchParams();
            if (params?.search) searchParams.append("search", params.search);
            if (params?.status) searchParams.append("repo_status", params.status);
            if (params?.page) searchParams.append("page", params.page.toString());
            if (params?.page_size) searchParams.append("page_size", params.page_size.toString());
            return apiClient.get(`/api/admin/repos?${searchParams.toString()}`);
      },

      reindexRepo: async (repoId: string) => {
            return apiClient.post(`/api/admin/repos/${repoId}/reindex`);
      },

      getRepoLLMStats: async (repoId: string) => {
            return apiClient.get(`/api/admin/repos/${repoId}/llm-stats`);
      },

      // --- Ingestion Jobs ---
      getJobs: async (params?: { status?: string; repo_id?: string; page?: number; page_size?: number }) => {
            const searchParams = new URLSearchParams();
            if (params?.status) searchParams.append("status_filter", params.status);
            if (params?.repo_id) searchParams.append("repo_id", params.repo_id);
            if (params?.page) searchParams.append("page", params.page.toString());
            if (params?.page_size) searchParams.append("page_size", params.page_size.toString());
            return apiClient.get(`/api/admin/jobs?${searchParams.toString()}`);
      },

      // --- Chat Sessions ---
      getChatSessions: async (params?: { user_id?: string; repo_id?: string; page?: number; page_size?: number }) => {
            const searchParams = new URLSearchParams();
            if (params?.user_id) searchParams.append("user_id", params.user_id);
            if (params?.repo_id) searchParams.append("repo_id", params.repo_id);
            if (params?.page) searchParams.append("page", params.page.toString());
            if (params?.page_size) searchParams.append("page_size", params.page_size.toString());
            return apiClient.get(`/api/admin/chat-sessions?${searchParams.toString()}`);
      },

      getChatSessionMessages: async (sessionId: string) => {
            return apiClient.get(`/api/admin/chat-sessions/${sessionId}`);
      },

      deleteChatSession: async (sessionId: string) => {
            return apiClient.delete(`/api/admin/chat-sessions/${sessionId}`);
      },

      // --- Feedback ---
      getFeedback: async (params?: { page?: number; page_size?: number }) => {
            const searchParams = new URLSearchParams();
            if (params?.page) searchParams.append("page", params.page.toString());
            if (params?.page_size) searchParams.append("page_size", params.page_size.toString());
            return apiClient.get(`/api/admin/feedback?${searchParams.toString()}`);
      },

      // --- GitHub Connections ---
      getGitHubConnections: async () => {
            return apiClient.get("/api/admin/github-connections");
      },

      // --- Settings ---
      getSettings: async () => {
            return apiClient.get("/api/admin/settings");
      },

      updateSetting: async (key: string, value: string) => {
            return apiClient.put("/api/admin/settings", { key, value });
      },

      // --- Audit Log ---
      getAuditLog: async (params?: { admin_id_filter?: string; action?: string; target_type?: string; page?: number; page_size?: number }) => {
            const searchParams = new URLSearchParams();
            if (params?.admin_id_filter) searchParams.append("admin_id_filter", params.admin_id_filter);
            if (params?.action) searchParams.append("action", params.action);
            if (params?.target_type) searchParams.append("target_type", params.target_type);
            if (params?.page) searchParams.append("page", params.page.toString());
            if (params?.page_size) searchParams.append("page_size", params.page_size.toString());
            return apiClient.get(`/api/admin/audit-log?${searchParams.toString()}`);
      },

      // --- Notifications (Admin) ---
      createNotification: async (data: {
            title: string;
            body?: string;
            type?: string;
            user_id?: string;
            template?: string;
      }) => {
            return apiClient.post<{ data: any }>("/api/admin/notifications", data);
      },
      
      getNotifications: async (params: { page?: number; page_size?: number } = {}) => {
            const searchParams = new URLSearchParams();
            if (params.page) searchParams.append("page", params.page.toString());
            if (params.page_size) searchParams.append("page_size", params.page_size.toString());
            return apiClient.get<{ data: any[]; metadata: { page: number; page_size: number; total: number } }>(
                  `/api/admin/notifications?${searchParams.toString()}`
            );
      },

      previewNotificationEmail: async (data: { title: string; body?: string; type?: string; username?: string; template?: string }) => {
            return apiClient.post<GenericResponse<{ subject: string; html: string }>>(
                  "/api/admin/notifications/preview",
                  data,
            );
      },

      // --- Data Export URLs ---
      getReposExportUrl: () => `/api/admin/repos/export`,
      getUsersExportUrl: () => `/api/admin/users/export`,
      getLLMUsageExportUrl: (params?: { date_from?: string; date_to?: string }) => {
            const searchParams = new URLSearchParams();
            if (params?.date_from) searchParams.append("date_from", params.date_from);
            if (params?.date_to) searchParams.append("date_to", params.date_to);
            return `/api/admin/llm-usage/export?${searchParams.toString()}`;
      },
};

// --- Dashboard Stream Types ---

export interface BreakdownRow {
      user?: string | null;
      user_id?: string | null;
      repo?: string | null;
      repo_id?: string | null;
      purpose?: string;
      model?: string;
      calls: number;
      total_tokens: number;
      estimated_cost: number;
}

export interface TimeseriesDay {
      date: string;
      cost: number;
      calls: number;
      tokens: number;
      error_count: number;
      jobs_completed: number;
      jobs_failed: number;
}

export interface ActiveJob {
      repo_id: string;
      name: string;
      status: string;
      progress: number;
      processed_files: number;
      total_files: number;
}

export interface OpsBlock {
      worker_count: number | null;
      queues: Record<string, number>;
      active_jobs: ActiveJob[];
      unresolved_errors: number;
      recent_errors: Array<{
            id: string;
            event_type: string;
            severity: string;
            message: string;
            created_at: string;
      }>;
}

export interface HeavyBlock {
      stats: Partial<Pick<DashboardStatsResponse, "users" | "repos" | "chat" | "llm_usage" | "wiki" | "period_days">>;
      usage_user_repo: BreakdownRow[];
      usage_purpose_model: BreakdownRow[];
      timeseries: TimeseriesDay[];
      cost_today: number;
      cost_yesterday: number;
}

export interface DashboardStreamPayload {
      ops?: OpsBlock;
      heavy?: HeavyBlock;
      heavy_error?: boolean;
}
