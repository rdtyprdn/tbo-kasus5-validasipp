"""Algoritma CYK untuk objek CNFGrammar dari cnf.py.

Kontrak:
    accepted, chart, backpointers = cyk_parse(tokens, grammar_cnf)

Indeks span menggunakan indeks Python (0-based, inklusif).
"""
from collections import defaultdict


def _get_rules(grammar_cnf, kind):
    """Ambil daftar RuleCNF dari objek CNFGrammar atau dict sederhana."""
    if isinstance(grammar_cnf, dict):
        return grammar_cnf.get(f"{kind}_rules", [])
    return getattr(grammar_cnf, f"{kind}_rules", [])


def _rule_parts(rule):
    """Normalisasi RuleCNF/dict menjadi (lhs, rhs_tuple, source_ids)."""
    if isinstance(rule, dict):
        lhs = str(rule["lhs"])
        rhs = tuple(str(x) for x in rule.get("rhs", ()))
        source_ids = tuple(rule.get("source_ids", ()))
    else:
        lhs = str(rule.lhs)
        rhs = tuple(str(x) for x in rule.rhs)
        source_ids = tuple(getattr(rule, "source_ids", ()))
    return lhs, rhs, source_ids


def _start_symbol(grammar_cnf):
    if isinstance(grammar_cnf, dict):
        return grammar_cnf.get("start_symbol", "K")
    return getattr(grammar_cnf, "start_symbol", "K")


def cyk_parse(tokens, grammar_cnf):
    """Jalankan CYK.

    Returns:
        accepted: bool
        chart: list[list[set[str]]]
        backpointers: dict[(i,j,lhs), list[dict]]
    """
    tokens = list(tokens)
    n = len(tokens)
    if n == 0:
        return False, [], {}

    lexical_rules = [_rule_parts(r) for r in _get_rules(grammar_cnf, "lexical")]
    binary_rules = [_rule_parts(r) for r in _get_rules(grammar_cnf, "binary")]

    lexical_index = defaultdict(list)
    binary_index = defaultdict(list)

    for lhs, rhs, source_ids in lexical_rules:
        if len(rhs) != 1:
            raise ValueError(f"Produksi leksikal harus A -> a, ditemukan: {lhs} -> {rhs}")
        lexical_index[rhs[0]].append((lhs, source_ids))

    for lhs, rhs, source_ids in binary_rules:
        if len(rhs) != 2:
            raise ValueError(f"Produksi biner harus A -> B C, ditemukan: {lhs} -> {rhs}")
        binary_index[(rhs[0], rhs[1])].append((lhs, source_ids))

    chart = [[set() for _ in range(n)] for _ in range(n)]
    backpointers = defaultdict(list)

    # Tahap 1: inisialisasi diagonal dengan produksi leksikal.
    for i, token in enumerate(tokens):
        for lhs, source_ids in lexical_index.get(token, []):
            chart[i][i].add(lhs)
            backpointers[(i, i, lhs)].append({
                "type": "terminal",
                "rule": (lhs, token),
                "token": token,
                "source_ids": source_ids,
            })

    # Tahap 2: gabungkan span dari panjang 2 sampai n.
    for span_length in range(2, n + 1):
        for i in range(0, n - span_length + 1):
            j = i + span_length - 1

            for split in range(i, j):
                left_symbols = chart[i][split]
                right_symbols = chart[split + 1][j]

                for left_symbol in left_symbols:
                    for right_symbol in right_symbols:
                        for lhs, source_ids in binary_index.get(
                            (left_symbol, right_symbol), []
                        ):
                            chart[i][j].add(lhs)
                            bp = {
                                "type": "binary",
                                "rule": (lhs, left_symbol, right_symbol),
                                "split": split,
                                "left": left_symbol,
                                "right": right_symbol,
                                "source_ids": source_ids,
                            }
                            if bp not in backpointers[(i, j, lhs)]:
                                backpointers[(i, j, lhs)].append(bp)

    start = _start_symbol(grammar_cnf)
    accepted = start in chart[0][n - 1]
    return accepted, chart, dict(backpointers)


def get_diagnostics(tokens, chart, start_symbol="K"):
    """Pesan diagnostik sederhana untuk hasil CYK yang ditolak."""
    tokens = list(tokens)
    if not tokens:
        return "Input kosong tidak dapat diparse."

    if not chart:
        return "Tabel CYK tidak terbentuk."

    unknown = [
        tokens[i] for i in range(len(tokens))
        if not chart[i][i]
    ]
    if unknown:
        return "Token tidak dikenali oleh produksi leksikal: " + ", ".join(unknown)

    if start_symbol not in chart[0][len(tokens) - 1]:
        return (
            f"Simbol awal {start_symbol} tidak ditemukan pada full span "
            f"(0, {len(tokens) - 1})."
        )
    return "Kalimat diterima oleh grammar."
