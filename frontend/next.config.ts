import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: false,
  reactCompiler: true,
  async rewrites() {
    return [
      {
        // Proxy all API calls to the backend EXCEPT the SSE progress stream.
        // The rewrite proxy buffers streaming responses, which breaks real-time
        // SSE — so any path containing "progress/stream" is excluded here and
        // handled by its dedicated streaming route handler instead.
        // Exclude OAuth + SSE routes so file-system route handlers take priority
        source: "/api/:path((?!.*(?:progress/stream|auth/github)).*)",
        destination: `${process.env.BACKEND_API_URL}/api/:path`,
      },
    ];
  },
};

export default nextConfig;
