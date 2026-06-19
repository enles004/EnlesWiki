export interface ProjectFingerprint {
    languages: Record<string, number>;
    frameworks: string[];
    primary_language: string;
    build_tools: Record<string, string> | null;
    package_managers: Record<string, string> | null;
    entry_points: string[];
}

export interface Repo {
    id: string;
    name: string;
    git_url: string;
    status: "not_indexed" | "pending" | "cloning" | "scanning" | "processing" | "indexing" | "wiki_generating" | "indexed" | "completed" | "failed";
    user_id: string;
    default_branch: string;
    created_at: string;
    updated_at: string;
    progress?: number;
    last_commit_hash?: string | null;
    fingerprint?: ProjectFingerprint | null;
}

export interface CheckRepoUpdateResponse {
    repo_id: string;
    current_hash: string | null;
    latest_hash: string;
    update_available: boolean;
}

export interface RepoState {
    selectedRepo: Repo | null;
    selectedRepoId: string | null;
    setSelectedRepo: (repo: Repo | null) => void;
};