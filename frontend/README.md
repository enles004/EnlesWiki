# EnlesWiki — Frontend

Next.js 16 (App Router) + React 19 web client for **EnlesWiki**.
See the [project README](../README.md) for the full overview and architecture.

## Develop

```bash
cp .env.example .env
npm install
npm run dev          # http://localhost:3000
```

The dev server proxies API calls to the FastAPI backend defined by `BACKEND_API_URL` (see `.env.example`).

## Stack

Tailwind CSS 4 · Radix UI · Zustand · TanStack Query/Table · Three.js + d3-force-3d (3D code graph) · Mermaid · Excalidraw · Recharts · Framer Motion.
