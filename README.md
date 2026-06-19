<div align="center">

# 🧠 EnlesWiki

### An AI-powered Code Intelligence Platform — chat with any repository, auto-generate living documentation, and explore your codebase as an interactive 3D knowledge graph.

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white">
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white">
</p>
<p>
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-multi--agent-1C3C3C">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-app%20data-4169E1?logo=postgresql&logoColor=white">
  <img alt="MongoDB" src="https://img.shields.io/badge/MongoDB-documents-47A248?logo=mongodb&logoColor=white">
  <img alt="Neo4j" src="https://img.shields.io/badge/Neo4j-graph-4581C3?logo=neo4j&logoColor=white">
  <img alt="Qdrant" src="https://img.shields.io/badge/Qdrant-vectors-DC244C">
  <img alt="Redis" src="https://img.shields.io/badge/Redis-Celery-DC382D?logo=redis&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green">
</p>

</div>

---

> **TL;DR** — Point EnlesWiki at a Git repository. It clones the code, parses **7 languages** with Tree-sitter, extracts entities into a **Neo4j knowledge graph**, embeds them into **Qdrant**, and then lets you **chat** with the codebase through a team of cooperating **LLM agents** that retrieve, fact-check, draw diagrams, and write versioned wiki documentation — all observable through a production-grade **admin dashboard** with cost tracking and live ingestion telemetry.

> 🇻🇳 *Tóm tắt tiếng Việt nằm ở [cuối trang](#-tóm-tắt-tiếng-việt).*

---

## 📑 Table of Contents

- [Why this project](#-why-this-project)
- [Highlights](#-highlights)
- [System Architecture](#-system-architecture)
- [The Multi-Agent Team](#-the-multi-agent-team)
- [RAG & Retrieval Pipeline](#-rag--retrieval-pipeline)
- [Feature Tour](#-feature-tour)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Engineering Notes](#-engineering-notes-what-this-project-demonstrates)
- [Tóm tắt tiếng Việt](#-tóm-tắt-tiếng-việt)

---

## 💡 Why this project

Reading an unfamiliar codebase is slow. Documentation goes stale the moment it's written. EnlesWiki treats **the source code itself as the source of truth**: it continuously ingests a repository, understands its structure, and turns that understanding into three complementary experiences — **conversational Q&A**, **auto-generated wiki docs**, and an **explorable dependency graph** — so an engineer can onboard onto a project in minutes instead of days.

This is a full, end-to-end system: a streaming AI backend, a multi-database persistence layer, an async ingestion pipeline, and a rich React front end — built to be observed and operated, not just demoed.

---

## ✨ Highlights

| Pillar | What it shows |
|---|---|
| 🏛️ **System Architecture** | Clean layered backend (API → use-cases → adapters → storage), a `Result[T, E]` monad for explicit error handling, dependency injection, and **four purpose-fit databases** working together — async end-to-end. |
| 🤖 **AI / Multi-agent** | A **LangGraph** orchestration of specialized agents (retriever, graph analyst, fact-checker, diagram illustrator, doc writer…), **hybrid RAG** (BM25 + vectors with RRF fusion & MMR re-ranking), and an LLM-driven query planner. |
| 🎨 **Full-stack & UI/UX** | **Next.js 16 / React 19** app with a real-time streaming chat (SSE), an interactive **3D code graph** (Three.js + d3-force-3d), Mermaid/Excalidraw diagrams, and a polished admin console. |
| 📊 **Operations & Quality** | Per-model **LLM cost & token tracking**, live ingestion job telemetry, audit logging, a feedback + correction loop, and **RAGAS**-based answer evaluation. |

---

## 🏗 System Architecture

EnlesWiki follows a layered, ports-and-adapters style architecture. Each data store is chosen for what it is best at: **PostgreSQL** for transactional app data, **MongoDB** for flexible documents (chats, wiki versions), **Neo4j** for relationship traversal, and **Qdrant** for semantic search.

```mermaid
flowchart TD
    subgraph FE["🎨 Frontend — Next.js 16 / React 19"]
        UI["Chat · Wiki · 3D Graph · Admin Dashboard"]
    end

    subgraph API["⚙️ Backend — FastAPI (async)"]
        R["REST + SSE Streaming Endpoints"]
        UC["Use-Case Layer"]
        AD["Adapters / Repositories"]
    end

    subgraph AI["🤖 AI Layer — LangGraph"]
        ORCH["Agent Orchestrator (Faris)"]
        TEAM["Specialist Agents · RAG · Query Planner"]
    end

    subgraph WORK["🛠 Ingestion — Celery Workers"]
        TS["Tree-sitter parsing · 7 languages"]
        EX["Entity extraction · embeddings · BM25 index"]
    end

    subgraph DATA["🗄 Persistence"]
        PG[("PostgreSQL\napp data")]
        MG[("MongoDB\nchats · wiki")]
        NEO[("Neo4j\nknowledge graph")]
        QD[("Qdrant\nvectors")]
        RD[("Redis\nbroker · cache")]
    end

    UI -->|API proxy| R
    R --> UC --> AD
    UC --> ORCH --> TEAM
    AD --> PG & MG & NEO & QD
    TEAM --> NEO & QD & MG
    R -.SSE progress.-> UI
    WORK --> TS --> EX
    EX --> NEO & QD & MG
    RD --- WORK
    AD --- RD
```

**Ingestion lifecycle:** a repository moves through an explicit state machine —
`not_indexed → pending → cloning → scanning → processing → indexing → indexed → completed`
— with progress streamed live to the UI over Server-Sent Events.

---

## 🤖 The Multi-Agent Team

Answering a question about code is not a single LLM call. EnlesWiki decomposes it across a **team of specialized agents** orchestrated with LangGraph, each with a focused role and its own tools. A leader agent plans the work and delegates to specialists, then results are synthesized, fact-checked, and cited.

```mermaid
flowchart LR
    Q["User question"] --> F{{"Faris — Leader / Planner"}}
    F --> Z["Zed — Retriever\n(hybrid RAG)"]
    F --> G["Gnar — Graph Analyst\n(Neo4j traversal)"]
    F --> ZO["Zoe — External Search\n(web)"]
    Z & G & ZO --> SH["Shen — Fact Checker"]
    SH --> SE["Sett — Code Reviewer"]
    SE --> H["Hwei — Diagram Illustrator\n(Mermaid)"]
    H --> T["Tris — Doc Enricher"]
    T --> A["Cited answer + diagrams"]
```

| Agent | Role |
|---|---|
| 🧭 **Faris** | Team leader — plans the retrieval strategy and orchestrates the specialists. |
| 🔎 **Zed** | Retriever — runs hybrid (BM25 + semantic) search over the indexed code. |
| 🕸️ **Gnar** | Graph analyst — traverses the Neo4j dependency graph (impact analysis, call paths, cycles). |
| 🌐 **Zoe** | External search — augments internal knowledge with web sources when needed. |
| ✅ **Shen** | Fact checker — verifies claims against retrieved evidence to reduce hallucination. |
| 🧑‍⚖️ **Sett** | Code reviewer — reasons about the actual code semantics. |
| 🎨 **Hwei** | Diagram illustrator — generates Mermaid / Excalidraw diagrams (with a sanitizer). |
| 📝 **Tris** | Doc enricher — improves and contextualizes generated documentation. |
| 📚 **WikiDocLeader + DocWriter** | Plan and write the multi-section, versioned wiki documents. |

---

## 🔬 RAG & Retrieval Pipeline

The retrieval layer is deliberately more than "embed → top-k". It combines sparse and dense signals and refines them iteratively:

- **Hybrid retrieval** — **BM25** (sparse, lexical) + **vector** (dense, semantic) search.
- **RRF fusion** — Reciprocal Rank Fusion merges the two ranked lists.
- **MMR re-ranking** — Maximal Marginal Relevance trades off relevance vs. diversity.
- **LLM query planning** — an agent decides *how* to retrieve before retrieving.
- **Iterative refinement** — context windows are managed and queries refined across turns.
- **Citations** — every answer maps back to its source entities.
- **Evaluation** — answers are scored with **RAGAS** (groundedness, relevance, faithfulness), feeding a feedback + correction loop.

---

## 🧭 Feature Tour

<table>
<tr><td width="50%" valign="top">

**💬 Conversational code Q&A**
- Streaming answers (SSE), multiple sessions per repo
- Context-aware, grounded in retrieval + graph
- Per-session dependency graph view

**📖 Auto-generated Wiki**
- Documentation synthesized from source
- Multi-version snapshots stored in MongoDB
- Tree browser + full-text entity search

</td><td width="50%" valign="top">

**🌐 Interactive Code Graph**
- 3D force-directed visualization (Three.js)
- Impact analysis, dependency paths, cycle detection

**🛡 Admin Console**
- Users / roles, repository administration
- **LLM cost & usage** analytics (per model / user / time)
- Live ingestion job monitoring + audit logs

</td></tr>
</table>

---

## 🧰 Tech Stack

**Backend**
- **FastAPI** (async) · **SQLModel / SQLAlchemy 2** · **Pydantic**
- **Celery** + **Redis** — prioritized async ingestion queues (high / normal / low)
- **Alembic** migrations · **GitPython** · **JWT** + **bcrypt** auth + GitHub OAuth
- **Tree-sitter** indexers for **Python, JS/TS, Go, Rust, Java, C#**

**AI / ML**
- **LangChain** + **LangGraph** multi-agent orchestration
- **OpenAI / DeepSeek / Google Generative AI** providers (profile-based)
- **Neo4j agent memory** for entity & relationship extraction
- **RAGAS** evaluation · `text-embedding-3-small` embeddings

**Data**
- **PostgreSQL** (app data) · **MongoDB** (documents) · **Neo4j** (graph) · **Qdrant** (vectors) · **Redis** (broker/cache)

**Frontend**
- **Next.js 16** (App Router) · **React 19** · **TypeScript**
- **Tailwind CSS 4** · **Radix UI** · **Zustand** · **TanStack Query / Table**
- **Three.js** + **d3-force-3d** + **react-force-graph-3d** (3D graph)
- **Mermaid** · **Excalidraw** · **Recharts** · **Framer Motion**

---

## 📁 Project Structure

```text
EnlesWiki/
├── backend/                       # FastAPI service
│   ├── main.py                    # ASGI entry point (uvicorn)
│   ├── worker.py                  # Celery worker entry point
│   ├── config.py · env.example.yaml
│   ├── alembic.ini · migration/   # DB migrations
│   └── src/
│       ├── api/routes/            # auth · chat · wiki · graph · repo · admin · …
│       ├── domain/                # SQL/Mongo/graph domain models
│       ├── app/                   # use-cases + services
│       └── adapters/
│           ├── repositories/      # data access (SQL + Mongo)
│           ├── storage/           # DB connections
│           └── enles_wiki/
│               ├── agents/team/   # Faris · Zed · Gnar · Shen · Sett · Hwei · Tris · Zoe
│               ├── retrieval/     # hybrid retriever · fusion · re-ranking
│               ├── indexers/      # per-language Tree-sitter indexers
│               └── services/      # graph traversal · planning · MCP clients
└── frontend/                      # Next.js app
    └── src/
        ├── app/                   # (auth) · (code-base) · admin · api routes
        ├── components/            # atomic design (atoms · molecules · organisms)
        ├── lib/graph-3d/          # 3D graph rendering
        ├── stores/ · hooks/ · services/ · types/ · schemas/
```

---

## 🚀 Getting Started

> **Prerequisites:** Python 3.10+, Node.js 20+, and running instances of PostgreSQL, MongoDB, Neo4j, Qdrant, and Redis. The recommended Python toolchain is [`uv`](https://github.com/astral-sh/uv) (an `uv.lock` is provided).

### 1. Backend

```bash
cd backend

# create your local config from the template, then fill in your secrets
cp env.example.yaml env.yaml

# install dependencies (uv recommended — uv.lock is committed)
uv sync                       # or: pip install -e .

# apply database migrations
alembic upgrade head

# run the API (http://localhost:8000)
python main.py

# in another shell — start the ingestion worker
python worker.py
```

### 2. Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev                   # http://localhost:3000
```

Open **http://localhost:3000**, connect a GitHub repository, and watch it get ingested in real time.

> 🔐 **Security note:** `backend/env.yaml` and all `.env` files are git-ignored. Never commit real credentials — use the provided `*.example` templates.

---

## 🧠 Engineering Notes (what this project demonstrates)

- **Polyglot persistence done with intent** — four databases, each used where it genuinely wins, rather than forcing one store to do everything.
- **Async everywhere** — non-blocking FastAPI endpoints, async DB drivers (`asyncpg`, `motor`), SSE streaming, and a Celery pipeline that keeps ingestion off the request path.
- **Agentic AI, not a single prompt** — orchestration, tool use, fact-checking, and citation built as a maintainable system with a `Result`-based error model.
- **Built to be operated** — cost tracking, audit logs, live telemetry, and an evaluation/feedback loop, because a real AI product has to be observable and improvable.
- **End-to-end ownership** — from Tree-sitter parsing of source code all the way to a 3D React visualization of the result.

---

## 🇻🇳 Tóm tắt tiếng Việt

**EnlesWiki** là một **nền tảng Code Intelligence dùng AI**: trỏ vào một repository bất kỳ, hệ thống sẽ tự động clone, **phân tích cú pháp 7 ngôn ngữ** bằng Tree-sitter, trích xuất thực thể vào **đồ thị tri thức Neo4j**, nhúng vector vào **Qdrant**, sau đó cho phép bạn **trò chuyện** với codebase thông qua một **đội ngũ agent LLM** phối hợp (truy hồi, kiểm chứng, vẽ sơ đồ, viết tài liệu) — tất cả được giám sát qua một **admin dashboard** cấp production với theo dõi chi phí và telemetry ingestion thời gian thực.

**Điểm nổi bật:**
- 🏛️ **Kiến trúc** — backend phân lớp sạch (API → use-case → adapter → storage), `Result` monad cho xử lý lỗi tường minh, **4 database** chuyên biệt, async toàn bộ.
- 🤖 **AI/Multi-agent** — điều phối **LangGraph** với các agent chuyên trách, **RAG hybrid** (BM25 + vector, RRF fusion, MMR re-rank) và bộ lập kế hoạch truy vấn bằng LLM.
- 🎨 **Full-stack** — **Next.js 16 / React 19**, chat streaming (SSE), **đồ thị code 3D** (Three.js), sơ đồ Mermaid/Excalidraw, admin console hoàn chỉnh.
- 📊 **Vận hành & chất lượng** — theo dõi **chi phí & token LLM** theo từng model, giám sát job ingestion, audit log, vòng phản hồi/chỉnh sửa và đánh giá câu trả lời bằng **RAGAS**.

**Chạy thử:** xem mục [Getting Started](#-getting-started). Sao chép `env.example.yaml → env.yaml`, điền secret của bạn (file thật đã được git-ignore).

---

<div align="center">

*Built with curiosity — by [enles004](https://github.com/enles004).*

</div>
