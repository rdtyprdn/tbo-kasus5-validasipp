"""Identifikasi fungsi sintaksis dan pola kalimat dari pohon parse."""


def _leaf_tokens(node):
    if "token" in node:
        return [node["token"]]
    result = []
    for child in node.get("children", []):
        result.extend(_leaf_tokens(child))
    return result


def _collect_role_nodes(node, role_map, found):
    label = node["label"]
    if label in role_map:
        found.append((node["span"], role_map[label], node))
    for child in node.get("children", []):
        _collect_role_nodes(child, role_map, found)


def identify_pattern(parse_tree, metadata=None, accepted=True):
    """Identifikasi pola dari label fungsi yang muncul pada parse tree.

    metadata contoh:
      {
        "function_labels": {"S": "S", "P": "P", "Ket": "Ket"},
        "predicate_categories": {"P": "PP"}
      }

    Fungsi ini tidak menebak fungsi berdasarkan jumlah token.
    """
    if not accepted:
        raise ValueError("Pola hanya diidentifikasi untuk kalimat yang diterima.")
    if parse_tree is None:
        raise ValueError("Parse tree tidak tersedia.")

    metadata = metadata or {}
    role_map = metadata.get(
        "function_labels",
        {"S": "S", "P": "P", "O": "O", "Pel": "Pel", "Ket": "Ket"},
    )
    predicate_categories = metadata.get("predicate_categories", {"P": "PP"})

    found = []
    _collect_role_nodes(parse_tree, role_map, found)

    # Pertahankan node fungsi terluar agar anak sintaktis tidak dihitung ganda.
    found.sort(key=lambda item: (item[0][0], item[0][1]))
    top_level = []
    for item in found:
        span, role, node = item
        contained = any(
            other_node is not node
            and other_span[0] <= span[0]
            and span[1] <= other_span[1]
            and other_span != span
            for other_span, _other_role, other_node in found
        )
        if not contained:
            top_level.append(item)

    top_level.sort(key=lambda item: (item[0][0], item[0][1]))

    functions = {}
    pattern = []
    for span, role, node in top_level:
        functions[role] = {
            "label": node["label"],
            "span": span,
            "text": " ".join(_leaf_tokens(node)),
        }
        pattern.append(role)

    predicate_category = None
    if "P" in functions:
        p_label = functions["P"]["label"]
        predicate_category = predicate_categories.get(p_label)

    return {
        "predicate_category": predicate_category,
        "pattern": pattern,
        "pattern_string": " - ".join(pattern),
        "functions": functions,
    }
