import logging

from src.domain.semantic_metadata import SemanticMetadata
from src.adapters.enles_wiki.nlp.vietnamese import VietnameseNLP

logger = logging.getLogger(__name__)

_vn_nlp = VietnameseNLP()


def _infer_layer(symbol: dict) -> str:
    file_path = (symbol.get("file_path") or "").lower()
    path_parts = file_path.replace("\\", "/").split("/")

    layer_keywords = {
        "model": ["model", "entity", "schema", "domain"],
        "controller": ["controller", "route", "endpoint", "handler", "api"],
        "service": ["service", "use_case", "usecase", "application"],
        "infrastructure": ["adapter", "storage", "repository", "infra"],
        "test": ["test", "spec"],
    }

    for layer, keywords in layer_keywords.items():
        for part in path_parts:
            for kw in keywords:
                if kw in part:
                    return layer

    return "unknown"


def build_semantic_metadata(
    symbol: dict,
    rule_metadata: dict | None = None,
    llm_metadata: SemanticMetadata | None = None,
) -> SemanticMetadata:
    if llm_metadata and llm_metadata.confidence > 0.3:
        llm_metadata.search_text = _compute_search_text(llm_metadata.summary)
        return llm_metadata

    if rule_metadata:
        docstring = symbol.get("docstring", "")
        if docstring:
            summary = docstring.split("\n")[0].strip()[:200]
        else:
            name = symbol.get("name", "")
            summary = _name_to_summary(name)

        meta = SemanticMetadata(
            summary=summary,
            purpose=rule_metadata.get("file_type", ""),
            domain=rule_metadata.get("domain", "unknown"),
            layer=_infer_layer(symbol),
            responsibilities=rule_metadata.get("responsibilities", []),
            dependencies=(symbol.get("imports") or [])[:10],
            side_effects=rule_metadata.get("side_effects", []),
            related_flows=[],
            confidence=rule_metadata.get("confidence", 0.3),
        )
        meta.search_text = _compute_search_text(summary)
        return meta

    name = symbol.get("name", "")
    summary = _name_to_summary(name) if name else ""
    return SemanticMetadata(
        summary=summary,
        confidence=0.1,
        search_text=_compute_search_text(summary) if summary else "",
    )


def _compute_search_text(summary: str) -> str:
    if not summary:
        return ""
    if _vn_nlp.is_vietnamese(summary):
        return summary + " " + _vn_nlp.normalize(summary)
    return summary


def _name_to_summary(name: str) -> str:
    if not name:
        return ""
    words = []
    current = []
    for ch in name:
        if ch == "_":
            if current:
                words.append("".join(current))
                current = []
        elif ch.isupper() and current:
            words.append("".join(current))
            current = [ch.lower()]
        else:
            current.append(ch)
    if current:
        words.append("".join(current))
    return " ".join(w.capitalize() for w in words) if words else ""
