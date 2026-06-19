from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class SecurityScanResult:
    is_safe: bool
    violations: List[Tuple[str, str]]
    redacted_content: str


class SecurityScanner(ABC):
    @abstractmethod
    def scan(self, content: str) -> SecurityScanResult:
        pass

    @abstractmethod
    def scan_prompt(self, prompt: str) -> SecurityScanResult:
        pass

    @abstractmethod
    def scan_response(self, response: str) -> SecurityScanResult:
        pass
