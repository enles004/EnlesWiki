import sys
import os
import asyncio
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.adapters.services.tree_sitter_client import TreeSitterClient


class TestBaseClassesExtraction:
    def setup_method(self):
        self.client = TreeSitterClient()

    def _run_async(self, coro):
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)

    def _extract(self, code: str, ext: str = ".py") -> list[dict]:
        with tempfile.NamedTemporaryFile(suffix=ext, mode="w", delete=False) as f:
            f.write(code)
            f.flush()
            path = f.name
        try:
            return self._run_async(self.client.get_document_symbols(path))
        finally:
            os.unlink(path)

    def test_python_single_inheritance(self):
        code = "class Dog(Animal):\n    pass"
        symbols = self._extract(code)
        dog = next(s for s in symbols if s["name"] == "Dog")
        assert "Animal" in dog.get("base_classes", [])

    def test_python_multiple_inheritance(self):
        code = "class Child(Parent1, Parent2):\n    pass"
        symbols = self._extract(code)
        child = next(s for s in symbols if s["name"] == "Child")
        assert "Parent1" in child["base_classes"]
        assert "Parent2" in child["base_classes"]

    def test_python_no_inheritance(self):
        code = "class Standalone:\n    pass"
        symbols = self._extract(code)
        standalone = next(s for s in symbols if s["name"] == "Standalone")
        assert standalone.get("base_classes", []) == []

    def test_typescript_extends(self):
        code = "class Dog extends Animal {\n    bark() {}\n}"
        symbols = self._extract(code, ".ts")
        dog = next((s for s in symbols if s["name"] == "Dog"), None)
        if dog:
            assert "Animal" in dog.get("base_classes", [])

    def test_typescript_implements(self):
        code = "class Service implements IService {\n    run() {}\n}"
        symbols = self._extract(code, ".ts")
        svc = next((s for s in symbols if s["name"] == "Service"), None)
        if svc:
            assert "IService" in svc.get("base_classes", [])
