from abc import ABC, abstractmethod
from libs.result import Result, Error
from src.domain.models import IndexResult


class Indexer(ABC):
    # Subclasses declare the file extensions they can parse (e.g. {".py", ".pyi"}).
    # IndexerFactory aggregates these so the scanner never has to hardcode
    # language→extension mappings.
    EXTENSIONS: frozenset[str] = frozenset()

    @abstractmethod
    async def index(
        self, project_path: str, project_id: str, project_root: str = None
    ) -> Result[IndexResult, Error]:
        pass

    @abstractmethod
    async def extract_symbols(
        self, file_path: str, project_id: str, project_root: str = None
    ) -> Result[list[dict], Error]:
        pass

    @abstractmethod
    async def support_language(self, language: str) -> Result[bool, Error]:
        pass
