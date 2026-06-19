export type EntityType = "Class" | "Function" | "Method";

export interface EntitySummary {
  id: string;
  name: string;
  type: EntityType;
  file_path: string;
  start_line: number;
  end_line?: number;
  description?: string;
}

export interface SemanticMetadata {
  summary?: string;
  purpose: string;
  domain: string;
  layer: string;
  responsibilities: string[];
  dependencies: string[];
  side_effects: string[];
  related_flows: string[];
  confidence: number;
}

export interface EntityDetail {
  id: string;
  name: string;
  type: EntityType;
  file_path: string;
  start_line: number;
  end_line: number;
  source_code: string;
  description?: string;
  docstring?: string;
  parameters?: string[];
  return_type?: string;
  decorators?: string[];
  semantic_metadata?: SemanticMetadata;
  callers: EntitySummary[];
  callees: EntitySummary[];
  parent?: EntitySummary;
}

export interface FileTreeNode {
  path: string;
  type: "directory" | "file";
  children?: FileTreeNode[];
  entities?: EntitySummary[];
}

export interface FileTreeResponse {
  repo_id: string;
  repo_name: string;
  tree: FileTreeNode[];
}

export interface SearchResults {
  results: EntitySummary[];
}

export interface WikiState {
  selectedRepoId: string | null;
  fileTree: FileTreeNode[] | null;
  expandedPaths: Set<string>;
  selectedEntityId: string | null;
  setSelectedRepoId: (id: string | null) => void;
  setFileTree: (tree: FileTreeNode[] | null) => void;
  toggleExpandedPath: (path: string) => void;
  setSelectedEntityId: (id: string | null) => void;
  reset: () => void;
}

export interface WikiDocSectionTOC {
  id: string;
  title: string;
  slug: string;
  order: number;
  icon: string;
  source: string[];
  children: WikiDocSectionTOC[];
}

export interface WikiDocChildSection {
  slug: string;
  title: string;
  content_markdown: string;
}

export interface WikiDocSectionFull {
  slug: string;
  title: string;
  order: number;
  content_markdown: string;
  verified: boolean;
  faithfulness_score: number;
  external_sources: string[];
  children: WikiDocChildSection[];
}

export interface WikiDocsFullResponse {
  repo_id: string;
  repo_name: string;
  generated_at: string;
  toc: WikiDocSectionTOC[];
  sections: WikiDocSectionFull[];
}

export interface WikiVersionItem {
  version: number;
  generated_at: string;
  section_count: number;
}

export interface WikiVersionsResponse {
  versions: WikiVersionItem[];
}
