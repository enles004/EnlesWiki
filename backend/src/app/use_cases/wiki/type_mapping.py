TREE_SITTER_TO_DOMAIN = {
    "class_definition": "Class",
    "class_declaration": "Class",
    "function_definition": "Function",
    "function_declaration": "Function",
    "method_definition": "Method",
    "arrow_function": "Function",
}


def normalize_type(tree_sitter_type: str, chunk_type: str = "") -> str:
    if tree_sitter_type in TREE_SITTER_TO_DOMAIN:
        return TREE_SITTER_TO_DOMAIN[tree_sitter_type]
    if chunk_type:
        return chunk_type.capitalize()
    return tree_sitter_type
