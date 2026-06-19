import os
import fnmatch
import logging
from src.app.services.file_scanner import FileScanner
from constants.ingestion import (
    LANGUAGE_EXTENSION_MAP,
    IGNORE_DIRECTORIES,
    EXTENSION_TO_LANGUAGE,
)

logger = logging.getLogger(__name__)


class LocalFileScanner(FileScanner):
    def scan(
        self,
        project_path: str,
        supported_languages: list[str] | None = None,
        extensions: frozenset[str] | set[str] | None = None,
    ) -> list[str]:
        """Walk *project_path* and return relative paths of indexable source files.

        Preferred call: pass *extensions* as a frozenset derived from
        IndexerFactory.get_all_extensions() — no language-name mapping needed.

        Legacy call: pass *supported_languages* (mapped via LANGUAGE_EXTENSION_MAP).
        If neither is given, every extension known to the indexers is used.
        """
        if extensions is not None:
            allowed_extensions = set(ext.lower() for ext in extensions)
        elif supported_languages:
            allowed_extensions = set()
            for lang in supported_languages:
                allowed_extensions.update(
                    LANGUAGE_EXTENSION_MAP.get(lang.lower(), [])
                )
        else:
            # Derive from all registered indexers so this list stays in sync
            # automatically when a new indexer is added.
            from src.adapters.enles_wiki.indexers.factory import IndexerFactory
            allowed_extensions = set(IndexerFactory.get_all_extensions())

        ignore_dirs = IGNORE_DIRECTORIES
        all_files = []

        for root, dirs, filenames in os.walk(project_path):
            dirs[:] = [
                d for d in dirs if not d.startswith(".") and d not in ignore_dirs
            ]

            for filename in filenames:
                _, ext = os.path.splitext(filename)
                if ext.lower() in allowed_extensions:
                    rel_path = os.path.relpath(
                        os.path.join(root, filename), project_path
                    )
                    all_files.append(rel_path)

        return all_files

    # --- Metadata / manifest detection ----------------------------------------
    # Layer 1: exact filenames (case-sensitive, basename only)
    _EXACT_METADATA_FILES = {
        # Python
        "pyproject.toml",
        "setup.py",
        "setup.cfg",
        "requirements.txt",
        "requirements.in",
        "Pipfile",
        "Pipfile.lock",
        "uv.lock",
        "poetry.lock",
        ".python-version",
        # JavaScript / TypeScript
        "package.json",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "bun.lock",
        "bun.lockb",
        "tsconfig.json",
        "tsconfig.base.json",
        "jsconfig.json",
        ".nvmrc",
        ".node-version",
        # Monorepo / build tooling
        "turbo.json",
        "nx.json",
        "lerna.json",
        "pnpm-workspace.yaml",
        "rush.json",
        # Java / JVM
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "settings.gradle",
        "settings.gradle.kts",
        "gradle.properties",
        "build.sbt",
        # Go
        "go.mod",
        "go.sum",
        "go.work",
        # Rust
        "Cargo.toml",
        "Cargo.lock",
        # .NET / C#
        "Directory.Build.props",
        "Directory.Packages.props",
        "global.json",
        "NuGet.Config",
        # Ruby
        "Gemfile",
        "Gemfile.lock",
        ".ruby-version",
        # PHP
        "composer.json",
        "composer.lock",
        # Dart / Flutter
        "pubspec.yaml",
        "pubspec.lock",
        # Elixir
        "mix.exs",
        "mix.lock",
        # C / C++
        "CMakeLists.txt",
        "conanfile.txt",
        "conanfile.py",
        "vcpkg.json",
        # Container / orchestration
        "Dockerfile",
        "Containerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        ".dockerignore",
        # Task runners / build scripts
        "Makefile",
        "makefile",
        "GNUmakefile",
        "Taskfile.yml",
        "Taskfile.yaml",
        "justfile",
        "Rakefile",
        "Gruntfile.js",
        "Gulpfile.js",
        # CI / CD (top-level config files)
        ".gitlab-ci.yml",
        "Jenkinsfile",
        ".travis.yml",
        "circle.yml",
        "azure-pipelines.yml",
        "bitbucket-pipelines.yml",
        "appveyor.yml",
        # Environment / secrets templates
        ".env.example",
        ".env.template",
        ".env.sample",
        # API specifications
        "openapi.yaml",
        "openapi.json",
        "swagger.yaml",
        "swagger.json",
        # Linters / formatters / type checkers
        ".flake8",
        ".mypy.ini",
        "mypy.ini",
        "pyrightconfig.json",
        ".eslintrc.json",
        ".eslintrc.js",
        ".eslintrc.yaml",
        "eslint.config.js",
        "eslint.config.ts",
        ".prettierrc",
        ".prettierrc.json",
        "prettier.config.js",
        ".stylelintrc.json",
        "ruff.toml",
        ".ruff.toml",
        # Documentation / readme
        "README.md",
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "CLAUDE.md",
        "AGENTS.md",
        "GEMINI.md",
    }

    # Layer 2: file extensions that always qualify as metadata
    _METADATA_EXTENSIONS = {
        ".csproj",
        ".fsproj",
        ".vbproj",
        ".sln",
        ".tf",        # Terraform
        ".tfvars",
    }

    # Layer 3: glob patterns matched against the relative path (not just basename)
    _METADATA_PATTERNS = [
        "requirements-*.txt",       # requirements-dev.txt, requirements-prod.txt …
        "requirements_*.txt",
        "docker-compose*.yml",
        "docker-compose*.yaml",
        "Dockerfile.*",             # Dockerfile.prod, Dockerfile.dev …
        ".github/workflows/*.yml",  # GitHub Actions
        ".github/workflows/*.yaml",
        ".circleci/*.yml",
        "k8s/*.yaml",               # Kubernetes manifests
        "kubernetes/*.yaml",
        "helm/*/Chart.yaml",
        "charts/*/Chart.yaml",
        "infra/*.tf",               # Terraform in an infra/ dir
        "terraform/*.tf",
        "*.env.example",
        "*.env.template",
    ]

    def scan_metadata(self, project_path: str) -> list[str]:
        """Walk the project and collect every file that qualifies as metadata.

        Three detection layers:
        1. Exact basename match against _EXACT_METADATA_FILES
        2. Extension match against _METADATA_EXTENSIONS
        3. Glob pattern match against the relative path (_METADATA_PATTERNS)
        """
        metadata_files = []
        ignore_dirs = IGNORE_DIRECTORIES

        for root, dirs, filenames in os.walk(project_path):
            dirs[:] = [
                d for d in dirs if not d.startswith(".") and d not in ignore_dirs
            ]

            for filename in filenames:
                rel_path = os.path.relpath(
                    os.path.join(root, filename), project_path
                )
                # Normalise to forward slashes for pattern matching
                rel_path_fwd = rel_path.replace(os.sep, "/")

                if self._is_metadata(filename, rel_path_fwd):
                    metadata_files.append(rel_path)

        return metadata_files

    def _is_metadata(self, filename: str, rel_path: str) -> bool:
        # Layer 1: exact name
        if filename in self._EXACT_METADATA_FILES:
            return True
        # Layer 2: extension
        ext = os.path.splitext(filename)[1].lower()
        if ext in self._METADATA_EXTENSIONS:
            return True
        # Layer 3: glob against full relative path
        for pattern in self._METADATA_PATTERNS:
            if fnmatch.fnmatch(rel_path, pattern):
                return True
        return False

    def get_language(self, file_path: str, default: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        return EXTENSION_TO_LANGUAGE.get(ext, default)
