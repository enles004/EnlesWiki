import pytest
import sys
import os
import tempfile
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.services.local_file_scanner import LocalFileScanner


class TestLocalFileScannerScan:
    def setup_method(self):
        self.scanner = LocalFileScanner()
        self.tmpdir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _create_file(self, rel_path):
        full = os.path.join(self.tmpdir, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write("")

    def test_scan_python_files(self):
        self._create_file("main.py")
        self._create_file("utils.py")
        self._create_file("README.md")
        result = self.scanner.scan(self.tmpdir, ["python"])
        assert "main.py" in result
        assert "utils.py" in result
        assert "README.md" not in result

    def test_scan_all_languages(self):
        self._create_file("main.py")
        self._create_file("app.js")
        self._create_file("index.ts")
        self._create_file("App.java")
        self._create_file("main.go")
        self._create_file("Program.cs")
        self._create_file("main.rs")
        result = self.scanner.scan(self.tmpdir, [])
        exts = {os.path.splitext(f)[1] for f in result}
        assert ".py" in exts
        assert ".js" in exts
        assert ".ts" in exts

    def test_scan_ignores_hidden_dirs(self):
        self._create_file(".hidden/secret.py")
        self._create_file("src/main.py")
        result = self.scanner.scan(self.tmpdir, ["python"])
        assert len(result) == 1
        assert "src/main.py" in result

    def test_scan_ignores_common_dirs(self):
        self._create_file("node_modules/pkg/index.js")
        self._create_file("venv/lib/site.py")
        self._create_file("__pycache__/mod.py")
        self._create_file("dist/bundle.js")
        self._create_file("src/app.js")
        result = self.scanner.scan(self.tmpdir, ["javascript"])
        assert len(result) == 1

    def test_scan_java_files(self):
        self._create_file("src/Main.java")
        result = self.scanner.scan(self.tmpdir, ["java"])
        assert "src/Main.java" in result

    def test_scan_go_files(self):
        self._create_file("cmd/main.go")
        result = self.scanner.scan(self.tmpdir, ["go"])
        assert "cmd/main.go" in result

    def test_scan_csharp_files(self):
        self._create_file("src/Program.cs")
        result = self.scanner.scan(self.tmpdir, ["csharp"])
        assert "src/Program.cs" in result

    def test_scan_rust_files(self):
        self._create_file("src/main.rs")
        result = self.scanner.scan(self.tmpdir, ["rust"])
        assert "src/main.rs" in result


class TestLocalFileScannerScanMetadata:
    def setup_method(self):
        self.scanner = LocalFileScanner()
        self.tmpdir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _create_file(self, rel_path):
        full = os.path.join(self.tmpdir, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write("{}")

    def test_python_metadata(self):
        self._create_file("pyproject.toml")
        self._create_file("requirements.txt")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "pyproject.toml" in result
        assert "requirements.txt" in result

    def test_js_metadata(self):
        self._create_file("package.json")
        self._create_file("tsconfig.json")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "package.json" in result
        assert "tsconfig.json" in result

    def test_java_metadata(self):
        self._create_file("pom.xml")
        self._create_file("build.gradle")
        self._create_file("build.gradle.kts")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "pom.xml" in result
        assert "build.gradle" in result
        assert "build.gradle.kts" in result

    def test_go_metadata(self):
        self._create_file("go.mod")
        self._create_file("go.sum")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "go.mod" in result
        assert "go.sum" in result

    def test_rust_metadata(self):
        self._create_file("Cargo.toml")
        self._create_file("Cargo.lock")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "Cargo.toml" in result
        assert "Cargo.lock" in result

    def test_csharp_metadata(self):
        self._create_file("MyProject.csproj")
        self._create_file("MySolution.sln")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "MyProject.csproj" in result
        assert "MySolution.sln" in result

    def test_directory_build_props(self):
        self._create_file("Directory.Build.props")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert "Directory.Build.props" in result

    def test_nested_metadata(self):
        self._create_file("backend/pyproject.toml")
        self._create_file("frontend/package.json")
        self._create_file("service/go.mod")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert len(result) == 3

    def test_ignores_hidden_dirs(self):
        self._create_file(".git/config")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert len(result) == 0

    def test_ignores_node_modules(self):
        self._create_file("node_modules/pkg/package.json")
        self._create_file("package.json")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert len(result) == 1
        assert "package.json" in result

    def test_non_metadata_ignored(self):
        self._create_file("src/main.py")
        self._create_file("doc.txt")
        result = self.scanner.scan_metadata(self.tmpdir)
        assert len(result) == 0


class TestLocalFileScannerGetLanguage:
    def setup_method(self):
        self.scanner = LocalFileScanner()

    def test_python(self):
        assert self.scanner.get_language("main.py", "unknown") == "python"

    def test_javascript(self):
        assert self.scanner.get_language("app.js", "unknown") == "javascript"

    def test_typescript(self):
        assert self.scanner.get_language("index.ts", "unknown") == "typescript"

    def test_java(self):
        assert self.scanner.get_language("Main.java", "unknown") == "java"

    def test_go(self):
        assert self.scanner.get_language("main.go", "unknown") == "go"

    def test_csharp(self):
        assert self.scanner.get_language("Program.cs", "unknown") == "csharp"

    def test_rust(self):
        assert self.scanner.get_language("main.rs", "unknown") == "rust"

    def test_unknown_extension(self):
        assert self.scanner.get_language("data.xyz", "unknown") == "unknown"
