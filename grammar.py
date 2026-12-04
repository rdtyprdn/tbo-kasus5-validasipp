#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grammar.py — memuat dan memvalidasi CFG serta leksikon Kasus 5 (Validasi PP).

Modul ini adalah bagian Orang 1 (Gungde). Alia memakai objek Grammar
hasil load_grammar() sebagai masukan cnf_convert(); Adit memakai leksikon
dan tokenize() sebelum CYK.

Pemakaian singkat:
    from grammar import load_grammar, get_rules, get_lexicon, lookup, tokenize
    g = load_grammar()
    print(g.validate().ok)
    print(lookup("di"))
    print(tokenize("I meme di paon jani."))
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent
DEFAULT_CFG = ROOT / "grammar" / "cfg.json"
DEFAULT_LEXICON = ROOT / "grammar" / "lexicon.json"

# Tanda baca yang dilepas di ujung token. Tanda hubung pada
# "cerik-cerike" / "guru-gurune" tidak dilepas.
_PUNCT = ".,;:!?\"“”‘’'()[]{}"


@dataclass
class Rule:
    id: str
    lhs: str
    rhs: list[str]
    keterangan: str = ""
    sumber: list[str] = field(default_factory=list)

    def is_epsilon(self) -> bool:
        return len(self.rhs) == 0

    def __str__(self) -> str:
        rhs = "ε" if self.is_epsilon() else " ".join(self.rhs)
        return f"{self.id}: {self.lhs} → {rhs}"


@dataclass
class ValidationIssue:
    level: str  # "error" | "warning"
    code: str
    message: str


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)
    reachable: set[str] = field(default_factory=set)
    productive: set[str] = field(default_factory=set)
    unused_nonterminals: set[str] = field(default_factory=set)
    unproductive: set[str] = field(default_factory=set)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def add(self, level: str, code: str, message: str) -> None:
        self.issues.append(ValidationIssue(level, code, message))

    def summary(self) -> str:
        lines = [
            f"Status: {'LULUS' if self.ok else 'GAGAL'}",
            f"Error: {sum(1 for i in self.issues if i.level == 'error')}",
            f"Peringatan: {sum(1 for i in self.issues if i.level == 'warning')}",
            f"Terjangkau dari K: {len(self.reachable)} simbol",
            f"Produktif: {len(self.productive)} simbol",
        ]
        for i in self.issues:
            lines.append(f"  [{i.level.upper()}/{i.code}] {i.message}")
        return "\n".join(lines)


class Grammar:
    """CFG + leksikon yang sudah dimuat dan bisa divalidasi."""

    def __init__(self, cfg: dict[str, Any], lexicon: dict[str, Any]):
        self.cfg_raw = cfg
        self.lexicon_raw = lexicon
        self.start_symbol: str = cfg.get("start_symbol") or "K"
        self.rules: list[Rule] = [
            Rule(
                id=str(r["id"]),
                lhs=str(r["lhs"]),
                rhs=[str(x) for x in r["rhs"]],
                keterangan=str(r.get("keterangan") or ""),
                sumber=list(r.get("sumber") or []),
            )
            for r in cfg.get("rules") or []
        ]
        self.technical_categories: dict[str, str] = dict(
            cfg.get("technical_categories") or {}
        )
        self.preterminals: set[str] = set(cfg.get("preterminals") or [])
        self.nonterminals_fungsi: set[str] = set(cfg.get("nonterminals_fungsi") or [])
        self.nonterminals_frasa: set[str] = set(cfg.get("nonterminals_frasa") or [])

        self.entries: list[dict[str, Any]] = list(lexicon.get("entries") or [])
        # norm -> list of classes
        self._lookup: dict[str, list[str]] = {}
        self._lookup_ids: dict[str, list[str]] = {}
        for item in self.entries:
            word = str(item["word"])
            classes = list(item.get("classes") or [item.get("class")])
            classes = [c for c in classes if c]
            norm = _norm(word)
            self._lookup.setdefault(norm, [])
            self._lookup_ids.setdefault(norm, [])
            for c in classes:
                if c not in self._lookup[norm]:
                    self._lookup[norm].append(c)
            lid = str(item.get("id") or "")
            if lid and lid not in self._lookup_ids[norm]:
                self._lookup_ids[norm].append(lid)

        # multiword phrases, longest first
        self.multiword: list[list[str]] = []
        seen_mw: set[tuple[str, ...]] = set()
        for item in self.entries:
            word = str(item["word"]).strip()
            if " " not in word:
                continue
            parts = tuple(_norm(p) for p in word.split() if p)
            if len(parts) >= 2 and parts not in seen_mw:
                seen_mw.add(parts)
                self.multiword.append(list(parts))
        for raw in lexicon.get("multiword") or []:
            parts = tuple(_norm(p) for p in str(raw).split() if p)
            if len(parts) >= 2 and parts not in seen_mw:
                seen_mw.add(parts)
                self.multiword.append(list(parts))
        self.multiword.sort(key=lambda p: len(p), reverse=True)

        self._lhs_index: dict[str, list[Rule]] = defaultdict(list)
        for rule in self.rules:
            self._lhs_index[rule.lhs].append(rule)

    # -- API yang diminta -------------------------------------------------

    def get_rules(self) -> list[Rule]:
        return list(self.rules)

    def get_lexicon(self) -> dict[str, list[str]]:
        """Peta bentuk dinormalisasi → daftar kelas kata."""
        return {k: list(v) for k, v in self._lookup.items()}

    def lookup(self, token: str) -> list[str]:
        """Kembalikan kelas kata untuk satu token (sudah atau belum dinormalisasi)."""
        if token is None:
            return []
        raw = str(token).strip()
        if not raw:
            return []
        # cocokan apa adanya dulu, lalu casefold
        return list(self._lookup.get(_norm(raw), []))

    def lookup_ids(self, token: str) -> list[str]:
        return list(self._lookup_ids.get(_norm(token or ""), []))

    def tokenize(self, text: str) -> list[str]:
        """Tokenisasi resmi grammar ini.

        Langkah:
        1. rapikan spasi,
        2. lepaskan tanda * di awal (penanda anotasi kalimat negatif Adit),
        3. pecah berdasarkan spasi,
        4. lepaskan tanda baca di ujung tiap potongan (bukan tanda hubung di tengah),
        5. gabungkan frasa multi-kata dengan cocokan terpanjang kiri-ke-kanan
           (mis. 'Ida Peranda', 'i tuni', 'Pan Polos').

        Huruf besar/kecil token dipertahankan pada keluaran; lookup-nya
        yang tidak peka kapitalisasi.
        """
        if text is None:
            return []
        s = " ".join(str(text).strip().split())
        if s.startswith("*"):
            s = s[1:].lstrip()
        raw_parts: list[str] = []
        for part in s.split(" "):
            tok = part.strip().strip(_PUNCT)
            # kalau masih ada sisa tanda baca di kedua ujung setelah strip berulang
            tok = tok.strip(_PUNCT)
            if tok:
                raw_parts.append(tok)
        if not raw_parts:
            return []

        norms = [_norm(t) for t in raw_parts]
        out: list[str] = []
        i = 0
        n = len(raw_parts)
        while i < n:
            matched = False
            for phrase in self.multiword:
                L = len(phrase)
                if i + L <= n and norms[i : i + L] == phrase:
                    # pertahankan bentuk asli, gabung spasi
                    out.append(" ".join(raw_parts[i : i + L]))
                    i += L
                    matched = True
                    break
            if not matched:
                out.append(raw_parts[i])
                i += 1
        return out

    def validate(self) -> ValidationReport:
        """Periksa kelayakan CFG + leksikon (bukan kebenaran linguistik)."""
        report = ValidationReport()

        if not self.start_symbol:
            report.add("error", "START_MISSING", "Start symbol tidak diisi.")
            return report
        if self.start_symbol not in self._lhs_index:
            report.add(
                "error",
                "START_UNDEFINED",
                f"Start symbol {self.start_symbol} tidak muncul di ruas kiri aturan mana pun.",
            )

        if not self.rules:
            report.add("error", "NO_RULES", "Tidak ada aturan produksi.")

        ids = [r.id for r in self.rules]
        if len(ids) != len(set(ids)):
            dup = sorted({i for i in ids if ids.count(i) > 1})
            report.add("error", "DUP_ID", f"ID aturan duplikat: {dup}")

        # tidak ada epsilon
        for r in self.rules:
            if r.is_epsilon() or any(sym == "" or sym in {"ε", "epsilon", "eps"} for sym in r.rhs):
                report.add("error", "EPSILON", f"Aturan epsilon tidak diizinkan: {r}")

        # kumpulkan simbol
        lexical_classes = set()
        for classes in self._lookup.values():
            lexical_classes.update(classes)

        lhs_symbols = {r.lhs for r in self.rules}
        rhs_symbols: set[str] = set()
        for r in self.rules:
            rhs_symbols.update(r.rhs)

        defined = lhs_symbols | lexical_classes | self.preterminals
        # setiap simbol di RHS harus terdefinisi: ada produksi, atau kelas leksikon
        for r in self.rules:
            for sym in r.rhs:
                if _looks_like_terminal(sym):
                    report.add(
                        "error",
                        "RAW_TERMINAL",
                        f"Terminal mentah di aturan {r.id}: {sym!r}. "
                        "Terminal hanya boleh masuk lewat leksikon (kelas kata).",
                    )
                elif sym not in defined:
                    report.add(
                        "error",
                        "UNDEF_SYMBOL",
                        f"Simbol {sym!r} pada {r} tidak punya produksi dan tidak ada di leksikon.",
                    )

        # kelas leksikon yang tidak dikenal (peringatan jika tidak dipakai aturan)
        known_pre = self.preterminals | lhs_symbols
        for cls in sorted(lexical_classes):
            if cls not in known_pre and cls not in self.technical_categories:
                report.add(
                    "warning",
                    "LEX_CLASS",
                    f"Kelas leksikon {cls!r} tidak tercantum di preterminals/aturan. "
                    "Token berkelas ini tidak akan pernah dipakai produksi.",
                )

        # leksikon kosong?
        if not self._lookup:
            report.add("error", "NO_LEXICON", "Leksikon kosong.")

        # keterjangkauan dari start
        reachable = {self.start_symbol}
        changed = True
        while changed:
            changed = False
            for r in self.rules:
                if r.lhs in reachable:
                    for sym in r.rhs:
                        if sym not in reachable:
                            reachable.add(sym)
                            changed = True
        report.reachable = reachable

        all_nts = lhs_symbols | lexical_classes
        unused = (all_nts - reachable) - {self.start_symbol}
        report.unused_nonterminals = unused
        for sym in sorted(unused):
            report.add(
                "warning",
                "UNREACHABLE",
                f"Simbol {sym!r} tidak terjangkau dari {self.start_symbol}.",
            )

        # produktivitas: mulai dari kelas leksikon yang punya minimal satu kata
        productive = {cls for cls, _ in _classes_with_words(self._lookup)}
        # tambahkan juga preterminal yang tidak punya kata? tidak.
        changed = True
        while changed:
            changed = False
            for r in self.rules:
                if r.lhs in productive:
                    continue
                if r.rhs and all(sym in productive for sym in r.rhs):
                    productive.add(r.lhs)
                    changed = True
        report.productive = productive

        for lhs in sorted(lhs_symbols):
            if lhs not in productive:
                report.add(
                    "error" if lhs == self.start_symbol else "warning",
                    "UNPRODUCTIVE",
                    f"Nonterminal {lhs!r} tidak produktif (tidak bisa menurunkan string terminal).",
                )
        report.unproductive = {s for s in lhs_symbols if s not in productive}

        # Verb ada di leksikon untuk diagnostik kalimat negatif, tetapi
        # memang tidak terjangkau dari K — itu disengaja. Jangan menakut-nakuti
        # berlebihan: sudah masuk UNREACHABLE warning di atas jika Verb
        # tidak muncul di RHS. Kita turunkan jadi catatan jika itu satu-satunya
        # alasan.
        return report

    def pretty_print(self, file=None) -> None:
        file = file or sys.stdout
        print("=== CFG gabungan Kelompok 4, Kasus 5 (Validasi PP) ===", file=file)
        print(f"Start symbol: {self.start_symbol}", file=file)
        print(f"Jumlah aturan: {len(self.rules)}", file=file)
        print(f"Bentuk leksikon unik: {len(self._lookup)}", file=file)
        print(f"Entri leksikon (kata, kelas): {len(self.entries)}", file=file)
        print(file=file)
        print("-- Produksi --", file=file)
        current = None
        for r in self.rules:
            if r.lhs != current:
                current = r.lhs
            print(f"  {r}", file=file)
        print(file=file)
        print("-- Kategori teknis --", file=file)
        for k, v in self.technical_categories.items():
            print(f"  {k}: {v}", file=file)
        print(file=file)
        print("-- Leksikon per kelas --", file=file)
        by_cls: dict[str, list[str]] = defaultdict(list)
        for e in self.entries:
            by_cls[e["class"] if "class" in e else (e.get("classes") or ["?"])[0]].append(
                e["word"]
            )
        # entries in json don't have 'class' top-level only classes list
        by_cls.clear()
        for e in self.entries:
            cls = (e.get("classes") or [e.get("class") or "?"])[0]
            by_cls[str(cls)].append(str(e["word"]))
        for cls in sorted(by_cls):
            words = ", ".join(sorted(by_cls[cls], key=lambda w: w.casefold()))
            print(f"  {cls} ({len(by_cls[cls])}): {words}", file=file)

    def summary_dict(self) -> dict[str, Any]:
        report = self.validate()
        by_cls: dict[str, int] = defaultdict(int)
        for e in self.entries:
            cls = (e.get("classes") or [e.get("class") or "?"])[0]
            by_cls[str(cls)] += 1
        return {
            "start_symbol": self.start_symbol,
            "n_rules": len(self.rules),
            "n_lexicon_entries": len(self.entries),
            "n_lexicon_forms": len(self._lookup),
            "n_multiword": len(self.multiword),
            "lexicon_by_class": dict(sorted(by_cls.items())),
            "validation_ok": report.ok,
            "validation": report.summary(),
        }


def _norm(token: str) -> str:
    return (token or "").strip().casefold()


def _looks_like_terminal(sym: str) -> bool:
    s = sym.strip()
    if len(s) >= 2 and s[0] in {"'", '"'} and s[-1] == s[0]:
        return True
    return False


def _classes_with_words(lookup: dict[str, list[str]]) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for _word, classes in lookup.items():
        for c in classes:
            out.add((c, _word))
    return out


# -- modul-level helpers (memakai grammar bawaan yang di-cache) -----------

_DEFAULT: Grammar | None = None


def load_grammar(
    cfg_path: str | Path | None = None,
    lexicon_path: str | Path | None = None,
    set_default: bool = True,
) -> Grammar:
    cfg_file = Path(cfg_path) if cfg_path else DEFAULT_CFG
    lex_file = Path(lexicon_path) if lexicon_path else DEFAULT_LEXICON
    with cfg_file.open(encoding="utf-8") as f:
        cfg = json.load(f)
    with lex_file.open(encoding="utf-8") as f:
        lexicon = json.load(f)
    grammar = Grammar(cfg, lexicon)
    if set_default:
        global _DEFAULT
        _DEFAULT = grammar
    return grammar


def _g() -> Grammar:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = load_grammar()
    return _DEFAULT


def get_rules() -> list[Rule]:
    return _g().get_rules()


def get_lexicon() -> dict[str, list[str]]:
    return _g().get_lexicon()


def lookup(token: str) -> list[str]:
    return _g().lookup(token)


def tokenize(text: str) -> list[str]:
    return _g().tokenize(text)


def pretty_print(file=None) -> None:
    _g().pretty_print(file=file)


def validate() -> ValidationReport:
    return _g().validate()


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Muat dan validasi CFG + leksikon Kasus 5 (Validasi PP)."
    )
    parser.add_argument("--cfg", type=Path, default=None, help="Path cfg.json")
    parser.add_argument("--lexicon", type=Path, default=None, help="Path lexicon.json")
    parser.add_argument("--pretty", action="store_true", help="Cetak grammar lengkap")
    parser.add_argument("--lookup", metavar="TOKEN", help="Cari kelas kata sebuah token")
    parser.add_argument("--tokenize", metavar="TEKS", help="Uji tokenisasi sebuah kalimat")
    args = parser.parse_args(list(argv) if argv is not None else None)

    g = load_grammar(args.cfg, args.lexicon)
    report = g.validate()
    info = g.summary_dict()

    print("CFG + leksikon Kelompok 4 — Kasus 5 (Validasi PP)")
    print(f"  Start symbol     : {info['start_symbol']}")
    print(f"  Jumlah aturan    : {info['n_rules']}")
    print(f"  Entri leksikon   : {info['n_lexicon_entries']} (kata, kelas)")
    print(f"  Bentuk unik      : {info['n_lexicon_forms']}")
    print(f"  Frasa multi-kata : {info['n_multiword']}")
    print("  Per kelas        : " + ", ".join(f"{k}={v}" for k, v in info["lexicon_by_class"].items()))
    print()
    print(report.summary())

    if args.lookup is not None:
        print()
        print(f"lookup({args.lookup!r}) = {g.lookup(args.lookup)}")
        print(f"ids = {g.lookup_ids(args.lookup)}")
    if args.tokenize is not None:
        print()
        toks = g.tokenize(args.tokenize)
        print(f"tokenize({args.tokenize!r}) = {toks}")
        for t in toks:
            print(f"  {t!r} → {g.lookup(t)}")
    if args.pretty:
        print()
        g.pretty_print()

    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
