#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Check a rules block against corpus.json and render it to Lean.

Usage:
  uv run tools/check_rules.py blocks/<block>.py            # check, then write Rules/<Name>.lean
  uv run tools/check_rules.py --check-only blocks/<block>.py

A block file is plain Python data (docs/rule-shape.md): a BLOCK dict
and a RULES list. This tool is the checker and the renderer, not the
encoder. Ported from tools/rules_cwb.py of lean-canadian-law (MIT).

Executable checks (here, against corpus.json):
  - every rule's section exists in the block's document;
  - every quote, and every override edge's words, is a verbatim
    substring of that section's text;
  - kinds and override kinds are known; ids are unique;
  - the provision is the section label or the label followed by an
    opener character (the same rule the kernel proves);
  - every defLink names a definition rule of the block; every
    formula is well formed over the block's declared variables.
It computes each edge's targetEncoded flag (the target is the
provision of another rule in the block); never set it by hand.

Kernel checks (in the rendered file, proved by `decide`): ids unique,
sections exist in the generated document's own label list,
provisions match sections, quotes present, encoded overrides
resolve, definition links resolve, the block's combination facts,
and any extra theorems the block lists.
"""

import importlib.util
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C  # noqa: E402
from emit_lean import ident, lean_str  # noqa: E402

KINDS = {"duty", "prohibition", "permission", "power", "definition",
         "penalty", "exemption", "applicationGate", "saving"}
OKINDS = {"subjectTo", "notwithstanding", "forGreaterCertainty", "exception", "deeming"}
BINARY = {"add", "sub", "mul", "lesser", "greater", "excess"}


def load_block(path):
    spec = importlib.util.spec_from_file_location("block", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.BLOCK, mod.RULES


FRAC = re.compile(r"(-?)([0-9]+)(?:\.([0-9]+))?(?:/([0-9]+))?")


def parse_frac(s):
    """'27/100', '-7.5/100' or '12' -> (num, den) as integers, den > 0.
    Raises ValueError on anything else, such as '1/', '5/-2' or '0/0'."""
    m = FRAC.fullmatch(str(s))
    if m is None:
        raise ValueError(f"bad number {s!r}")
    sign, ip, fp, den = m.groups()
    fp = fp or ""
    num, den = int(ip + fp), int(den or "1") * 10 ** len(fp)
    if den == 0:
        raise ValueError(f"zero denominator in {s!r}")
    return (-num if sign else num), den


def check_expr(e, rid, variables, failures):
    if not isinstance(e, dict) or len(e) != 1:
        failures.append(f"{rid}: malformed formula node {e!r}")
        return
    (k, v), = e.items()
    try:
        if k == "lit":
            parse_frac(v)
        elif k == "var":
            if v not in variables:
                failures.append(f"{rid}: undeclared variable {v!r}")
        elif k == "rate":
            parse_frac(v[0])
            check_expr(v[1], rid, variables, failures)
        elif k in BINARY:
            check_expr(v[0], rid, variables, failures)
            check_expr(v[1], rid, variables, failures)
        else:
            failures.append(f"{rid}: unknown formula node {k!r}")
    except (ValueError, TypeError, IndexError):
        failures.append(f"{rid}: bad formula node {e!r}")


def render_expr(e):
    (k, v), = e.items()
    if k == "lit":
        n, d = parse_frac(v)
        return f"Expr.lit ⟨{n}, {d}⟩"
    if k == "var":
        return f"Expr.var {lean_str(v)}"
    if k == "rate":
        n, d = parse_frac(v[0])
        return f"Expr.rate ⟨{n}, {d}⟩ ({render_expr(v[1])})"
    return f"Expr.{k} ({render_expr(v[0])}) ({render_expr(v[1])})"


def provision_ok(provision, label, openers):
    return provision == label or any(provision.startswith(label + c) for c in openers)


def check(block, rules, corpus=None):
    corpus = corpus or C.load(C.corpus_path(block["corpus"]))
    doc = next((d for d in corpus["documents"] if d["id"] == block["document"]), None)
    if doc is None:
        return corpus, [f"document {block['document']} not in corpus {block['corpus']}"]
    texts = {}
    for s in doc["sections"]:
        texts.setdefault(s["label"], s["text"])  # first section with the label
    failures = []
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)):
        failures.append("duplicate rule ids")
    definition_ids = [r["id"] for r in rules if r["kind"] == "definition"]
    provisions = {r["provision"] for r in rules}
    variables = set(block.get("variables", []))
    for r in rules:
        rid = r["id"]
        if r["kind"] not in KINDS:
            failures.append(f"{rid}: unknown kind {r['kind']!r}")
        if not provision_ok(r["provision"], r["section"], block["openers"]):
            failures.append(f"{rid}: provision {r['provision']!r} does not match section {r['section']!r}")
        if not r.get("quote"):
            failures.append(f"{rid}: empty quote")
        text = texts.get(r["section"])
        if text is None:
            failures.append(f"{rid}: section {r['section']!r} not in {block['document']}")
            text = ""
        elif r.get("quote", "") not in text:
            failures.append(f"{rid}: quote is not a verbatim substring of section {r['section']}")
        for o in r.get("overrides", []):
            if o["kind"] not in OKINDS:
                failures.append(f"{rid}: unknown override kind {o['kind']!r}")
            if not o.get("words"):
                failures.append(f"{rid}: empty override words for {o['target']!r}")
            elif o["words"] not in text:
                failures.append(f"{rid}: override words for {o['target']!r} are not a verbatim "
                                f"substring of section {r['section']}")
            o["targetEncoded"] = o["target"] in provisions
        for link in r.get("defLinks", []):
            if link not in definition_ids:
                failures.append(f"{rid}: defLink {link!r} is not a definition rule of the block")
        if r.get("formula") is not None:
            check_expr(r["formula"], rid, variables, failures)
        for a in r.get("amounts", []):
            if len(a) != 2:
                failures.append(f"{rid}: amounts entry {a!r} is not [name, value]")
                continue
            try:
                parse_frac(a[1])
            except ValueError:
                failures.append(f"{rid}: bad amount {a!r}")
    return corpus, failures


def render(block, rules, corpus, path):
    gen = corpus["name"]
    did = "doc_" + ident(block["document"])
    name = block["name"]
    openers = ", ".join("'" + c + "'" for c in block["openers"])
    L = [f"-- Generated by tools/check_rules.py from blocks/{block['id']}.py. Do not edit by hand.",
         f"-- {block['title']}",
         "import Corpus.Rules",
         f"import Gen.{gen}.Doc_{ident(block['document'])}",
         "", "set_option maxRecDepth 8192", "set_option maxHeartbeats 0", "",
         f"namespace Rules.{name}", "", "open Corpus Corpus.Rules", "",
         f"/-- The section labels of the generated document `{block['document']}`. -/",
         f"def sectionLabels : List String := labels Gen.{gen}.{did}", "",
         f"def openers : List Char := [{openers}]", "",
         "def definitionIds : List String := "
         f"[{', '.join(lean_str(r['id']) for r in rules if r['kind'] == 'definition')}]", ""]
    names = []
    for r in rules:
        nm = "rule_" + ident(r["id"])
        names.append(nm)
        L.append(f"def {nm} : Rule :=")
        L.append(f"  {{ id := {lean_str(r['id'])},")
        L.append(f"    provision := {lean_str(r['provision'])},")
        L.append(f"    sectionLabel := {lean_str(r['section'])},")
        L.append(f"    kind := .{r['kind']},")
        L.append(f"    actor := {lean_str(r['actor'])},")
        L.append(f"    statement := {lean_str(r['statement'])},")
        L.append(f"    conditions := [{', '.join(lean_str(c) for c in r['conditions'])}],")
        ovs = r.get("overrides", [])
        if ovs:
            L.append("    overrides := [")
            for i, o in enumerate(ovs):
                sep = "," if i + 1 < len(ovs) else ""
                L.append(f"      {{ kind := .{o['kind']}, target := {lean_str(o['target'])}, "
                         f"targetEncoded := {'true' if o['targetEncoded'] else 'false'}, "
                         f"words := {lean_str(o['words'])}, note := {lean_str(o.get('note', ''))} }}{sep}")
            L.append("    ],")
        else:
            L.append("    overrides := [],")
        L.append(f"    quote := {lean_str(r['quote'])},")
        if r.get("formula") is not None:
            L.append(f"    formula := some ({render_expr(r['formula'])}),")
        amts = ", ".join("({}, ⟨{}, {}⟩)".format(lean_str(a[0]), *parse_frac(a[1]))
                         for a in r.get("amounts", []))
        L.append(f"    amounts := [{amts}],")
        L.append(f"    defLinks := [{', '.join(lean_str(x) for x in r.get('defLinks', []))}] }}")
        L.append("")
    L += [f"def rules : List Rule := [{', '.join(names)}]", "",
          "theorem ids_unique : idsUnique rules = true := by decide",
          "theorem sections_exist : sectionsExist sectionLabels rules = true := by decide",
          "theorem provisions_match_sections : provisionsMatchSections openers rules = true := by decide",
          "theorem quotes_present : quotesPresent rules = true := by decide",
          "theorem overrides_resolve : overridesResolve rules = true := by decide",
          "theorem def_links_resolve : defLinksResolve definitionIds rules = true := by decide"]
    for i, (rid, target, kind) in enumerate(block.get("combos", []), 1):
        L.append(f"theorem combo_edge_{i} : edgeExists rules {lean_str(rid)} {lean_str(target)} "
                 f".{kind} = true := by decide")
    for nm, stmt in block.get("theorems", []):
        L.append(f"theorem {nm} : {stmt} := by decide")
    L += ["", f"end Rules.{name}", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    args = sys.argv[1:]
    check_only = "--check-only" in args
    paths = [a for a in args if a != "--check-only"]
    if not paths:
        print("0 rules blocks: nothing to check")
        return
    bad = 0
    for p in paths:
        block, rules = load_block(p)
        corpus, failures = check(block, rules)
        edges = sum(len(r.get("overrides", [])) for r in rules)
        encoded = sum(o.get("targetEncoded", False) for r in rules for o in r.get("overrides", []))
        print(f"{block['id']}: {len(rules)} rules, {edges} override edges "
              f"({encoded} resolve inside the block, {edges - encoded} marked unencoded)")
        for x in failures:
            print(" -", x)
        if failures:
            print(f"{block['id']}: {len(failures)} CHECK FAILURES")
            bad += 1
            continue
        print(f"{block['id']}: all quote, override-words, section, provision, defLink and formula checks pass")
        if not check_only:
            render(block, rules, corpus, os.path.join(C.ROOT, "Rules", f"{block['name']}.lean"))
            print(f"{block['id']}: rendered Rules/{block['name']}.lean")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
