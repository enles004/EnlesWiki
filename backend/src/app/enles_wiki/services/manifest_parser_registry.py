from abc import ABC, abstractmethod

from src.domain.manifest import ManifestResult


class ManifestParserRegistry(ABC):
    @abstractmethod
    def register(self, parser) -> None:
        pass

    @abstractmethod
    def parse_all(self, files: dict[str, str]) -> list[ManifestResult]:
        pass
