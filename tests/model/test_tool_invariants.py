"""Model and property tests for universal invariants across tools/*.py.

Tests algebraic, permutation, boundary, and negative-control invariants over
generated inputs without depending on any example corpus.
"""

from __future__ import annotations

import copy
import importlib.util
import itertools
import re
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools import check_contracts as CC
from tools import check_golden as CG
from tools import check_rules as CR
from tools import corpus as C
from tools import emit_lean as EL
from tools import validate_corpus as VC

FIXTURE = Path(C.ROOT) / "tests" / "fixture"


def test_corpus_index_positions_triples_faults_and_ident() -> None:
    assert C.ident("A-1.2/foo") == "A_1_2_foo"
    assert C.corpus_path("my-corpus").endswith(str(Path("src-data") / "my-corpus" / "corpus.json"))

    corpus = {
        "documents": [{"id": "D1"}, {"id": "D2"}, {"id": "D1"}],
        "catalog": ["D2", "EXT1", "EXT2", "EXT1"],
    }
    idx = C.index_of(corpus)
    assert idx == ["D1", "D2", "EXT1", "EXT2"]
    assert C.positions(["a", "b", "a", "c"]) == {"a": 0, "b": 1, "c": 3}

    doc = {
        "id": "D1",
        "title": "T",
        "sections": [
            {"ctx": "body", "label": "1", "text": "", "subdivisions": []},
            {"ctx": "sch1", "label": "1", "text": "", "subdivisions": []},
            {"ctx": "body", "label": "2", "text": "", "subdivisions": []},
        ],
        "definitions": ["alpha", "beta", "alpha"],
        "references": [
            {"kind": "internal", "site": "body:1", "target": "2"},
            {"kind": "internal", "site": "body:1", "target": "99"},
            {"kind": "external", "site": "body:2", "target": "EXT1"},
            {"kind": "external", "site": "body:2", "target": "MISSING"},
            {"kind": "definition", "site": "body:2", "target": "alpha"},
            {"kind": "definition", "site": "body:2", "target": "gamma"},
        ],
    }
    tr = C.triples(doc, idx)
    assert tr["internal"] == [("body:1", "2", 2), ("body:1", "99", 3)]
    assert tr["external"] == [("body:2", "EXT1", 2), ("body:2", "MISSING", 4)]
    assert tr["definition"] == [("body:2", "alpha", 0), ("body:2", "gamma", 3)]

    fl = C.faults(doc, idx)
    assert fl == {
        "internal": [("body:1", "99")],
        "external": [("body:2", "MISSING")],
        "definition": [("body:2", "gamma")],
    }

    assert C.duplicate_sections(doc) == []
    dup_doc = {
        "sections": [
            {"ctx": "sch1", "label": "2"},
            {"ctx": "body", "label": "1"},
            {"ctx": "sch1", "label": "2"},
            {"ctx": "body", "label": "1"},
            {"ctx": "sch1", "label": "2"},
            {"ctx": "body", "label": "2"},
        ]
    }
    assert C.duplicate_sections(dup_doc) == [("body", "1"), ("sch1", "2")]


def test_emit_lean_escaping_chunking_and_fault_boundaries(tmp_path: Path) -> None:
    assert EL.lean_str('a\\b"c\nd\re') == '"a\\\\b\\"c d e"'
    assert EL.str_list(["x", "y"]) == '["x", "y"]'
    assert EL.pair_list([("s1", "t1"), ("s2", "t2")]) == '[("s1", "t1"), ("s2", "t2")]'
    assert EL.triple_list([("s1", "t1", 0), ("s2", "t2", 1)]) == '[("s1", "t1", 0), ("s2", "t2", 1)]'
    assert EL.chunk_faults([("s1", "ok", 0), ("s2", "wrong", 0), ("s3", "oob", 2)], ["ok", "other"]) == [
        ("s2", "wrong"),
        ("s3", "oob"),
    ]

    lines_inline: list[str] = []
    assert EL.chunked("xs", "List String", ["a"] * EL.CHUNK, EL.str_list, lines_inline).startswith("[")
    assert lines_inline == []

    lines_split: list[str] = []
    expr = EL.chunked("xs", "List String", ["a"] * (EL.CHUNK + 1), EL.str_list, lines_split)
    assert expr == "xs_0 ++ xs_1"
    assert len(lines_split) == 2
    assert lines_split[0].startswith("def xs_0 : List String := ")
    assert lines_split[1] == 'def xs_1 : List String := ["a"]'

    fit_lines: list[str] = []
    fit_secs = [
        {"ctx": "body", "label": "1", "subdivisions": [f"p:{i}" for i in range(999)]},
        {"ctx": "body", "label": "2", "subdivisions": [f"p:{i}" for i in range(999)]},
    ]
    fit_expr = EL.section_chunks("doc_F", fit_secs, fit_lines)
    assert fit_lines == []
    assert fit_expr.startswith('[{ ctx := "body", label := "1"')
    assert '}, { ctx := "body", label := "2"' in fit_expr

    two_lines: list[str] = []
    two_secs = [
        {"ctx": "body", "label": "1", "subdivisions": [f"p:{i}" for i in range(999)]},
        {"ctx": "body", "label": "2", "subdivisions": [f"p:{i}" for i in range(1000)]},
    ]
    assert EL.section_chunks("doc_2", two_secs, two_lines) == "doc_2_sections_0 ++ doc_2_sections_1"
    assert len(two_lines) == 2

    sec_lines: list[str] = []
    big_secs = [
        {"ctx": "body", "label": "1", "subdivisions": [f"p:{i}" for i in range(999)]},
        {"ctx": "body", "label": "2", "subdivisions": [f"p:{i}" for i in range(1000)]},
        {"ctx": "body", "label": "3", "subdivisions": [f"p:{i}" for i in range(998)]},
        {"ctx": "body", "label": "4", "subdivisions": [f"p:{i}" for i in range(999)]},
    ]
    sec_expr = EL.section_chunks("doc_X", big_secs, sec_lines)
    assert sec_expr == "doc_X_sections_0 ++ doc_X_sections_1 ++ doc_X_sections_2"
    assert len(sec_lines) == 3
    assert sec_lines[0].startswith("def doc_X_sections_0 : List Section := [")
    assert '}, { ctx := "body", label := "3"' in sec_lines[1]
    assert sec_lines[2].startswith("def doc_X_sections_2 : List Section := [")

    assert EL.section_chunks("doc_E", [], []) == "[]"

    many_internal = [
        {"kind": "internal", "site": "body:1", "target": "MISSING" if i in (0, EL.CHUNK, 2 * EL.CHUNK) else "1"}
        for i in range(2 * EL.CHUNK + 1)
    ]
    many_external = [{"kind": "external", "site": "body:1", "target": "BIG-1"} for _ in range(EL.CHUNK + 1)]
    many_defrefs = [{"kind": "definition", "site": "body:1", "target": "d0"} for _ in range(EL.CHUNK + 1)]
    many_defs = [f"d{i}" for i in range(EL.CHUNK + 1)]
    doc = {
        "id": "BIG-1",
        "title": "Big",
        "sections": [
            {"ctx": "body", "label": "1", "text": "t", "subdivisions": [f"p:{i}" for i in range(999)]},
            {"ctx": "body", "label": "2", "text": "t", "subdivisions": [f"p:{i}" for i in range(1000)]},
        ],
        "definitions": many_defs,
        "references": many_internal + many_external + many_defrefs,
    }
    out_lean = tmp_path / "Doc_BIG_1.lean"
    faults = EL.emit_document("Big", doc, ["BIG-1"], out_lean)
    text = out_lean.read_text(encoding="utf-8")
    assert len(faults["internal"]) == 3
    assert "def doc_BIG_1_sections_0 : List Section := " in text
    assert "def doc_BIG_1_sections_1 : List Section := " in text
    assert "def doc_BIG_1_defs_0 : List String := " in text
    assert "def doc_BIG_1_internalRefs_0 : List (String × String × Nat) := " in text
    assert "def doc_BIG_1_externalRefs_0 : List (String × String × Nat) := " in text
    assert "def doc_BIG_1_defRefs_0 : List (String × String × Nat) := " in text
    assert 'theorem doc_BIG_1_internal_0 : resolveFaults (labels doc_BIG_1) doc_BIG_1_internalRefs_0 = [("body:1", "MISSING")] := by decide' in text
    assert 'theorem doc_BIG_1_internal_1 : resolveFaults (labels doc_BIG_1) doc_BIG_1_internalRefs_1 = [("body:1", "MISSING")] := by decide' in text
    assert 'theorem doc_BIG_1_internal_2 : resolveFaults (labels doc_BIG_1) doc_BIG_1_internalRefs_2 = [("body:1", "MISSING")] := by decide' in text
    assert "  simp only [resolveFaults_append, doc_BIG_1_internal_0, doc_BIG_1_internal_1, doc_BIG_1_internal_2, List.cons_append, List.nil_append]" in text
    assert "theorem doc_BIG_1_external_0 : resolveFaults index doc_BIG_1_externalRefs_0 = [] := by decide" in text
    assert "theorem doc_BIG_1_defrefs_0 : resolveFaults doc_BIG_1.defs doc_BIG_1_defRefs_0 = [] := by decide" in text
    assert "theorem doc_BIG_1_defrefs_1 : resolveFaults doc_BIG_1.defs doc_BIG_1_defRefs_1 = [] := by decide" in text

    exact_doc = {
        "id": "EX-1",
        "title": "Exact",
        "sections": [{"ctx": "body", "label": "1", "text": "t", "subdivisions": []}],
        "definitions": [],
        "references": [{"kind": "internal", "site": "body:1", "target": "1"} for _ in range(EL.CHUNK)],
    }
    ex_lean = tmp_path / "Doc_EX_1.lean"
    EL.emit_document("Exact", exact_doc, ["EX-1"], ex_lean)
    assert "theorem doc_EX_1_internal : internalFaults doc_EX_1 = [] := by decide" in ex_lean.read_text(encoding="utf-8")

    big_index = [f"D-{i}" for i in range(EL.CHUNK + 1)]
    idx_txt = EL.index_text({"id": "big", "name": "Big"}, big_index)
    assert "def index_0 : List String := " in idx_txt
    assert f'def index_1 : List String := ["D-{EL.CHUNK}"]' in idx_txt
    assert "def index : List String := index_0 ++ index_1" in idx_txt


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0", (0, 1)),
        ("-0", (0, 1)),
        ("12", (12, 1)),
        ("-12", (-12, 1)),
        ("0.5", (5, 10)),
        ("-0.5", (-5, 10)),
        ("27/100", (27, 100)),
        ("-7.5/100", (-75, 1000)),
        ("1.25/4", (125, 400)),
        (15, (15, 1)),
    ],
)
def test_parse_frac_exact_rational_semantics(raw: Any, expected: tuple[int, int]) -> None:
    num, den = CR.parse_frac(raw)
    assert (num, den) == expected
    assert den > 0
    if isinstance(raw, str) and "/" in raw:
        a, b = raw.split("/")
        assert Fraction(num, den) == Fraction(a) / Fraction(b)
    else:
        assert Fraction(num, den) == Fraction(str(raw))


@pytest.mark.parametrize(
    ("bad", "needle"),
    [
        ("", "bad number ''"),
        ("abc", "bad number 'abc'"),
        ("1/", "bad number '1/'"),
        ("/2", "bad number '/2'"),
        ("0/0", "zero denominator in '0/0'"),
        ("5/0", "zero denominator in '5/0'"),
        ("5/-2", "bad number '5/-2'"),
        ("1.-5", "bad number '1.-5'"),
        ("1.2.3", "bad number '1.2.3'"),
        ("1/2/3", "bad number '1/2/3'"),
        ("+5", "bad number '+5'"),
        (" 5", "bad number ' 5'"),
        ("5 ", "bad number '5 '"),
        (True, "bad number True"),
        (False, "bad number False"),
        (None, "bad number None"),
    ],
)
def test_parse_frac_rejects_every_malformed_or_nonpositive_den(bad: Any, needle: str) -> None:
    with pytest.raises(ValueError, match=re.escape(needle)):
        CR.parse_frac(bad)


def test_expr_checking_and_rendering_all_variants() -> None:
    variables = {"income", "floor"}
    valid_expr = {
        "excess": [
            {"rate": ["27/100", {"add": [{"var": "income"}, {"lit": "-0.5"}]}]},
            {"lesser": [{"greater": [{"mul": [{"var": "floor"}, {"lit": "2"}]}, {"sub": [{"lit": "10"}, {"lit": "1"}]}]}, {"lit": "50"}]},
        ]
    }
    failures: list[str] = []
    CR.check_expr(valid_expr, "R-1", variables, failures)
    assert failures == []
    rendered = CR.render_expr(valid_expr)
    assert rendered == (
        'Expr.excess (Expr.rate ⟨27, 100⟩ (Expr.add (Expr.var "income") (Expr.lit ⟨-5, 10⟩))) '
        '(Expr.lesser (Expr.greater (Expr.mul (Expr.var "floor") (Expr.lit ⟨2, 1⟩)) '
        '(Expr.sub (Expr.lit ⟨10, 1⟩) (Expr.lit ⟨1, 1⟩))) (Expr.lit ⟨50, 1⟩))'
    )

    for bad_expr, exact_err in [
        ("not-a-dict", "R-1: malformed formula node 'not-a-dict' (expected one-key dict per docs/rule-shape.md)"),
        ({"a": 1, "b": 2}, "R-1: malformed formula node {'a': 1, 'b': 2} (expected one-key dict per docs/rule-shape.md)"),
        ({"var": "unknown"}, "R-1: undeclared variable 'unknown' (add 'unknown' to BLOCK['variables'])"),
        ({"lit": "0/0"}, "R-1: bad formula node {'lit': '0/0'}"),
        ({"rate": "12"}, "R-1: bad formula node {'rate': '12'}"),
        ({"rate": ["1/2"]}, "R-1: bad formula node {'rate': ['1/2']}"),
        ({"rate": ["0/0", {"lit": "1"}]}, "R-1: bad formula node {'rate': ['0/0', {'lit': '1'}]}"),
        ({"rate": ["1/2", {"var": "bad_rate"}]}, "R-1: undeclared variable 'bad_rate' (add 'bad_rate' to BLOCK['variables'])"),
        ({"add": "ab"}, "R-1: bad formula node {'add': 'ab'}"),
        ({"add": [{"lit": "1"}]}, "R-1: bad formula node {'add': [{'lit': '1'}]}"),
        ({"add": [{"var": "bad_l"}, {"lit": "1"}]}, "R-1: undeclared variable 'bad_l' (add 'bad_l' to BLOCK['variables'])"),
        ({"add": [{"lit": "1"}, {"var": "bad_r"}]}, "R-1: undeclared variable 'bad_r' (add 'bad_r' to BLOCK['variables'])"),
        ({"pow": [{"lit": "1"}, {"lit": "2"}]}, "R-1: unknown formula node 'pow'"),
    ]:
        f: list[str] = []
        CR.check_expr(bad_expr, "R-1", variables, f)
        assert len(f) == 1 and f[0].startswith(exact_err), (bad_expr, f)


def test_rule_id_provision_and_term_matching_invariants() -> None:
    assert CR.provision_ok("8", "8", "(") is True
    assert CR.provision_ok("8(2)", "8", "(") is True
    assert CR.provision_ok("80(1)", "8", "(") is False
    assert CR.provision_ok("ac-2_smt.a", "ac-2", "_") is True

    assert CR.flatten_provision("ac-2_smt.a") == "ac-2-smt-a"
    assert CR.flatten_provision("8(2)(a)") == "8-2-a"
    assert CR.flatten_provision("-A-1-") == "A-1"
    assert CR.flatten_provision("X-1-X") == "X-1-X"
    assert CR.flatten_provision("---") == ""

    assert CR.rule_id_ok("PA-8-1", "8(1)") is True
    assert CR.rule_id_ok("pa-8-1", "8(1)") is True
    assert CR.rule_id_ok("PA-8-1-sub", "8(1)") is True
    assert CR.rule_id_ok("PA-3-GI", "3") is True
    assert CR.rule_id_ok("NIST-ac-2-smt-a", "ac-2_smt.a") is True
    assert CR.rule_id_ok("AC-2-A", "ac-2_smt.a") is False
    assert CR.rule_id_ok("AC-2-1", "ac-2.1") is False
    assert CR.rule_id_ok("PA-1", "---") is False

    assert CR._term_in_text("Record", "A record is kept.") is True
    assert CR._term_in_text("record", "Arecord") is False
    assert CR._term_in_text("record", "arecord") is False
    assert CR._term_in_text("record", "recordA") is False
    assert CR._term_in_text("record", "recorda") is False


def test_check_rules_strict_schema_ctx_definition_closure_and_exact_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    corpus = copy.deepcopy(C.load(FIXTURE / "corpus.json"))
    corpus["documents"][0]["definitions"].extend(["", "keeper", "param_x", "body_only_param", "colon_param"])
    corpus["documents"][0]["sections"].extend(
        [
            {"ctx": "sch1", "label": "1", "text": "1 Schedule rule mentions param_x, body_only_param and RECORD.", "subdivisions": []},
            {"ctx": "body", "label": "1:a", "text": "1:a Colon section mentions colon_param.", "subdivisions": []},
        ]
    )
    corpus["documents"][0]["references"].extend(
        [
            {"kind": "definition", "site": "frontmatter", "target": "param_x"},
            {"kind": "definition", "site": "body:1", "target": "body_only_param"},
            {"kind": "definition", "site": "sch1:1", "target": ""},
            {"kind": "definition", "site": "sch1:1", "target": "param_x"},
            {"kind": "definition", "site": "sch1:1", "target": "RECORD"},
            {"kind": "definition", "site": "body:1:a", "target": "colon_param"},
        ]
    )
    block, rules = CR.load_block(FIXTURE / "rules.py")
    block = copy.deepcopy(block)
    rules = copy.deepcopy(rules)

    _, fails = CR.check(block, rules, corpus)
    assert (
        "F-1-REC: section '1' exists in multiple contexts ['body', 'sch1'] (add 'ctx' to the rule to disambiguate)"
        in fails
    )

    rules[0]["ctx"] = "body"
    assert CR.check(block, rules, corpus)[1] == []

    # Duplicate (ctx, label) in one context: quote and override words must match the same duplicate section.
    dup_corpus = copy.deepcopy(C.load(FIXTURE / "corpus.json"))
    dup_corpus["documents"][0]["sections"].append(
        {
            "ctx": "body",
            "label": "2",
            "text": "2 Second duplicate section with distinct override phrase.",
            "subdivisions": [],
        }
    )
    assert CR.check(block, copy.deepcopy(CR.load_block(FIXTURE / "rules.py")[1]), dup_corpus)[1] == []
    split_rules = copy.deepcopy(CR.load_block(FIXTURE / "rules.py")[1])
    split_rules[2]["overrides"][0]["words"] = "distinct override phrase"
    assert (
        "F-2-2: override words for '2(1)' are not a verbatim substring of section 2"
        in CR.check(block, split_rules, dup_corpus)[1]
    )
    # Two duplicate sections sharing the same quote: every override must come from one common section.
    shared_quote_corpus = copy.deepcopy(C.load(FIXTURE / "corpus.json"))
    shared_quote_corpus["documents"][0]["sections"][1]["text"] = (
        "2 (1) A keeper shall retain every record. (2) Shared clause. First override only."
    )
    shared_quote_corpus["documents"][0]["sections"].append(
        {
            "ctx": "body",
            "label": "2",
            "text": "2 (1) A keeper shall retain every record. (2) Shared clause. Second override only. Third override too.",
            "subdivisions": [],
        }
    )
    split_overrides_rules = copy.deepcopy(CR.load_block(FIXTURE / "rules.py")[1])
    split_overrides_rules[2]["quote"] = "Shared clause."
    split_overrides_rules[2]["overrides"] = [
        {"kind": "exception", "target": "2(1)", "words": "First override only."},
        {"kind": "subjectTo", "target": "3", "words": "Second override only."},
    ]
    assert CR.check(block, split_overrides_rules, shared_quote_corpus)[1] == [
        "F-2-2: override words for '3' are not a verbatim substring of section 2"
    ]
    same_dup_overrides_rules = copy.deepcopy(split_overrides_rules)
    same_dup_overrides_rules[2]["overrides"] = [
        {"kind": "exception", "target": "2(1)", "words": "Second override only."},
        {"kind": "subjectTo", "target": "3", "words": "Third override too."},
    ]
    assert CR.check(block, same_dup_overrides_rules, shared_quote_corpus)[1] == []
    first_bad_second_good_rules = copy.deepcopy(split_overrides_rules)
    first_bad_second_good_rules[2]["overrides"] = [
        {"kind": "exception", "target": "2(1)", "words": "missing override"},
        {"kind": "subjectTo", "target": "3", "words": "Second override only."},
    ]
    assert CR.check(block, first_bad_second_good_rules, shared_quote_corpus)[1] == [
        "F-2-2: override words for '2(1)' are not a verbatim substring of section 2"
    ]
    explicit_ctx_rules = copy.deepcopy(CR.load_block(FIXTURE / "rules.py")[1])
    explicit_ctx_rules[1]["ctx"] = "body"
    assert CR.check(block, explicit_ctx_rules, dup_corpus)[1] == []
    explicit_ctx_bad_quote = copy.deepcopy(explicit_ctx_rules)
    explicit_ctx_bad_quote[1]["quote"] = "missing with explicit ctx"
    assert (
        "F-2-1: quote is not a verbatim substring of section 2 (copy exact text from src-data/<corpus>/corpus.json)"
        in CR.check(block, explicit_ctx_bad_quote, dup_corpus)[1]
    )
    missing_quote_rules = copy.deepcopy(CR.load_block(FIXTURE / "rules.py")[1])
    missing_quote_rules[1]["quote"] = "nowhere in either duplicate"
    assert (
        "F-2-1: quote is not a verbatim substring of section 2 (copy exact text from src-data/<corpus>/corpus.json)"
        in CR.check(block, missing_quote_rules, dup_corpus)[1]
    )

    closure_rules = copy.deepcopy(rules)
    closure_rules.append(
        {
            "id": "F-1-DOC",
            "provision": "1",
            "section": "1",
            "ctx": "body",
            "kind": "definition",
            "actor": "the document",
            "statement": "Defines document.",
            "conditions": [],
            "overrides": [],
            "quote": "document",
        }
    )
    corpus["documents"][0]["definitions"].append("document")
    closure_rules.extend(
        [
            {
                "id": "F-1-SCH",
                "provision": "1",
                "section": "1",
                "ctx": "sch1",
                "kind": "duty",
                "actor": "document keeper",
                "statement": "Must obey schedule.",
                "conditions": [],
                "overrides": [],
                "quote": "Schedule rule mentions param_x, body_only_param and RECORD.",
                "defLinks": ["F-1-REC"],
            },
            {
                "id": "F-1-a-GAP",
                "provision": "1:a",
                "section": "1:a",
                "kind": "duty",
                "actor": "keeper",
                "statement": "Must obey colon section without naming gap.",
                "conditions": [],
                "overrides": [],
                "quote": "Colon section mentions colon_param.",
            },
            {
                "id": "F-1-a-OK",
                "provision": "1:a",
                "section": "1:a",
                "kind": "duty",
                "actor": "keeper",
                "statement": "Must obey colon section (gap: colon_param is not encoded).",
                "conditions": [],
                "overrides": [],
                "quote": "Colon section mentions colon_param.",
            },
        ]
    )
    _, closure_fails = CR.check(block, closure_rules, corpus)
    assert (
        "F-1-SCH: uses defined term 'document' without linking it in defLinks "
        "(add one of ['F-1-DOC'] to defLinks per docs/rule-shape.md)"
        in closure_fails
    )
    assert (
        "F-1-SCH: quote cites unencoded definition 'param_x' not named in statement "
        "(name 'param_x' as a gap in statement or add a definition rule and defLink per docs/rule-shape.md)"
        in closure_fails
    )
    assert (
        "F-1-a-GAP: quote cites unencoded definition 'colon_param' not named in statement "
        "(name 'colon_param' as a gap in statement or add a definition rule and defLink per docs/rule-shape.md)"
        in closure_fails
    )
    assert not any("'RECORD'" in x for x in closure_fails)
    assert not any("'body_only_param'" in x for x in closure_fails)
    assert not any(x.startswith("F-1-a-OK:") for x in closure_fails)

    # Unicode word boundaries & case folding (S6) and definiendum-only attribution (S2 / Opus #1)
    assert CR._term_in_text("act", "réact") is False
    assert CR._term_in_text("État", "état") is True
    assert CR._term_in_text("shíshálh", "SHÍSHÁLH") is True
    assert CR._defined_term_in_quote(["record", "writing"], "RECORD means any information kept in writing") == "record"
    assert (
        CR._defined_term_in_quote(["record", "RECORD book"], "In this Policy, 'record book' means a ledger.")
        == "RECORD book"
    )
    assert CR._defined_term_in_quote(["record"], "The purpose of this Act is to protect every record.") is None

    definiens_corpus = copy.deepcopy(C.load(FIXTURE / "corpus.json"))
    definiens_corpus["documents"][0]["definitions"].append("writing")
    definiens_corpus["documents"][0]["sections"][1]["text"] = "writing is required for every record."
    definiens_corpus["documents"][0]["references"].append(
        {"kind": "definition", "site": "body:2", "target": "writing"}
    )
    definiens_rules = copy.deepcopy(rules)
    definiens_rules[1]["quote"] = "writing is required for every record."
    _, df_writing = CR.check(block, definiens_rules, definiens_corpus)
    assert (
        "F-2-1: quote cites unencoded definition 'writing' not named in statement "
        "(name 'writing' as a gap in statement or add a definition rule and defLink per docs/rule-shape.md)"
        in df_writing
    )

    bad_types_rules = copy.deepcopy(rules)
    bad_types_rules.extend(
        [
            {**copy.deepcopy(rules[1]), "id": "F-2-1-Q", "quote": 123},
            {**copy.deepcopy(rules[1]), "id": "F-2-1-A", "actor": 123},
            {**copy.deepcopy(rules[1]), "id": "F-2-1-S", "statement": 123},
            {**copy.deepcopy(rules[1]), "id": "F-2-1-MISS", "defLinks": []},
        ]
    )
    bad_types_rules[2]["defLinks"] = 123  # type: ignore[assignment]
    _, bt_fails = CR.check(block, bad_types_rules, corpus)
    assert any("F-2-1-Q: empty quote" in x for x in bt_fails)
    assert any("F-2-1-A: empty actor" in x for x in bt_fails)
    assert any("F-2-1-S: empty statement" in x for x in bt_fails)
    assert any("F-2-1-MISS: uses defined term 'record' without linking it in defLinks" in x for x in bt_fails)
    assert any("F-2-2: defLinks must be a list" in x for x in bt_fails)

    rules_bad_ctx = copy.deepcopy(rules)
    rules_bad_ctx[0]["ctx"] = "sch9"
    assert CR.check(block, rules_bad_ctx, corpus)[1] == ["F-1-REC: section ('sch9', '1') not in F-1"]

    rules_empty_ctx = copy.deepcopy(rules)
    rules_empty_ctx[0]["ctx"] = ""
    assert CR.check(block, rules_empty_ctx, corpus)[1] == ["F-1-REC: ctx must be a non-empty string"]

    bad_id_rules = copy.deepcopy(rules)
    bad_id_rules[1]["id"] = "BAD-ID"
    assert (
        "BAD-ID: rule id 'BAD-ID' does not match '<PREFIX>-2-1[-<SUFFIX>]' "
        "for provision '2(1)' (rename id per docs/rule-shape.md)"
        in CR.check(block, bad_id_rules, corpus)[1]
    )

    no_combos_block = {k: v for k, v in block.items() if k != "combos"}
    assert CR.check(no_combos_block, rules, corpus)[1] == []
    CR.render(no_combos_block, rules, corpus, tmp_path / "NoCombos.lean")
    assert "combo_edge_" not in (tmp_path / "NoCombos.lean").read_text(encoding="utf-8")

    assert CR.check("bad", rules, corpus)[1] == ["BLOCK must be a dict (see docs/rule-shape.md)"]  # type: ignore[arg-type]
    assert CR.check(block, "bad", corpus)[1] == ["RULES must be a list of rule dicts (see docs/rule-shape.md)"]  # type: ignore[arg-type]

    bad_block = copy.deepcopy(block)
    bad_block["extraKey"] = 1
    bad_block["id"] = "Bad_Slug"
    bad_block["name"] = "bad_name"
    bad_block["openers"] = ""
    _, bf = CR.check(bad_block, rules, corpus)
    assert any("unknown keys ['extraKey']" in x for x in bf)
    assert any("BLOCK['id']" in x for x in bf)
    assert any("BLOCK['name']" in x for x in bf)
    assert any("BLOCK['openers']" in x for x in bf)

    assert any("BLOCK missing required keys" in x for x in CR.check({"id": "a"}, rules, corpus)[1])

    missing_doc_block = copy.deepcopy(block)
    missing_doc_block["document"] = "NOPE"
    assert CR.check(missing_doc_block, rules, corpus)[1] == ["document 'NOPE' not in corpus 'fixture'"]

    bad_rules = copy.deepcopy(rules)
    bad_rules.extend(
        [
            "not-a-dict",  # type: ignore[list-item]
            {"id": ""},
            {"id": 123},
            {"id": "F-9"},
        ]
    )
    bad_rules[0]["bogus"] = 1
    bad_rules[0]["conditions"] = "not-a-list"  # type: ignore[assignment]
    bad_rules[1]["provision"] = "9(1)"
    bad_rules[1]["section"] = "999"
    bad_rules[1]["kind"] = "notAKind"
    bad_rules[1]["actor"] = ""
    bad_rules[1]["defLinks"] = ["NOT-A-DEF"]
    bad_rules[1]["formula"] = {"var": "missing_var"}
    bad_rules[1]["amounts"] = [["only-one"], ["rate", "0/0"], ["ok", "1/2"]]
    bad_rules[2]["quote"] = "not in text at all"
    bad_rules[2]["overrides"] = [
        "bad-ov",
        {"kind": "exception"},
        {"kind": "exception", "target": "2(1)", "words": "Subsection (1) does not apply", "targetEncoded": True, "extra": 1},
        {"kind": "badKind", "target": "", "words": "not in text"},
    ]
    block_bad_combos = copy.deepcopy(block)
    block_bad_combos["combos"] = [
        ("F-2-2", "2(1)"),
        ("F-2-2", "2(1)", "badKind"),
        ("NO-SUCH-RULE", "2(1)", "exception"),
        ("F-2-2", "2(1)", "subjectTo"),
        ("F-2-2", "99", "exception"),
    ]
    _, rf = CR.check(block_bad_combos, bad_rules, corpus)
    for exact_or_prefix in (
        "RULES[3]: entry must be a dict (see docs/rule-shape.md)",
        "RULES[4]: missing required rule keys",
        "RULES[5]: missing required rule keys",
        "F-9: missing required rule keys",
        "F-1-REC: unknown rule keys ['bogus']",
        "F-1-REC: conditions must be a list of strings",
        "F-2-1: provision '9(1)' does not match section '999' with openers '('",
        "F-2-1: section '999' not in F-1",
        "F-2-1: unknown kind 'notAKind'",
        "F-2-1: empty actor",
        "F-2-1: defLink 'NOT-A-DEF' is not a definition rule of the block",
        "F-2-1: undeclared variable 'missing_var'",
        "F-2-1: amounts entry ['only-one'] is not [name, value]",
        "F-2-1: bad amount ['rate', '0/0']",
        "F-2-2: quote is not a verbatim substring of section 2 (copy exact text from src-data/<corpus>/corpus.json)",
        "F-2-2: override entry must be a dict",
        "F-2-2: override missing keys ['target', 'words']",
        "F-2-2: do not set 'targetEncoded' by hand",
        "F-2-2: unknown override keys ['extra']",
        "F-2-2: unknown override kind 'badKind'",
        "F-2-2: empty override target",
        "F-2-2: override words for '' are not a verbatim substring of section 2",
        "BLOCK['combos']: entry ('F-2-2', '2(1)') must be (rule_id, target, kind)",
        "BLOCK['combos']: unknown override kind 'badKind' in",
        "BLOCK['combos']: rule 'NO-SUCH-RULE' not in RULES",
        "BLOCK['combos']: no matching override edge ('F-2-2', '2(1)', 'subjectTo') on rule 'F-2-2'",
        "BLOCK['combos']: no matching override edge ('F-2-2', '99', 'exception') on rule 'F-2-2'",
    ):
        assert any(x.startswith(exact_or_prefix) for x in rf), (exact_or_prefix, rf)

    dup_rules = copy.deepcopy(rules)
    dup_rules[1]["id"] = dup_rules[0]["id"]
    dup_rules[1]["overrides"] = "nope"  # type: ignore[assignment]
    dup_rules[1]["defLinks"] = "nope"  # type: ignore[assignment]
    dup_rules[1]["amounts"] = "nope"  # type: ignore[assignment]
    dup_rules[2]["overrides"] = 123  # type: ignore[assignment]
    _, df = CR.check(block, dup_rules, corpus)
    assert "duplicate rule ids (give every rule in RULES a unique id)" in df
    assert any("overrides must be a list" in x for x in df)
    assert any("defLinks must be a list" in x for x in df)
    assert any("amounts must be a list" in x for x in df)
    assert any("no matching override edge ('F-2-2', '2(1)', 'exception')" in x for x in df)

    rich_block = copy.deepcopy(block)
    rich_block["openers"] = "(."
    rich_block["variables"] = ["x"]
    rich_block["theorems"] = [("t_zero", "true = true")]
    rich_rules = copy.deepcopy(rules)
    rich_rules.append(
        {
            "id": "F-1-WRIT",
            "provision": "1",
            "section": "1",
            "ctx": "body",
            "kind": "definition",
            "actor": "the document",
            "statement": "Defines writing.",
            "conditions": [],
            "overrides": [],
            "quote": "writing",
        }
    )
    rich_rules[1]["conditions"] = ["cond a", "cond b"]
    rich_rules[1]["formula"] = {"add": [{"var": "x"}, {"lit": "1/2"}]}
    rich_rules[1]["amounts"] = [["cap", "100"], ["floor", "1/4"]]
    rich_rules[1]["defLinks"] = ["F-1-REC", "F-1-WRIT"]
    rich_rules[2]["overrides"] = [
        {"kind": "exception", "target": "2(1)", "words": "Subsection (1) does not apply", "note": "inside"},
        {"kind": "subjectTo", "target": "99", "words": "a copy"},
    ]
    assert CR.check(rich_block, rich_rules, corpus)[1] == []
    out_lean = tmp_path / "Rules" / "FixtureRetention.lean"
    CR.render(rich_block, rich_rules, corpus, out_lean)
    assert out_lean.read_text(encoding="utf-8") == (
        "-- Generated by tools/check_rules.py from blocks/fixture-retention.py. Do not edit by hand.\n"
        "-- Fixture: keeping records\n"
        "import Corpus.Rules\n"
        "import Gen.Fixture.Doc_F_1\n"
        "\n"
        "set_option maxRecDepth 8192\n"
        "set_option maxHeartbeats 0\n"
        "\n"
        "namespace Rules.FixtureRetention\n"
        "\n"
        "open Corpus Corpus.Rules\n"
        "\n"
        "/-- The section labels of the generated document `F-1`. -/\n"
        "def sectionLabels : List String := labels Gen.Fixture.doc_F_1\n"
        "\n"
        "def openers : List Char := ['(', '.']\n"
        "\n"
        'def definitionIds : List String := ["F-1-REC", "F-1-WRIT"]\n'
        "\n"
        "def rule_F_1_REC : Rule :=\n"
        '  { id := "F-1-REC",\n'
        '    provision := "1",\n'
        '    sectionLabel := "1",\n'
        "    kind := .definition,\n"
        '    actor := "the document",\n'
        '    statement := "A record is any information kept in writing.",\n'
        "    conditions := [],\n"
        "    overrides := [],\n"
        '    quote := "record means any information kept in writing",\n'
        "    amounts := [],\n"
        "    defLinks := [] }\n"
        "\n"
        "def rule_F_2_1 : Rule :=\n"
        '  { id := "F-2-1",\n'
        '    provision := "2(1)",\n'
        '    sectionLabel := "2",\n'
        "    kind := .duty,\n"
        '    actor := "a keeper",\n'
        '    statement := "A keeper must retain every record.",\n'
        '    conditions := ["cond a", "cond b"],\n'
        "    overrides := [],\n"
        '    quote := "A keeper shall retain every record.",\n'
        '    formula := some (Expr.add (Expr.var "x") (Expr.lit ⟨1, 2⟩)),\n'
        '    amounts := [("cap", ⟨100, 1⟩), ("floor", ⟨1, 4⟩)],\n'
        '    defLinks := ["F-1-REC", "F-1-WRIT"] }\n'
        "\n"
        "def rule_F_2_2 : Rule :=\n"
        '  { id := "F-2-2",\n'
        '    provision := "2(2)",\n'
        '    sectionLabel := "2",\n'
        "    kind := .exemption,\n"
        '    actor := "a keeper",\n'
        '    statement := "The duty to retain does not apply to a copy.",\n'
        '    conditions := ["The record is a copy"],\n'
        "    overrides := [\n"
        '      { kind := .exception, target := "2(1)", targetEncoded := true, words := "Subsection (1) does not apply", note := "inside" },\n'
        '      { kind := .subjectTo, target := "99", targetEncoded := false, words := "a copy", note := "" }\n'
        "    ],\n"
        '    quote := "Subsection (1) does not apply to a copy.",\n'
        "    amounts := [],\n"
        "    defLinks := [] }\n"
        "\n"
        "def rule_F_1_WRIT : Rule :=\n"
        '  { id := "F-1-WRIT",\n'
        '    provision := "1",\n'
        '    sectionLabel := "1",\n'
        "    kind := .definition,\n"
        '    actor := "the document",\n'
        '    statement := "Defines writing.",\n'
        "    conditions := [],\n"
        "    overrides := [],\n"
        '    quote := "writing",\n'
        "    amounts := [],\n"
        "    defLinks := [] }\n"
        "\n"
        "def rules : List Rule := [rule_F_1_REC, rule_F_2_1, rule_F_2_2, rule_F_1_WRIT]\n"
        "\n"
        "theorem ids_unique : idsUnique rules = true := by decide\n"
        "theorem sections_exist : sectionsExist sectionLabels rules = true := by decide\n"
        "theorem provisions_match_sections : provisionsMatchSections openers rules = true := by decide\n"
        "theorem quotes_present : quotesPresent rules = true := by decide\n"
        "theorem overrides_resolve : overridesResolve rules = true := by decide\n"
        "theorem def_links_resolve : defLinksResolve definitionIds rules = true := by decide\n"
        'theorem combo_edge_1 : edgeExists rules "F-2-2" "2(1)" .exception = true := by decide\n'
        "theorem t_zero : true = true := by decide\n"
        "\n"
        "end Rules.FixtureRetention\n"
    )

    monkeypatch.setattr(importlib.util, "spec_from_file_location", lambda *_a, **_kw: None)
    with pytest.raises(ImportError, match="cannot load block module from"):
        CR.load_block(tmp_path / "x.py")

    monkeypatch.setattr(importlib.util, "spec_from_file_location", lambda *_a, **_kw: SimpleNamespace(loader=None))
    with pytest.raises(ImportError, match="cannot load block module from"):
        CR.load_block(tmp_path / "x.py")


def test_check_golden_permutation_invariance_and_all_failure_messages() -> None:
    base_corpus = copy.deepcopy(C.load(FIXTURE / "corpus.json"))
    base_corpus["documents"][0]["sections"][0]["placeholder"] = True
    base_corpus["documents"][0]["sections"][0]["text"] = "1 " + ("A" * 90)
    base_corpus["documents"][0]["excluded"] = [
        {"reason": "r1", "what": "ref"},
        {"reason": "r2", "what": "ref"},
        {"reason": "r1", "what": "sec"},
    ]
    base_corpus["documents"][0]["references"].append({"kind": "internal", "site": "body:3", "target": "999"})
    base_corpus["documents"][0]["references"].append({"kind": "internal", "site": "body:2", "target": "888"})

    golden = {
        "corpus": "fixture",
        "author": "test",
        "method": "test",
        "documents": {
            "F-1": {
                "sectionCount": 3,
                "placeholderCount": 1,
                "definitions": ["record"],
                "referenceCounts": {"internal": 3, "external": 0, "definition": 1},
                "faults": {"internal": [["body:2", "888"], ["body:3", "999"]], "external": [], "definition": []},
                "duplicates": [],
                "excludedCounts": {"r1": 2, "r2": 1},
                "sections": [
                    {
                        "ctx": "body",
                        "label": "1",
                        "subdivisions": [],
                        "placeholder": True,
                        "textStartsWith": "1 AAA",
                    }
                ],
            }
        },
    }

    for perm in itertools.permutations(base_corpus["documents"][0]["excluded"]):
        c = copy.deepcopy(base_corpus)
        c["documents"][0]["excluded"] = list(perm)
        n, probs = CG.check(golden, c)
        assert probs == [] and n == 20

    dup_c = copy.deepcopy(base_corpus)
    dup_c["documents"][0]["sections"].append(copy.deepcopy(dup_c["documents"][0]["sections"][0]))
    dup_g = copy.deepcopy(golden)
    dup_g["documents"]["F-1"]["sectionCount"] = 4
    dup_g["documents"]["F-1"]["placeholderCount"] = 2
    dup_g["documents"]["F-1"]["duplicates"] = [["body", "1"]]
    dup_g["documents"]["F-1"]["sections"] = []
    assert CG.check(dup_g, dup_c) == (17, [])
    dup_g_ambig = copy.deepcopy(dup_g)
    dup_g_ambig["documents"]["F-1"]["sections"] = [{"ctx": "body", "label": "1"}, {"ctx": "body", "label": "999"}]
    assert CG.check(dup_g_ambig, dup_c) == (
        19,
        [
            "F-1 section ('body', '1'): ambiguous (2 sections share this identity; check it via 'duplicates' instead)",
            "F-1 section ('body', '999'): missing",
        ],
    )
    dup_g_mismatch = copy.deepcopy(dup_g)
    dup_g_mismatch["documents"]["F-1"]["duplicates"] = [["sch1", "9"]]
    _, dup_probs = CG.check(dup_g_mismatch, dup_c)
    assert dup_probs == [
        "F-1 duplicates missing: expected [], got [('sch1', '9')]",
        "F-1 duplicates extra: expected [], got [('body', '1')]",
    ]

    bad_g = {
        "corpus": "fixture",
        "author": "test",
        "method": "test",
        "documents": {
            "F-1": {
                "sectionCount": 9,
                "placeholderCount": 0,
                "definitions": ["wanted_only"],
                "referenceCounts": {"internal": 99},
                "faults": {"internal": [["body:1", "want_fault"]]},
                "excludedCounts": {"only_in_golden": 1, "r1": 2},
                "sections": [
                    {"ctx": "body", "label": "999"},
                    {
                        "ctx": "body",
                        "label": "1",
                        "subdivisions": ["ss:1"],
                        "placeholder": False,
                        "textStartsWith": "WRONG PREFIX",
                    },
                ],
            },
            "MISSING_DOC": {"sectionCount": 1},
            "MISSING_DOC_2": {"sectionCount": 1},
        },
    }
    n, probs = CG.check(bad_g, base_corpus)
    assert n == 16
    assert probs == [
        "F-1 sectionCount: expected 9, got 3",
        "F-1 placeholderCount: expected 0, got 1",
        "F-1 definitions missing: expected [], got ['wanted_only']",
        "F-1 definitions extra: expected [], got ['record']",
        "F-1 referenceCounts.internal: expected 99, got 3",
        "F-1 faults.internal missing: expected [], got [('body:1', 'want_fault')]",
        "F-1 faults.internal extra: expected [], got [('body:2', '888'), ('body:3', '999')]",
        "F-1 excludedCounts.only_in_golden: expected 1, got 0",
        "F-1 excludedCounts.r2: expected 0, got 1",
        "F-1 section ('body', '999'): missing",
        "F-1 ('body', '1') subdivisions: expected ['ss:1'], got []",
        "F-1 ('body', '1') placeholder: expected False, got True",
        f"F-1 ('body', '1') text starts {base_corpus['documents'][0]['sections'][0]['text'][:80]!r}",
        "MISSING_DOC: document missing from corpus.json",
        "MISSING_DOC_2: document missing from corpus.json",
    ]


def test_validate_corpus_rejects_empty_ctx_site() -> None:
    corpus = copy.deepcopy(C.load(FIXTURE / "corpus.json"))
    corpus["documents"][0]["references"].append({"kind": "internal", "site": ":", "target": "1"})
    probs = VC.validate(corpus)
    assert probs == [
        "F-1: reference site ':' is no section (use 'frontmatter', '<ctx>:', or '<ctx>:<label>' of an existing section)"
    ]


def test_check_contracts_invariants(tmp_path: Path) -> None:
    jf = (
        "set shell := ['bash']\n"
        "set opt: ignored\n"
        "var := 'a:b'\n"
        "# comment\n"
        "build:\n"
        "    lake build\n"
        'mutate base="origin/main":\n'
        "    echo ok\n"
        "remove-examples:\n"
        "\tcp template/justfile justfile\n"
        "\trm -r -f adapters/aX/\\\n"
        "\t    results/a.json pyproject.toml\n"
        "\tcp template/check.yml .github/workflows/check.yml\n"
        "\trm template\n"
        "check: build\n"
    )
    assert CC.parse_just_recipes(jf) == {"build", "mutate", "remove-examples", "check"}
    assert CC.parse_remove_examples_paths(jf) == ["adapters/aX", "results/a.json", "pyproject.toml", "template"]
    assert CC.parse_remove_examples_paths("build:\n    lake build\n") == []

    assert CC._strip_urls("See https://example.com/tools/fake.py now") == "See  now"
    assert CC._prompt_fences("no fence here") == ("no fence here", [])
    assert CC._prompt_fences("head\n```\nf1\n```\nmid\n```\nf2\n```\n```\nunclosed") == ("head\n", ["\nf1\n", "\nf2\n"])
    assert CC._numbered_steps("1. First\n   cont\n\n   after\nplain\n2. Second") == {
        1: "First\n   cont\n\n   after",
        2: "Second",
    }

    sample_text = (
        "Adapted from `tools/upstream.py` of lean-canadian-law and ` ` and `ftp://host/x` and [sec](#a).\n"
        "Use `'../README.md.', ';', (<x, y>, z*); X/fileX.`.\n"
        "```\n"
        "See adapters/aX/fileX: and https://example.com/a/b.\n"
        "```\n"
        "```\n"
        "Second fence tools/second.py:\n"
        "```\n"
    )
    assert CC._extract_candidate_paths(sample_text) == ["README.md", "X/fileX"]
    assert CC._extract_candidate_paths(sample_text, include_bare_in_fence=True) == [
        "README.md",
        "X/fileX",
        "adapters/aX/fileX",
        "tools/second.py",
    ]

    assert CC.check_all(tmp_path) == ["justfile: missing from repository root (restore justfile)"]

    (tmp_path / "justfile").write_text(jf, encoding="utf-8")
    assert CC.check_schema_sync(tmp_path) == []
    (tmp_path / "schema").mkdir()
    (tmp_path / "schema" / "corpus.schema.json").write_text(
        '{"properties":{"id":{"pattern":"^[a-z]+$"},"name":{"pattern":"^[A-Z]+$"}}}',
        encoding="utf-8",
    )
    (tmp_path / "schema" / "golden.schema.json").write_text(
        '{"properties":{"corpus":{"pattern":"^[a-z0-9]+$"}}}',
        encoding="utf-8",
    )
    assert CC.check_schema_sync(tmp_path) == [
        (
            "schema/golden.schema.json: corpus pattern '^[a-z0-9]+$' differs from "
            "schema/corpus.schema.json id pattern '^[a-z]+$' "
            "(update schema/golden.schema.json properties.corpus.pattern to '^[a-z]+$')"
        )
    ]

    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "00-charter.md").write_text("no schema ref", encoding="utf-8")
    (tmp_path / "prompts" / "01-read-source.md").write_text(
        "```\nIntro\n1. Use <corpus-id>\n1. Repeat list\n```",
        encoding="utf-8",
    )
    (tmp_path / "prompts" / "02-golden.md").write_text(
        "```\nIntro <adapter-name> <corpus-id>\n1. Read golden.json\n```",
        encoding="utf-8",
    )
    (tmp_path / "prompts" / "03-adapter.md").write_text("```\nIntro\n1. Use <adapter-name>\n2. Done\n```", encoding="utf-8")
    (tmp_path / "prompts" / "04-verify.md").write_text(
        "```\nIntro\n1. Use <adapter-name>. Do not read parse.py until step 9.\n2. Done\n```\n"
        "## Run 2\n"
        "```\nRun 2 intro. Do not read golden.json until step 5.\n1. Check tools/missing_run2.py:\n```",
        encoding="utf-8",
    )
    (tmp_path / "prompts" / "05-rules-block.md").write_text(
        "```\nIntro\n1. Use <adapter-name> and <block-id> and `adapters/aX/`\n2. Done\n```",
        encoding="utf-8",
    )
    (tmp_path / "prompts" / "06-judge-block.md").write_text(
        "Short setup.\n```\nUse <packet\nfolder> and <output path>\n```",
        encoding="utf-8",
    )
    (tmp_path / "prompts" / "start.md").write_text("empty start", encoding="utf-8")
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "check.yml").write_text("name: check\n", encoding="utf-8")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tests" / "e2e").mkdir(parents=True)
    (tmp_path / "tests" / "model").mkdir(parents=True)
    (tmp_path / "tests" / "fixture").mkdir(parents=True)
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "tests" / "e2e" / "test_ok.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "model" / "ok_test.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "fixture" / "rules.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "test_stray.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "unit" / "foo_test.py").write_text("", encoding="utf-8")
    (tmp_path / "README.md").write_text("See `tools/` and `tools/missing.py` and `just build`.\n", encoding="utf-8")

    # Without template/, CI requires only corpus checks (not remove-examples or mutate).
    derived_ci_probs = CC.check_ci_contracts(tmp_path)
    assert derived_ci_probs == [
        ".github/workflows/check.yml: missing 'just check' (CI must run the same 'just check' gate as local runs)",
        ".github/workflows/check.yml: missing 'git status --porcelain -- Gen Rules results' (CI must catch untracked generated files, not only 'git diff')",
    ]
    assert CC.check_derived_template(tmp_path) == []

    # With template/, template CI requires remove-examples + mutate and template/* starter files are validated.
    (tmp_path / "template").mkdir()
    missing_tpl_probs = CC.check_derived_template(tmp_path)
    assert missing_tpl_probs == [
        "template/justfile: missing derived-project starter file (restore template/justfile)",
        "template/check.yml: missing derived-project starter file (restore template/check.yml)",
        "template/AGENTS.md: missing derived-project starter file (restore template/AGENTS.md)",
    ]
    (tmp_path / "template" / "justfile").write_text(
        "build:\n    lake build\nmutate:\n    echo bad\nremove-examples:\n    echo bad\n",
        encoding="utf-8",
    )
    (tmp_path / "template" / "check.yml").write_text(
        "name: check\nsteps:\n  - run: just remove-examples\n  - run: just mutate\n",
        encoding="utf-8",
    )
    (tmp_path / "template" / "AGENTS.md").write_text(
        "Run `just check` and `just unknown-derived`.\nSee tools/check_contracts.py and tests/e2e and pyproject.toml.\n",
        encoding="utf-8",
    )

    probs = CC.check_all(tmp_path)
    for exact_msg in (
        "README.md: shared path 'tools/missing.py' does not exist (create 'tools/missing.py' or fix the path in README.md)",
        "prompts/04-verify.md: shared path 'tools/missing_run2.py' does not exist (create 'tools/missing_run2.py' or fix the path in prompts/04-verify.md)",
        "prompts/05-rules-block.md: local example path 'adapters/aX/' is deleted by 'just remove-examples' (link the upstream URL in pascalandy/lean-corpus-template instead)",
        "prompts/00-charter.md: does not reference schema/corpus.schema.json (read schema/corpus.schema.json in step 1 so naming rules stay synced)",
        "prompts/00-charter.md: missing schema pattern '^[a-z]+$' for corpus 'id' (copy exact pattern '^[a-z]+$' from schema/corpus.schema.json)",
        "schema/golden.schema.json: corpus pattern '^[a-z0-9]+$' differs from schema/corpus.schema.json id pattern '^[a-z]+$' (update schema/golden.schema.json properties.corpus.pattern to '^[a-z]+$')",
        "prompts/02-golden.md: does not reference schema/golden.schema.json (add schema/golden.schema.json to the Read only list in prompts/02-golden.md)",
        "prompts/01-read-source.md: body uses <corpus-id> without listing it in the prompt intro (add <corpus-id> to the Names / Read only lines before step 1 in prompts/01-read-source.md)",
        "prompts/03-adapter.md: body uses <adapter-name> without listing it in the prompt intro (add <adapter-name> to the Names / Read only lines before step 1 in prompts/03-adapter.md)",
        "prompts/04-verify.md: body uses <adapter-name> without listing it in the prompt intro (add <adapter-name> to the Names / Read only lines before step 1 in prompts/04-verify.md)",
        "prompts/05-rules-block.md: body uses <adapter-name> without listing it in the prompt intro (add <adapter-name> to the Names / Read only lines before step 1 in prompts/05-rules-block.md)",
        "prompts/05-rules-block.md: uses <block-id> which prompts/00-charter.md never defines (declare <block-id> in prompts/00-charter.md)",
        "prompts/06-judge-block.md: fence uses <packet folder> without explaining 'packet folder' in the setup header (document it above the code fence in prompts/06-judge-block.md)",
        "prompts/06-judge-block.md: fence uses <output path> without explaining 'output path' in the setup header (document it above the code fence in prompts/06-judge-block.md)",
        "prompts/start.md: missing reference to prompts/00-charter.md (wire prompts/00-charter.md into prompts/start.md)",
        "prompts/04-verify.md: ordering guard says 'until step 9' for 'parse.py', but step 9 does not mention 'parse.py' (update the step number in prompts/04-verify.md to match the numbered step that reads 'parse.py')",
        "prompts/04-verify.md: ordering guard says 'until step 5' for 'golden.json', but step 5 does not mention 'golden.json' (update the step number in prompts/04-verify.md to match the numbered step that reads 'golden.json')",
        "tests/test_stray.py: test file outside tests/e2e/ or tests/model/ (move tests/test_stray.py into tests/e2e/ or tests/model/ per AGENTS.md)",
        "tests/unit/foo_test.py: test file outside tests/e2e/ or tests/model/ (move tests/unit/foo_test.py into tests/e2e/ or tests/model/ per AGENTS.md)",
        ".github/workflows/check.yml: missing 'just check' (CI must run the same 'just check' gate as local runs)",
        ".github/workflows/check.yml: missing 'git status --porcelain -- Gen Rules results' (CI must catch untracked generated files, not only 'git diff')",
        ".github/workflows/check.yml: missing 'just remove-examples' (CI must invoke 'just remove-examples' rather than duplicating rm paths)",
        ".github/workflows/check.yml: missing 'just mutate' (CI must mutation-test changed Python tools with mutmut)",
        "template/justfile: contains template-only recipe 'mutate' (remove it so derived projects run only corpus checks)",
        "template/justfile: contains template-only recipe 'remove-examples' (remove it so derived projects run only corpus checks)",
        "template/AGENTS.md: references unknown just recipe 'just check' (define 'check' in template/justfile or update template/AGENTS.md to an existing recipe)",
        "template/AGENTS.md: references unknown just recipe 'just unknown-derived' (define 'unknown-derived' in template/justfile or update template/AGENTS.md to an existing recipe)",
        "template/check.yml: missing 'just check' (derived CI must run 'just check')",
        "template/check.yml: missing 'git status --porcelain -- Gen Rules results' (derived CI must catch untracked generated files)",
        "template/check.yml: contains template-only command 'just remove-examples' (remove it from derived-project CI)",
        "template/check.yml: contains template-only command 'just mutate' (remove it from derived-project CI)",
        "template/AGENTS.md: references template-only path 'tools/check_contracts.py' (remove it from derived-project AGENTS.md)",
        "template/AGENTS.md: references template-only path 'tests/e2e' (remove it from derived-project AGENTS.md)",
        "template/AGENTS.md: references template-only path 'pyproject.toml' (remove it from derived-project AGENTS.md)",
    ):
        assert exact_msg in probs, (exact_msg, probs)
    assert not any("'tools/'" in p for p in probs)
    assert not any("test_ok.py" in p or "ok_test.py" in p or "rules.py" in p for p in probs)

    # Deleting 01-read-source.md must continue checking later prompts (02..05) rather than breaking.
    (tmp_path / "prompts" / "01-read-source.md").unlink()
    probs_missing_01 = CC.check_prompt_placeholders(tmp_path)
    assert any(p.startswith("prompts/03-adapter.md:") for p in probs_missing_01)

    # Clean template/ passes check_derived_template even if README/METHOD/start.md mention template-only recipes.
    (tmp_path / "README.md").write_text("Run `just remove-examples` and `just mutate`.\n", encoding="utf-8")
    (tmp_path / "METHOD.md").write_text("Run `just remove-examples`.\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("Run `just mutate`.\n", encoding="utf-8")
    (tmp_path / "prompts" / "start.md").write_text("Run `just remove-examples`.\n", encoding="utf-8")
    (tmp_path / "template" / "justfile").write_text("check:\n    echo ok\n", encoding="utf-8")
    (tmp_path / "template" / "check.yml").write_text(
        "run: just check\ngit status --porcelain -- Gen Rules results\n",
        encoding="utf-8",
    )
    (tmp_path / "template" / "AGENTS.md").write_text("Run `just check`.\n", encoding="utf-8")
    assert CC.check_derived_template(tmp_path) == []
