from abc import ABC, abstractmethod
from tree_sitter import Language, Parser


class TreeSitter(ABC):
    language: Language
    parser: Parser

    @abstractmethod
    async def get_document_symbols(self, file_path: str) -> list[dict]:
        pass

    @abstractmethod
    async def get_references(
        self, file_path: str, line: int, character: int
    ) -> list[dict]:
        pass
