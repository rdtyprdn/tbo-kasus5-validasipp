"""Rekonstruksi dan render pohon parse dari backpointer CYK."""


def reconstruct_tree(
    backpointers,
    start_symbol,
    span,
    tokens,
    choice=None,
    metadata=None,
):
    """Bangun satu pohon parse dari backpointer.

    choice opsional: dict {(i,j,symbol): alternative_index}.
    metadata opsional: {"introduced_symbols": ["X1", ...]}.
    """
    choice = choice or {}
    tokens = list(tokens)

    def build(i, j, symbol):
        key = (i, j, symbol)
        alternatives = backpointers.get(key, [])
        if not alternatives:
            raise ValueError(f"Backpointer tidak ditemukan untuk {key}")

        selected = choice.get(key, 0)
        if selected < 0 or selected >= len(alternatives):
            raise IndexError(f"Pilihan backpointer tidak valid untuk {key}")

        bp = alternatives[selected]
        if bp["type"] == "terminal":
            return {
                "label": symbol,
                "span": (i, j),
                "token": tokens[i],
                "children": [],
            }

        split = bp["split"]
        left = build(i, split, bp["left"])
        right = build(split + 1, j, bp["right"])
        return {
            "label": symbol,
            "span": (i, j),
            "children": [left, right],
        }

    tree = build(span[0], span[1], start_symbol)

    introduced = set((metadata or {}).get("introduced_symbols", []))
    if introduced:
        tree = remove_introduced_nodes(tree, introduced)
    return tree


def remove_introduced_nodes(node, introduced_symbols):
    """Ratakan node bantu CNF (mis. X1) tanpa menghapus anaknya."""
    children = []
    for child in node.get("children", []):
        cleaned = remove_introduced_nodes(child, introduced_symbols)
        if cleaned["label"] in introduced_symbols:
            children.extend(cleaned.get("children", []))
        else:
            children.append(cleaned)

    result = dict(node)
    result["children"] = children
    return result


def render_tree(parse_tree):
    """Kembalikan pohon parse dalam bentuk teks ASCII."""
    lines = []

    def walk(node, prefix="", is_last=True, is_root=False):
        connector = "" if is_root else ("└── " if is_last else "├── ")
        suffix = ""
        if "token" in node:
            suffix = f" : {node['token']}"
        suffix += f" [{node['span'][0] + 1},{node['span'][1] + 1}]"
        lines.append(prefix + connector + node["label"] + suffix)

        children = node.get("children", [])
        next_prefix = prefix if is_root else prefix + ("    " if is_last else "│   ")
        for index, child in enumerate(children):
            walk(
                child,
                next_prefix,
                index == len(children) - 1,
                False,
            )

    walk(parse_tree, is_root=True)
    return "\n".join(lines)
