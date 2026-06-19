from abc import ABC, abstractmethod

from src.domain.manifest import ManifestResult


class ManifestParser(ABC):
    filename: str = ""
    alternate_filenames: list[str] = []
    language: str = ""

    @abstractmethod
    def parse(self, content: str) -> ManifestResult:
        pass

    def can_parse(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1] if "/" in filename else filename
        if basename == self.filename:
            return True
        return basename in self.alternate_filenames
