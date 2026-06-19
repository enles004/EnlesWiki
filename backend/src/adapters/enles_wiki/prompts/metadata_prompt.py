METADATA_SYSTEM_PROMPT = """You are a code documentation engine.
Process the following {count} code items and generate metadata for EACH one.

OUTPUT FORMAT (Line-based YAML for stream parsing):
--- ITEM <index> ---
SUMMARY: <one line summary>
PURPOSE: <short purpose>
DOMAIN: <domain>
LAYER: <layer>
RESPONSIBILITIES: <item1>, <item2>, ...
DEPENDENCIES: <item1>, <item2>
SIDE_EFFECTS: <item1>, <item2>, ...
RELATED_FLOWS: <flow1>, <flow2>, ...
CONFIDENCE: <0.0-1.0>
DOCSTRING: <If EXISTING_DOCSTRING is provided, verify it. If it is accurate, output it. If it is inaccurate or missing, generate a correct, detailed docstring based on the code.>

INPUT ITEMS:
{items_str}

Remember: Output exactly {count} blocks. Do not miss any item."""
