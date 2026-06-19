import re
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ExtractedMetadata:
    file_path: str
    file_type: str
    domain: str
    responsibilities: list[str]
    side_effects: list[str]
    confidence: float


FILE_TYPE_PATTERNS = {
    "MODEL": [
        r"models?\.py",
        r"schema\.py",
        r"entity\.py",
        r"entities\.py",
        r"schema",
        r"entity",
    ],
    "CONTROLLER": [
        r"controller\.py",
        r"handler\.py",
        r"route\.py",
        r"routes\.py",
        r"endpoint\.py",
        r"views?\.py",
    ],
    "SERVICE": [
        r"service\.py",
        r"use_case\.py",
        r"usecase\.py",
        r"business",
    ],
    "CONFIG": [
        r"config\.py",
        r"settings\.py",
        r"\.env",
        r"settings",
    ],
    "TEST": [
        r"test_.*\.py",
        r"_test\.py",
        r"tests?\.py",
        r"spec_.*\.py",
    ],
    "MIDDLEWARE": [
        r"middleware\.py",
    ],
    "UTILITY": [
        r"utils?\.py",
        r"helper\.py",
        r"helpers?\.py",
    ],
}

DOMAIN_PATTERNS = {
    "auth": [
        r"auth",
        r"login",
        r"signin",
        r"signout",
        r"logout",
        r"password",
        r"jwt",
        r"oauth",
        r"token",
        r"session",
    ],
    "user": [
        r"user",
        r"account",
        r"profile",
        r"person",
    ],
    "payment": [
        r"payment",
        r"stripe",
        r"paypal",
        r"invoice",
        r"billing",
    ],
    "email": [
        r"email",
        r"mail",
        r"smtp",
    ],
    "file": [
        r"file",
        r"upload",
        r"download",
        r"storage",
    ],
    "api": [
        r"api",
        r"rest",
        r"graphql",
    ],
    "database": [
        r"db",
        r"database",
        r"postgres",
        r"mysql",
        r"mongo",
        r"redis",
    ],
}

SIDE_EFFECTS = {
    "print",
    "log",
    "debug",
    "info",
    "warning",
    "error",
    "write",
    "send",
    "email",
    "http",
    "request",
    "delete",
    "drop",
    "remove",
}

CRUD_PATTERNS = {
    "create": ["create", "add", "new", "insert", "post"],
    "read": ["get", "fetch", "retrieve", "find", "query", "select", "list"],
    "update": ["update", "edit", "modify", "put", "patch"],
    "delete": ["delete", "remove", "drop", "destroy"],
}


class MetadataRules:
    """Rule-based metadata extraction - no LLM needed"""

    def __init__(self, confidence_threshold: float = 0.6):
        self._threshold = confidence_threshold

    def extract(self, symbol: dict) -> ExtractedMetadata:
        """Extract metadata using rules"""

        file_path = symbol.get("file_path", "")
        content = symbol.get("content", "")

        file_type = self._classify_file_type(file_path)

        domain = self._classify_domain(symbol)

        responsibilities = self._extract_responsibilities(symbol)

        side_effects = self._extract_side_effects(content)

        confidence = self._calculate_confidence(symbol)

        return ExtractedMetadata(
            file_path=file_path,
            file_type=file_type,
            domain=domain,
            responsibilities=responsibilities,
            side_effects=side_effects,
            confidence=confidence,
        )

    def _classify_file_type(self, file_path: str) -> str:
        """Classify file type using patterns"""
        filename = file_path.split("/")[-1].lower()

        for ftype, patterns in FILE_TYPE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, filename):
                    return ftype

        return "CODE"

    def _classify_domain(self, symbol: dict) -> str:
        """Classify domain from symbol info"""
        file_path = symbol.get("file_path", "").lower()
        name = symbol.get("name", "").lower()
        imports = symbol.get("imports", [])

        all_text = f"{file_path} {name} " + " ".join(imports)

        for domain, keywords in DOMAIN_PATTERNS.items():
            for kw in keywords:
                if kw in all_text:
                    return domain

        return "general"

    def _extract_responsibilities(self, symbol: dict) -> list[str]:
        """Extract responsibilities from symbol"""
        responsibilities = []

        name = symbol.get("name", "").lower()

        for crud, keywords in CRUD_PATTERNS.items():
            for kw in keywords:
                if kw in name:
                    responsibilities.append(crud)

        if symbol.get("decorators"):
            responsibilities.extend(symbol.get("decorators"))

        if symbol.get("parent_context"):
            responsibilities.append(f"method of {symbol.get('parent_context')}")

        return responsibilities[:5]

    def _extract_side_effects(self, content: str) -> list[str]:
        """Detect side effects in code"""
        effects = []

        content_lower = content.lower()

        for effect in SIDE_EFFECTS:
            if effect in content_lower:
                effects.append(effect)

        return list(set(effects))[:5]

    def _calculate_confidence(self, symbol: dict) -> float:
        """Calculate confidence score (0-1)"""
        score = 0.3

        if symbol.get("docstring"):
            score += 0.3
        if symbol.get("decorators"):
            score += 0.1
        if symbol.get("parameters"):
            score += 0.1
        if symbol.get("return_type"):
            score += 0.1

        content = symbol.get("content", "")
        if len(content) < 500:
            score += 0.1

        async_keywords = {"async", "await"}
        if any(kw in content.lower() for kw in async_keywords):
            score -= 0.1

        try_keywords = {"try", "except"}
        if any(kw in content.lower() for kw in try_keywords):
            score -= 0.1

        return min(max(score, 0.0), 1.0)

    def needs_llm(self, symbol: dict, always_llm_for: list[str] = None) -> bool:
        """Determine if symbol needs LLM processing"""
        confidence = self._calculate_confidence(symbol)

        if confidence >= self._threshold:
            return False

        name = symbol.get("name", "").lower()
        if always_llm_for:
            for kw in always_llm_for:
                if kw in name:
                    return True

        return True


def create_metadata_rules(confidence_threshold: float = 0.6) -> MetadataRules:
    """Factory function"""
    return MetadataRules(confidence_threshold=confidence_threshold)
