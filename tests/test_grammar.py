# -*- coding: utf-8 -*-
"""Unit test kecil untuk grammar.py (bukan uji CYK)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from grammar import Grammar, load_grammar, get_rules, get_lexicon, lookup, tokenize


def test_load_and_start_symbol():
    g = load_grammar()
    assert g.start_symbol == "K"
    assert any(r.lhs == "K" and r.rhs == ["S", "P"] for r in g.get_rules())
    assert any(r.lhs == "K" and r.rhs == ["S", "P", "Ket"] for r in g.get_rules())


def test_no_epsilon_and_unique_ids():
    g = load_grammar()
    ids = [r.id for r in g.get_rules()]
    assert ids
    assert len(ids) == len(set(ids))
    assert all(not r.is_epsilon() and r.rhs for r in g.get_rules())


def test_validate_passes():
    report = load_grammar().validate()
    assert report.ok, report.summary()
    # Verb ada di leksikon untuk diagnostik negatif, memang tidak terjangkau
    assert "Verb" in report.unused_nonterminals or any(
        i.code == "UNREACHABLE" and "Verb" in i.message for i in report.issues
    )


def test_lookup_core_tokens():
    g = load_grammar()
    assert "Prep" in g.lookup("di")
    assert "Prep" in g.lookup("DI")
    assert "Det" in g.lookup("I")
    assert "Det" in g.lookup("i")
    assert "Adv" in g.lookup("jani")
    assert "Pronoun" in g.lookup("Ida")
    assert "PropNoun" in g.lookup("Karangasem")
    assert g.lookup("xyzbukanekata") == []


def test_module_level_helpers():
    load_grammar()
    assert lookup("ka") == lookup("KA")
    assert "Prep" in lookup("ka")
    rules = get_rules()
    assert all(hasattr(r, "lhs") for r in rules)
    lex = get_lexicon()
    assert "di" in lex or "di".casefold() in lex


def test_tokenize_punctuation_and_asterisk():
    g = load_grammar()
    assert g.tokenize("I meme di paon.") == ["I", "meme", "di", "paon"]
    assert g.tokenize("*Ida ring pura ring.") == ["Ida", "ring", "pura", "ring"]
    assert tokenize("Umahe di abian.") == ["Umahe", "di", "abian"]


def test_tokenize_multiword():
    g = load_grammar()
    toks = g.tokenize("Ida Peranda ring gria.")
    assert toks[0] == "Ida Peranda"
    assert "PropNoun" in g.lookup(toks[0])
    toks = g.tokenize("Kedis cangake di punyan kayune i tuni.")
    assert toks[-1] == "i tuni"
    assert "Adv" in g.lookup("i tuni")


def test_terminals_only_via_lexicon():
    g = load_grammar()
    for r in g.get_rules():
        for sym in r.rhs:
            assert not (len(sym) >= 2 and sym[0] in {"'", '"'} and sym[-1] == sym[0])


def test_ket_has_pp_and_advp():
    rules = {(r.lhs, tuple(r.rhs)) for r in load_grammar().get_rules()}
    assert ("Ket", ("PP",)) in rules
    assert ("Ket", ("AdvP",)) in rules
    assert ("P", ("PP",)) in rules


def test_deictic_dem_is_not_article():
    g = load_grammar()
    assert "Det" in g.lookup("I")
    assert "Dem" not in g.lookup("I")
    assert "Dem" in g.lookup("ento")
    assert "Dem" in g.lookup("puniki")
    assert "Det" not in g.lookup("ento")
    rules = {(r.lhs, tuple(r.rhs)) for r in g.get_rules()}
    assert ("NP", ("NP", "Dem")) in rules
    assert ("NP", ("NP", "Det")) not in rules


def test_tokenize_name_with_article():
    g = load_grammar()
    toks = g.tokenize("Mbok I Putu ka Singaraja benjang.")
    assert toks[:2] == ["Mbok", "I Putu"]
    assert "PropNoun" in g.lookup("I Putu")
    # kekerabatan tetap Det + Noun, bukan satu PropNoun
    assert g.tokenize("I Bapa di umah.")[:2] == ["I", "Bapa"]
