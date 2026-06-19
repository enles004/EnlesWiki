# LANGUAGE_EXTENSION_MAP is used ONLY for project-fingerprint language detection
# (ProjectDetector._detect_languages_from_extensions).  It is NOT the source of
# truth for which files the indexers can parse — that comes from
# IndexerFactory.get_all_extensions() / Indexer.EXTENSIONS.
LANGUAGE_EXTENSION_MAP = {
    "python": [".py", ".pyi"],
    "javascript": [".js", ".jsx", ".mjs", ".cjs"],
    "typescript": [".ts", ".tsx", ".mts", ".cts"],
    "java": [".java"],
    "go": [".go"],
    "csharp": [".cs"],
    "rust": [".rs"],
}

IGNORE_DIRECTORIES = {
    # Dependency installs
    "node_modules",
    "vendor",
    "bower_components",
    "site-packages",
    # Python virtualenvs
    "venv",
    ".venv",
    "env",
    ".env",
    # Build outputs
    "dist",
    "build",
    "out",
    "output",
    ".output",
    "target",
    "_build",
    # Framework caches / build dirs
    ".next",
    ".nuxt",
    ".turbo",
    ".vercel",
    ".svelte-kit",
    ".astro",
    "__pycache__",
    # Test / lint caches
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "htmlcov",
    ".nx",
    "storybook-static",
    # VCS / IDE
    ".git",
    ".hg",
    ".idea",
    ".vscode",
    # Misc
    "coverage",
    "tmp",
    "temp",
}

ALLOWED_VECTOR_METADATA_FIELDS = {
    "project_id",
    "type",
    "chunk_type",
    "file_path",
    "start_line",
    "end_line",
    "name",
    "chunk_index",
    "is_chunk",
    "imports",
    "semantic_metadata",
    "description",
    "calls",
    "parent_context",
    "decorators",
    "content",
    "file_summary",
}

CONTENT_MAX_LENGTH = 3000

EXTENSION_TO_LANGUAGE = {
    ext: lang
    for lang, extensions in LANGUAGE_EXTENSION_MAP.items()
    for ext in extensions
}
