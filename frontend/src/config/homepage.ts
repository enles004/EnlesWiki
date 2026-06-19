import {
  Code2,
  GitBranch,
  Search,
  MessageSquare,
  GitCommitHorizontal,
  Layers,
  LucideIcon,
} from "lucide-react";

export interface Feature {
  icon: LucideIcon;
  title: string;
  description: string;
  detail: string;
}

export interface Step {
  step: string;
  title: string;
  description: string;
}

export const HOMEPAGE_FEATURES: Feature[] = [
  {
    icon: Search,
    title: "Semantic Code Search",
    description:
      "Ask in plain language. Get precise code locations across your entire codebase.",
    detail:
      "Hybrid retrieval combining vector embeddings + graph traversal + BM25 keyword matching with RRF fusion.",
  },
  {
    icon: MessageSquare,
    title: "AI Code Chat",
    description:
      "Chat with your codebase. Get contextual answers with exact file references.",
    detail:
      "Multi-agent orchestration routes your questions to specialized agents for chat or deep analysis.",
  },
  {
    icon: Code2,
    title: "Multi-Language AST Parsing",
    description:
      "Deep structural understanding for Python, JS/TS, Java, Go, C#, and Rust.",
    detail:
      "Tree-sitter powered AST extraction builds a knowledge graph of classes, functions, imports, and call relationships.",
  },
  {
    icon: GitBranch,
    title: "Code Knowledge Graph",
    description:
      "Navigate dependencies, call chains, and class hierarchies visually.",
    detail:
      "Neo4j graph database stores every symbol relationship — traverse from any entry point to understand impact.",
  },
  {
    icon: GitCommitHorizontal,
    title: "Incremental Indexing",
    description:
      "Only re-index what changed. Symbol-level diffing keeps the graph fresh.",
    detail:
      "Automatic file-level diff detection with smart fallback and retry. No full re-index needed.",
  },
  {
    icon: Layers,
    title: "Smart Retrieval Pipeline",
    description:
      "RRF fusion + MMR diversification ensures you see the most relevant, diverse results.",
    detail:
      "Ensemble retriever merges semantic and keyword signals. MMR eliminates redundant results.",
  },
];

export const HOMEPAGE_STEPS: Step[] = [
  {
    step: "01",
    title: "Connect Repository",
    description:
      "Link a GitHub repo. Tree-sitter parses every file into a structured knowledge graph.",
  },
  {
    step: "02",
    title: "AI Builds Knowledge",
    description:
      "LLM generates summaries. Entity extractor maps relationships. Vector + graph indexes built automatically.",
  },
  {
    step: "03",
    title: "Ask Anything",
    description:
      "Search with natural language. Chat with code. Trace call chains. Understand in seconds, not hours.",
  },
];
