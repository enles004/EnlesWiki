import logging

from src.app.enles_wiki.services.manifest_parser_registry import ManifestParserRegistry
from src.app.enles_wiki.services.manifest_parser import ManifestParser
from src.domain.manifest import ManifestResult

logger = logging.getLogger(__name__)


class StandardManifestParserRegistry(ManifestParserRegistry):
    def __init__(self):
        self._parsers: list[ManifestParser] = []

    def register(self, parser: ManifestParser) -> None:
        self._parsers.append(parser)

    def parse_all(self, files: dict[str, str]) -> list[ManifestResult]:
        results = []
        for filename, content in files.items():
            parser = self.find_parser(filename)
            if parser:
                try:
                    results.append(parser.parse(content))
                except Exception as e:
                    logger.error(f"Failed to parse {filename}: {e}")
        return results

    def find_parser(self, filename: str) -> ManifestParser | None:
        for parser in self._parsers:
            if parser.can_parse(filename):
                return parser
        return None
