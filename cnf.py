#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cnf.py — konversi CFG Kasus 5 ke Chomsky Normal Form (CNF).

Integrasi:
    from grammar import load_grammar
    from cnf import Cnf_convert, audit_cnf

    grammar = load_grammar()
    cnf = Cnf_convert(grammar)
    report = audit_cnf(cnf)

Representasi keluaran:
- binary_rules: produksi A -> B C
- lexical_rules: produksi A -> token (terminal dari leksikon)
- rules: gabungan kedua jenis produksi dalam bentuk objek RuleCNF

Konversi menghilangkan unit production, membuang simbol yang tidak terjangkau
  dari simbol awal, lalu membinarisasi RHS yang panjangnya lebih dari dua.
Tidak ada epsilon-production pada CFG sumber, sehingga tidak diperlukan tahap
penghapusan epsilon.
"""
from __future__ import annotations

from collections import defaultdict, deque
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True)
class RuleCNF:
    lhs: str
    rhs: tuple[str, ...]
    source_ids: tuple[str, ...] = ()
    kind: str = "binary"  # binary | lexical

    def __str__(self) -> str:
        return f"{self.lhs} → {' '.join(self.rhs)}"


@dataclass
class CNFGrammar:
    start_symbol: str
    binary_rules: list[RuleCNF] = field(default_factory=list)
    lexical_rules: list[RuleCNF] = field(default_factory=list)
    removed_unreachable: set[str] = field(default_factory=set)
    removed_unit_count: int = 0
    source_rule_count: int = 0
    introduced_symbols: list[str] = field(default_factory=list)
    lexicon: dict[str, list[str]] = field(default_factory=dict)

    @property
    def rules(self) -> list[RuleCNF]:
        return self.binary_rules + self.lexical_rules

    def productions_for(self, lhs: str) -> list[RuleCNF]:
        return [r for r in self.rules if r.lhs == lhs]

    def summary(self) -> str:
        return (
            f"Start symbol: {self.start_symbol}\n"
            f"Produksi biner (A → B C): {len(self.binary_rules)}\n"
            f"Produksi leksikal (A → a): {len(self.lexical_rules)}\n"
            f"Total produksi CNF: {len(self.rules)}\n"
            f"Unit production dihilangkan: {self.removed_unit_count}\n"
            f"Simbol tak terjangkau dihapus: {', '.join(sorted(self.removed_unreachable)) or '-'}"
        )


@dataclass
class CNFAudit:
    ok: bool
    binary_count: int
    lexical_count: int
    violations: list[str] = field(default_factory=list)

    def summary(self) -> str:
        status = "LULUS" if self.ok else "GAGAL"
        lines = [f"Audit CNF: {status}",
                 f"Produksi biner: {self.binary_count}",
                 f"Produksi leksikal: {self.lexical_count}",
                 f"Pelanggaran: {len(self.violations)}"]
        lines.extend(f"- {v}" for v in self.violations)
        return "\n".join(lines)


def _rule_parts(rule: Any) -> tuple[str, tuple[str, ...], str]:
    return str(rule.lhs), tuple(str(x) for x in rule.rhs), str(getattr(rule, "id", ""))


def _reachable(start: str, rules: list[tuple[str, tuple[str, ...], tuple[str, ...]]]) -> set[str]:
    by_lhs: dict[str, list[tuple[str, ...]]] = defaultdict(list)
    for lhs, rhs, _ids in rules:
        by_lhs[lhs].append(rhs)
    seen = {start}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for rhs in by_lhs.get(current, []):
            for sym in rhs:
                if sym in by_lhs and sym not in seen:
                    seen.add(sym)
                    queue.append(sym)
    return seen


def Cnf_convert(grammar: Any) -> CNFGrammar:
    """Ubah objek Grammar dari grammar.py menjadi representasi CNF.

    Unit production dikenali sebagai A -> B ketika B merupakan nonterminal
    atau kategori preterminal. Kategori preterminal kemudian diekspansi menjadi
    produksi leksikal A -> token berdasarkan leksikon sumber.
    """
    source = [_rule_parts(r) for r in grammar.get_rules()]
    start = str(getattr(grammar, "start_symbol", "K"))
    lexicon = grammar.get_lexicon()
    preterminals = set(getattr(grammar, "preterminals", set()))
    lhs_symbols = {lhs for lhs, _rhs, _rid in source}
    unit_symbols = lhs_symbols | preterminals

    # Pisahkan unit production A -> B dari produksi non-unit.
    unit: dict[str, set[str]] = defaultdict(set)
    nonunit: list[tuple[str, tuple[str, ...], tuple[str, ...]]] = []
    unit_count = 0
    for lhs, rhs, rid in source:
        if len(rhs) == 1 and rhs[0] in unit_symbols:
            unit[lhs].add(rhs[0])
            unit_count += 1
        else:
            nonunit.append((lhs, rhs, (rid,) if rid else ()))

    # Unit closure: A mewarisi produksi non-unit dan terminal dari semua B
    # yang dapat dicapai melalui satu atau lebih unit production.
    expanded: list[tuple[str, tuple[str, ...], tuple[str, ...]]] = []
    lexical_pairs: set[tuple[str, str]] = set()
    for lhs in sorted(lhs_symbols):
        closure = {lhs}
        stack = [lhs]
        while stack:
            node = stack.pop()
            for nxt in unit.get(node, ()):
                if nxt not in closure:
                    closure.add(nxt)
                    stack.append(nxt)
        for target in closure:
            for rhs_lhs, rhs, ids in nonunit:
                if rhs_lhs == target:
                    expanded.append((lhs, rhs, ids))
            if target in preterminals:
                for word, classes in lexicon.items():
                    if target in classes:
                        lexical_pairs.add((lhs, word))

    # Deduplicate productions while merging provenance IDs.
    merged: dict[tuple[str, tuple[str, ...]], set[str]] = defaultdict(set)
    for lhs, rhs, ids in expanded:
        merged[(lhs, rhs)].update(ids)
    expanded = [(lhs, rhs, tuple(sorted(ids))) for (lhs, rhs), ids in merged.items()]

    # Tentukan simbol yang terjangkau dari K, termasuk kategori leksikal.
    reachable = {start}
    changed = True
    while changed:
        changed = False
        for lhs, rhs, _ids in expanded:
            if lhs in reachable:
                for sym in rhs:
                    if sym in unit_symbols and sym not in reachable:
                        reachable.add(sym)
                        changed = True
    removed = (lhs_symbols | preterminals) - reachable
    expanded = [(lhs, rhs, ids) for lhs, rhs, ids in expanded if lhs in reachable]
    lexical_pairs = {(lhs, word) for lhs, word in lexical_pairs if lhs in reachable}

    # Binarisasi RHS panjang; nama X dibuat stabil dan bebas benturan.
    used_symbols = set(lhs_symbols) | preterminals | {s for _l, rhs, _ids in expanded for s in rhs}
    next_id = 1
    introduced: list[str] = []
    binary: list[RuleCNF] = []
    for lhs, rhs, ids in expanded:
        if len(rhs) < 2:
            continue
        if len(rhs) == 2:
            binary.append(RuleCNF(lhs, rhs, ids, "binary"))
            continue
        current_lhs = lhs
        for i in range(len(rhs) - 2):
            while f"X{next_id}" in used_symbols:
                next_id += 1
            helper = f"X{next_id}"
            next_id += 1
            used_symbols.add(helper)
            introduced.append(helper)
            binary.append(RuleCNF(current_lhs, (rhs[i], helper), ids, "binary"))
            current_lhs = helper
        binary.append(RuleCNF(current_lhs, tuple(rhs[-2:]), ids, "binary"))

    lexical = [RuleCNF(lhs, (word,), (), "lexical")
               for lhs, word in sorted(lexical_pairs)]

    # Deduplicate biner setelah ekspansi unit.
    bmap: dict[tuple[str, tuple[str, ...]], set[str]] = defaultdict(set)
    for r in binary:
        bmap[(r.lhs, r.rhs)].update(r.source_ids)
    binary = [RuleCNF(lhs, rhs, tuple(sorted(ids)), "binary")
              for (lhs, rhs), ids in sorted(bmap.items())]

    return CNFGrammar(start, binary, lexical, removed, unit_count,
                      len(source), introduced, lexicon)


# Alias snake_case untuk kemudahan pemanggilan.
cnf_convert = Cnf_convert


def audit_cnf(cnf: CNFGrammar) -> CNFAudit:
    """Periksa bahwa semua produksi memenuhi bentuk CNF A→BC atau A→a."""
    violations: list[str] = []
    for r in cnf.binary_rules:
        if len(r.rhs) != 2:
            violations.append(f"Produksi biner tidak memiliki dua simbol RHS: {r}")
        if any(not isinstance(s, str) or not s for s in r.rhs):
            violations.append(f"Simbol kosong/tidak valid pada: {r}")
    for r in cnf.lexical_rules:
        if len(r.rhs) != 1:
            violations.append(f"Produksi leksikal tidak memiliki satu terminal: {r}")
        if r.kind != "lexical":
            violations.append(f"Jenis produksi leksikal salah: {r}")
    if any(len(r.rhs) == 1 for r in cnf.binary_rules):
        violations.append("Masih ditemukan unit production.")
    return CNFAudit(not violations, len(cnf.binary_rules), len(cnf.lexical_rules), violations)


def export_cnf_json(cnf: CNFGrammar, path: str | Path) -> None:
    """Simpan grammar CNF ke JSON agar mudah dibaca modul CYK."""
    payload = {
        "start_symbol": cnf.start_symbol,
        "binary_rules": [
            {"lhs": r.lhs, "rhs": list(r.rhs), "source_ids": list(r.source_ids)}
            for r in cnf.binary_rules
        ],
        "lexical_rules": [
            {"lhs": r.lhs, "terminal": r.rhs[0]}
            for r in cnf.lexical_rules
        ],
        "summary": {
            "binary_count": len(cnf.binary_rules),
            "lexical_count": len(cnf.lexical_rules),
            "total_count": len(cnf.rules),
            "removed_unit_count": cnf.removed_unit_count,
            "removed_unreachable": sorted(cnf.removed_unreachable),
            "introduced_symbols": cnf.introduced_symbols,
        },
    }
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def print_cnf(cnf: CNFGrammar, *, include_lexical: bool = True) -> None:
    print(f"Start symbol: {cnf.start_symbol}")
    print("\n-- Produksi biner --")
    for rule in cnf.binary_rules:
        print(rule)
    if include_lexical:
        print("\n-- Produksi leksikal --")
        for rule in cnf.lexical_rules:
            print(rule)
    print("\n-- Ringkasan --")
    print(cnf.summary())


if __name__ == "__main__":
    from grammar import load_grammar
    g = load_grammar()
    result = Cnf_convert(g)
    print_cnf(result, include_lexical=False)
    print("\n" + audit_cnf(result).summary())
    export_cnf_json(result, Path(__file__).resolve().parent / "grammar" / "cnf_output.json")
    print("\nJSON CNF disimpan ke grammar/cnf_output.json")
