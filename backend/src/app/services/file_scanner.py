from abc import ABC, abstractmethod


class FileScanner(ABC):
    @abstractmethod
    def scan(self, project_path: str, supported_languages: list[str]) -> list[str]:
        """
        Scan a directory for files matching the supported languages.
        Returns relative paths.
        """
        pass

    @abstractmethod
    def get_language(self, file_path: str, default: str) -> str:
        """
        Determine the programming language of a file based on its extension.
        """
        pass
