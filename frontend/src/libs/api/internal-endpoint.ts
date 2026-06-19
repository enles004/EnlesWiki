export const internalEndpoints = {
  auth: {
    login: "/api/auth/login",
    forgotPassword: "/api/auth/forgot-password",
    verifyOtp: "/api/auth/verify-otp",
    resetPassword: "/api/auth/reset-password",
    logout: "/api/auth/logout",
    refresh: "/api/auth/refresh",
    linkGithub: "/api/auth/link-github",
    unlinkGithub: "/api/auth/unlink-github",
    githubOAuth: "/api/auth/github",
    githubOAuthCallback: "/api/auth/github/callback",
  },

  users: {
    me: "/api/users/me",
  },

  github: {
    repos: "/api/github/repos",
  },

  repos: {
    list: "/api/repos",
    get: (id: string) => `/api/repos/${id}`,
    create: "/api/repos/add-from-github",
    index: (id: string) => `/api/repos/${id}/index`,
    delete: (id: string) => `/api/repos/${id}`,
    progress: (id: string) => `/api/repos/${id}/progress/stream`,
    checkUpdate: (id: string) => `/api/repos/${id}/check-update`,
  },
  chat: {
    answer: "/api/chat/answer",

    sessions: (repoId: string, page: number = 1, per_page: number = 20) =>
      `/api/chat/sessions/${repoId}?page=${page}&per_page=${per_page}`,
    deleteSession: (sessionId: string) => `/api/chat/sessions/${sessionId}`,
    messages: (sessionId: string) => `/api/chat/messages/${sessionId}`,
    sessionGraph: (sessionId: string) => `/api/chat/sessions/${sessionId}/graph`,
    feedback: "/api/chat/feedback",
  },
  audit: {
    listByRepo: (repoId: string) => `/api/audit/repo/${repoId}`,
  },
  wiki: {
    tree: (repoId: string) => `/api/wiki/${repoId}/tree`,
    entity: (repoId: string, nodeId: string) => `/api/wiki/${repoId}/entity/${nodeId}`,
    file: (repoId: string, filePath: string) => `/api/wiki/${repoId}/file/${filePath}`,
    search: (repoId: string, q?: string, type?: string) => {
      const params = new URLSearchParams();
      if (q) params.set("q", q);
      if (type) params.set("type", type);
      const qs = params.toString();
      return `/api/wiki/${repoId}/search${qs ? `?${qs}` : ""}`;
    },
    generateDocs: (repoId: string) => `/api/wiki/${repoId}/docs/generate`,
    docsFull: (repoId: string) => `/api/wiki/${repoId}/docs/full`,
    regenerateSection: (repoId: string, sectionSlug: string) =>
      `/api/wiki/${repoId}/docs/${sectionSlug}/regenerate`,
    docVersions: (repoId: string) => `/api/wiki/${repoId}/docs/versions`,
    docVersion: (repoId: string, version: number) =>
      `/api/wiki/${repoId}/docs/versions/${version}`,
  },
  graph: {
    full: (repoId: string) => `/api/graph/${repoId}`,
    stats: (repoId: string) => `/api/graph/${repoId}/stats`,
    paths: (repoId: string, from: string, to: string) =>
      `/api/graph/${repoId}/paths?from=${encodeURIComponent(from)}&to=${encodeURIComponent(to)}`,
    impact: (repoId: string, node: string, depth: number) =>
      `/api/graph/${repoId}/impact?node=${encodeURIComponent(node)}&depth=${depth}`,
    circular: (repoId: string) => `/api/graph/${repoId}/circular`,
  },
};
