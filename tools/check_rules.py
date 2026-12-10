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
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from typing import Any

if __package__:
    from . import corpus as C
    from .emit_lean import lean_str
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import corpus as C  # type: ignore[import-not-found]
    from emit_lean import lean_str  # type: ignore[import-not-found]

KINDS = {
    "duty",
    "prohibition",
    "permission",
    "power",
    "definition",
    "penalty",
    "exemption",
    "applicationGate",
    "saving",
}
OKINDS = {"subjectTo", "notwithstanding", "forGreaterCertainty", "exception", "deeming"}
BINARY = {"add", "sub", "mul", "lesser", "greater", "excess"}

BLOCK_REQUIRED = {"id", "name", "title", "corpus", "document", "openers"}
BLOCK_ALLOWED = BLOCK_REQUIRED | {"combos", "variables", "theorems"}
RULE_REQUIRED = {"id", "provision", "section", "kind", "actor", "statement", "conditions", "overrides", "quote"}
RULE_ALLOWED = RULE_REQUIRED | {"formula", "amounts", "defLinks", "ctx"}
OVERRIDE_REQUIRED = {"kind", "target", "words"}
OVERRIDE_ALLOWED = OVERRIDE_REQUIRED | {"note"}

FRAC = re.compile(r"(-?)([0-9]+)(?:\.([0-9]+))?(?:/([0-9]+))?")


def _schema_patterns() -> tuple[str, str]:
    schema = C.load(os.path.join(C.ROOT, "schema", "corpus.schema.json"))
    return schema["properties"]["id"]["pattern"], schema["properties"]["name"]["pattern"]


def load_block(path: str | os.PathLike[str]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    spec = importlib.util.spec_from_file_location("block", path)  # pragma: no mutate  # internal dynamic module name is unobserved
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load block module from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.BLOCK, mod.RULES


def parse_frac(s: Any) -> tuple[int, int]:
    """'27/100', '-7.5/100' or '12' -> (num, den) as integers, den > 0.
    Raises ValueError on anything else, such as '1/', '5/-2' or '0/0'."""
    if isinstance(s, bool):
        raise ValueError(f"bad number {s!r}")
    m = FRAC.fullmatch(str(s))
    if m is None:
        raise ValueError(f"bad number {s!r}")
    sign, ip, fp, den_s = m.groups()
    fp = fp or ""
    num, den = int(ip + fp), int(den_s or "1") * 10 ** len(fp)
    if den == 0:
        raise ValueError(f"zero denominator in {s!r}")
    return (-num if sign else num), den


def check_expr(e: Any, rid: str, variables: set[str], failures: list[str]) -> None:
    if not isinstance(e, dict) or len(e) != 1:
        failures.append(f"{rid}: malformed formula node {e!r} (expected one-key dict per docs/rule-shape.md)")
        return
    ((k, v),) = e.items()
    try:
        if k == "lit":
            parse_frac(v)
        elif k == "var":
            if v not in variables:
                failures.append(f"{rid}: undeclared variable {v!r} (add {v!r} to BLOCK['variables'])")
        elif k == "rate":
            if not isinstance(v, (list, tuple)) or len(v) != 2:
                raise ValueError
            parse_frac(v[0])
            check_expr(v[1], rid, variables, failures)
        elif k in BINARY:
            if not isinstance(v, (list, tuple)) or len(v) != 2:
                raise ValueError
            check_expr(v[0], rid, variables, failures)
            check_expr(v[1], rid, variables, failures)
        else:
            failures.append(f"{rid}: unknown formula node {k!r} (use lit, var, rate, or {sorted(BINARY)})")
    except (ValueError, TypeError, IndexError):
        failures.append(f"{rid}: bad formula node {e!r}")


def render_expr(e: dict[str, Any]) -> str:
    ((k, v),) = e.items()
    if k == "lit":
        n, d = parse_frac(v)
        return f"Expr.lit ⟨{n}, {d}⟩"
    if k == "var":
        return f"Expr.var {lean_str(v)}"
    if k == "rate":
        n, d = parse_frac(v[0])
        return f"Expr.rate ⟨{n}, {d}⟩ ({render_expr(v[1])})"
    return f"Expr.{k} ({render_expr(v[0])}) ({render_expr(v[1])})"


def provision_ok(provision: str, label: str, openers: str) -> bool:
    return provision == label or any(provision.startswith(label + c) for c in openers)


def flatten_provision(provision: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", provision).strip("-")


def rule_id_ok(rule_id: str, provision: str) -> bool:
    flat = flatten_provision(provision)
    if not flat:
        return False
    return re.fullmatch(r"[A-Za-z0-9]+-" + re.escape(flat) + r"(?:-[A-Za-z0-9]+)?", rule_id) is not None


DEFINIENDUM_PREFIX_RE = re.compile(r"^(?:\s*in\s+this\s+[^,]+,)?[\s\"'‘’“”]*", re.IGNORECASE)


def _term_in_text(term: str, text: str) -> bool:
    return bool(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE))


def _defined_term_in_quote(doc_defs: list[str], quote: str) -> str | None:
    head = DEFINIENDUM_PREFIX_RE.sub("", quote)
    matches = [t for t in doc_defs if re.match(re.escape(t) + r"(?!\w)", head, re.IGNORECASE)]
    return max(matches, key=len) if matches else None


def _check_definition_closure(
    doc: dict[str, Any],
    valid_rules: list[dict[str, Any]],
    failures: list[str],
) -> None:
    doc_defs = sorted({t for t in doc["definitions"] if t})
    block_def_terms: dict[str, list[str]] = {}
    for r in valid_rules:
        if r["kind"] == "definition" and isinstance(r["quote"], str):
            defined = _defined_term_in_quote(doc_defs, r["quote"])
            if defined is not None:
                block_def_terms.setdefault(defined.lower(), []).append(r["id"])

    sec_def_refs: dict[tuple[str | None, str], set[str]] = {}
    for ref in doc["references"]:
        if ref["kind"] != "definition":
            continue
        site = ref["site"]
        target = ref["target"]
        if ":" in site and target:
            ctx, lbl = site.split(":", 1)
            sec_def_refs.setdefault((ctx, lbl), set()).add(target)
            sec_def_refs.setdefault((None, lbl), set()).add(target)

    for r in valid_rules:
        if r["kind"] == "definition":
            continue
        if not (isinstance(r["quote"], str) and isinstance(r["actor"], str) and isinstance(r["statement"], str)):
            continue
        rid = r["id"]
        quote = r["quote"]
        actor = r["actor"]
        statement = r["statement"]
        def_links = r.get("defLinks")
        linked = {x for x in def_links if isinstance(x, str)} if isinstance(def_links, list) else set()
        for t in doc_defs:
            expected_ids = block_def_terms.get(t.lower())
            if expected_ids and (_term_in_text(t, quote) or _term_in_text(t, actor)) and not any(
                eid in linked for eid in expected_ids
            ):
                failures.append(
                    f"{rid}: uses defined term {t!r} without linking it in defLinks "
                    f"(add one of {expected_ids} to defLinks per docs/rule-shape.md)"
                )
        ctx_key: str | None = r["ctx"] if isinstance(r.get("ctx"), str) else None
        for t in sorted(sec_def_refs.get((ctx_key, r["section"]), ())):
            if t.lower() not in block_def_terms and _term_in_text(t, quote) and not _term_in_text(t, statement):
                failures.append(
                    f"{rid}: quote cites unencoded definition {t!r} not named in statement "
                    f"(name {t!r} as a gap in statement or add a definition rule and defLink per docs/rule-shape.md)"
                )


def _check_block_meta(block: Any) -> list[str]:
    if not isinstance(block, dict):
        return ["BLOCK must be a dict (see docs/rule-shape.md)"]
    failures: list[str] = []
    missing = sorted(BLOCK_REQUIRED - block.keys())
    if missing:
        failures.append(f"BLOCK missing required keys {missing} (see docs/rule-shape.md)")
    extra = sorted(block.keys() - BLOCK_ALLOWED)
    if extra:
        failures.append(f"BLOCK has unknown keys {extra} (allowed: {sorted(BLOCK_ALLOWED)}; see docs/rule-shape.md)")
    if missing:
        return failures
    id_pat, name_pat = _schema_patterns()
    if not isinstance(block["id"], str) or not re.fullmatch(id_pat, block["id"]):
        failures.append(
            f"BLOCK['id'] {block['id']!r} must match {id_pat!r} (from schema/corpus.schema.json)"
        )
    if not isinstance(block["name"], str) or not re.fullmatch(name_pat, block["name"]):
        failures.append(
            f"BLOCK['name'] {block['name']!r} must match {name_pat!r} (from schema/corpus.schema.json)"
        )
    for k in ("title", "corpus", "document", "openers"):
        if not isinstance(block[k], str) or not block[k]:
            failures.append(f"BLOCK[{k!r}] must be a non-empty string (see docs/rule-shape.md)")
    return failures


def is_target_encoded(override: dict[str, Any], provisions: set[str]) -> bool:
    return override.get("target") in provisions


def check(
    block: dict[str, Any],
    rules: list[dict[str, Any]],
    corpus: dict[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    meta_failures = _check_block_meta(block)
    if meta_failures:
        return corpus, meta_failures
    if not isinstance(rules, list):
        return corpus, ["RULES must be a list of rule dicts (see docs/rule-shape.md)"]

    loaded: dict[str, Any] = C.load(C.corpus_path(block["corpus"])) if corpus is None else corpus
    doc = next((d for d in loaded["documents"] if d["id"] == block["document"]), None)
    if doc is None:
        return loaded, [f"document {block['document']!r} not in corpus {block['corpus']!r}"]

    by_ctx_label: dict[tuple[str, str], list[str]] = {}
    by_label: dict[str, list[tuple[str, str]]] = {}
    for s in doc["sections"]:
        by_ctx_label.setdefault((s["ctx"], s["label"]), []).append(s["text"])
        by_label.setdefault(s["label"], []).append((s["ctx"], s["text"]))

    failures: list[str] = []
    valid_rules: list[dict[str, Any]] = []
    for idx, r in enumerate(rules):
        if not isinstance(r, dict):
            failures.append(f"RULES[{idx}]: entry must be a dict (see docs/rule-shape.md)")
            continue
        rid = r.get("id") if isinstance(r.get("id"), str) and r.get("id") else f"RULES[{idx}]"
        missing = sorted(RULE_REQUIRED - r.keys())
        extra = sorted(r.keys() - RULE_ALLOWED)
        if extra:
            failures.append(
                f"{rid}: unknown rule keys {extra} (allowed: {sorted(RULE_ALLOWED)}; see docs/rule-shape.md)"
            )
        if missing:
            failures.append(f"{rid}: missing required rule keys {missing} (see docs/rule-shape.md)")
            continue
        valid_rules.append(r)

    ids = [r["id"] for r in valid_rules]
    if len(ids) != len(set(ids)):
        failures.append("duplicate rule ids (give every rule in RULES a unique id)")
    definition_ids = {r["id"] for r in valid_rules if r["kind"] == "definition"}
    variables = set(block.get("variables", []))
    rule_by_id = {r["id"]: r for r in valid_rules}

    for r in valid_rules:
        rid = r["id"]
        for field in ("id", "provision", "section", "actor", "statement", "quote"):
            if not isinstance(r[field], str) or not r[field]:
                failures.append(f"{rid}: empty {field} (provide a non-empty string per docs/rule-shape.md)")
        if not isinstance(r["conditions"], list) or not all(isinstance(c, str) for c in r["conditions"]):
            failures.append(f"{rid}: conditions must be a list of strings")
        if r["kind"] not in KINDS:
            failures.append(f"{rid}: unknown kind {r['kind']!r} (choose one of {sorted(KINDS)})")
        if (
            isinstance(r["provision"], str)
            and isinstance(r["section"], str)
            and not provision_ok(r["provision"], r["section"], block["openers"])
        ):
            failures.append(
                f"{rid}: provision {r['provision']!r} does not match section {r['section']!r} "
                f"with openers {block['openers']!r}"
            )
        if isinstance(rid, str) and rid and isinstance(r["provision"], str) and r["provision"] and not rule_id_ok(
            rid, r["provision"]
        ):
            flat = flatten_provision(r["provision"])
            failures.append(
                f"{rid}: rule id {rid!r} does not match '<PREFIX>-{flat}[-<SUFFIX>]' "
                f"for provision {r['provision']!r} (rename id per docs/rule-shape.md)"
            )

        texts: list[str] | None = None
        if "ctx" in r:
            ctx = r["ctx"]
            if not isinstance(ctx, str) or not ctx:
                failures.append(f"{rid}: ctx must be a non-empty string")
            else:
                texts = by_ctx_label.get((ctx, r["section"]))
                if not texts:
                    failures.append(
                        f"{rid}: section ({ctx!r}, {r['section']!r}) not in {block['document']}"
                    )
        else:
            matches = by_label.get(r["section"])
            if not matches:
                failures.append(f"{rid}: section {r['section']!r} not in {block['document']}")
            else:
                distinct_ctxs = list(dict.fromkeys(c for c, _ in matches))
                if len(distinct_ctxs) > 1:
                    failures.append(
                        f"{rid}: section {r['section']!r} exists in multiple contexts {distinct_ctxs} "
                        "(add 'ctx' to the rule to disambiguate)"
                    )
                else:
                    texts = [t for _, t in matches]

        override_texts = texts
        if texts is not None and isinstance(r["quote"], str) and r["quote"]:
            matching_texts = [t for t in texts if r["quote"] in t]
            if matching_texts:
                override_texts = matching_texts
            else:
                failures.append(
                    f"{rid}: quote is not a verbatim substring of section {r['section']} "
                    "(copy exact text from src-data/<corpus>/corpus.json)"
                )

        overrides = r["overrides"]
        if not isinstance(overrides, list):
            failures.append(f"{rid}: overrides must be a list")
            overrides = []
        for o in overrides:
            if not isinstance(o, dict):
                failures.append(f"{rid}: override entry must be a dict")
                continue
            if "targetEncoded" in o:
                failures.append(
                    f"{rid}: do not set 'targetEncoded' by hand (tools/check_rules.py computes it per docs/rule-shape.md)"
                )
            extra_o = sorted(o.keys() - OVERRIDE_ALLOWED - {"targetEncoded"})
            if extra_o:
                failures.append(f"{rid}: unknown override keys {extra_o} (allowed: {sorted(OVERRIDE_ALLOWED)})")
            missing_o = sorted(OVERRIDE_REQUIRED - o.keys())
            if missing_o:
                failures.append(f"{rid}: override missing keys {missing_o} (see docs/rule-shape.md)")
                continue
            if o["kind"] not in OKINDS:
                failures.append(f"{rid}: unknown override kind {o['kind']!r} (choose one of {sorted(OKINDS)})")
            if not isinstance(o["target"], str) or not o["target"]:
                failures.append(f"{rid}: empty override target (name the overridden provision or outside text)")
            if not isinstance(o["words"], str) or not o["words"]:
                failures.append(f"{rid}: empty override words for {o['target']!r}")
            elif override_texts is not None:
                matched_texts = [t for t in override_texts if o["words"] in t]
                if matched_texts:
                    override_texts = matched_texts
                else:
                    failures.append(
                        f"{rid}: override words for {o['target']!r} are not a verbatim substring of section {r['section']}"
                    )

        def_links = r.get("defLinks", [])
        if not isinstance(def_links, list):
            failures.append(f"{rid}: defLinks must be a list of definition rule ids")
            def_links = []
        for link in def_links:
            if link not in definition_ids:
                failures.append(f"{rid}: defLink {link!r} is not a definition rule of the block")

        if r.get("formula") is not None:
            check_expr(r["formula"], rid, variables, failures)

        amounts = r.get("amounts", [])
        if not isinstance(amounts, list):
            failures.append(f"{rid}: amounts must be a list of [name, value] pairs")
            amounts = []
        for a in amounts:
            if not isinstance(a, (list, tuple)) or len(a) != 2:
                failures.append(f"{rid}: amounts entry {a!r} is not [name, value]")
                continue
            try:
                parse_frac(a[1])
            except ValueError:
                failures.append(f"{rid}: bad amount {a!r}")

    for combo in block.get("combos", []):
        if not isinstance(combo, (list, tuple)) or len(combo) != 3:
            failures.append(f"BLOCK['combos']: entry {combo!r} must be (rule_id, target, kind)")
            continue
        crid, target, ckind = combo
        if ckind not in OKINDS:
            failures.append(f"BLOCK['combos']: unknown override kind {ckind!r} in {combo!r}")
            continue
        r = rule_by_id.get(crid)
        if r is None:
            failures.append(f"BLOCK['combos']: rule {crid!r} not in RULES")
            continue
        if not any(
            isinstance(o, dict) and o.get("target") == target and o.get("kind") == ckind
            for o in (r["overrides"] if isinstance(r["overrides"], list) else [])
        ):
            failures.append(
                f"BLOCK['combos']: no matching override edge ({crid!r}, {target!r}, {ckind!r}) on rule {crid!r}"
            )

    _check_definition_closure(doc, valid_rules, failures)

    return loaded, failures


def render(
    block: dict[str, Any],
    rules: list[dict[str, Any]],
    corpus: dict[str, Any],
    path: str | os.PathLike[str],
) -> None:
    gen = corpus["name"]
    did = "doc_" + C.ident(block["document"])
    name = block["name"]
    openers = ", ".join("'" + c + "'" for c in block["openers"])
    provisions = {r["provision"] for r in rules}
    L = [
        f"-- Generated by tools/check_rules.py from blocks/{block['id']}.py. Do not edit by hand.",
        f"-- {block['title']}",
        "import Corpus.Rules",
        f"import Gen.{gen}.Doc_{C.ident(block['document'])}",
        "",
        "set_option maxRecDepth 8192",
        "set_option maxHeartbeats 0",
        "",
        f"namespace Rules.{name}",
        "",
        "open Corpus Corpus.Rules",
        "",
        f"/-- The section labels of the generated document `{block['document']}`. -/",
        f"def sectionLabels : List String := labels Gen.{gen}.{did}",
        "",
        f"def openers : List Char := [{openers}]",
        "",
        (
            "def definitionIds : List String := "
            f"[{', '.join(lean_str(r['id']) for r in rules if r['kind'] == 'definition')}]"
        ),
        "",
    ]
    names: list[str] = []
    for r in rules:
        nm = "rule_" + C.ident(r["id"])
        names.append(nm)
        L.append(f"def {nm} : Rule :=")
        L.append(f"  {{ id := {lean_str(r['id'])},")
        L.append(f"    provision := {lean_str(r['provision'])},")
        L.append(f"    sectionLabel := {lean_str(r['section'])},")
        L.append(f"    kind := .{r['kind']},")
        L.append(f"    actor := {lean_str(r['actor'])},")
        L.append(f"    statement := {lean_str(r['statement'])},")
        L.append(f"    conditions := [{', '.join(lean_str(c) for c in r['conditions'])}],")
        ovs = r["overrides"]
        if ovs:
            L.append("    overrides := [")
            for i, o in enumerate(ovs):
                sep = "," if i + 1 < len(ovs) else ""
                enc = "true" if is_target_encoded(o, provisions) else "false"
                L.append(
                    f"      {{ kind := .{o['kind']}, target := {lean_str(o['target'])}, "
                    f"targetEncoded := {enc}, "
                    f"words := {lean_str(o['words'])}, note := {lean_str(o.get('note', ''))} }}{sep}"
                )
            L.append("    ],")
        else:
            L.append("    overrides := [],")
        L.append(f"    quote := {lean_str(r['quote'])},")
        if r.get("formula") is not None:
            L.append(f"    formula := some ({render_expr(r['formula'])}),")
        amts = ", ".join(
            "({}, ⟨{}, {}⟩)".format(lean_str(a[0]), *parse_frac(a[1]))
            for a in r.get("amounts", [])
        )
        L.append(f"    amounts := [{amts}],")
        L.append(f"    defLinks := [{', '.join(lean_str(x) for x in r.get('defLinks', []))}] }}")
        L.append("")
    L += [
        f"def rules : List Rule := [{', '.join(names)}]",
        "",
        "theorem ids_unique : idsUnique rules = true := by decide",
        "theorem sections_exist : sectionsExist sectionLabels rules = true := by decide",
        "theorem provisions_match_sections : provisionsMatchSections openers rules = true := by decide",
        "theorem quotes_present : quotesPresent rules = true := by decide",
        "theorem overrides_resolve : overridesResolve rules = true := by decide",
        "theorem def_links_resolve : defLinksResolve definitionIds rules = true := by decide",
    ]
    for i, (rid, target, kind) in enumerate(block.get("combos", []), 1):
        L.append(
            f"theorem combo_edge_{i} : edgeExists rules {lean_str(rid)} {lean_str(target)} .{kind} = true := by decide"
        )
    for nm, stmt in block.get("theorems", []):
        L.append(f"theorem {nm} : {stmt} := by decide")
    L += ["", f"end Rules.{name}", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    C.write_text(path, "\n".join(L))


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    check_only = "--check-only" in args
    paths = [a for a in args if a != "--check-only"]
    if not paths:
        print("0 rules blocks: nothing to check")
        return 0
    rc = 0
    for p in paths:
        block, rules = load_block(p)
        corpus, failures = check(block, rules)
        bid = block.get("id", p) if isinstance(block, dict) else p
        rules_list = rules if isinstance(rules, list) else []
        provisions = {r["provision"] for r in rules_list if isinstance(r, dict) and isinstance(r.get("provision"), str)}
        edges = sum(
            len(r.get("overrides", []))
            for r in rules_list
            if isinstance(r, dict) and isinstance(r.get("overrides", []), list)
        )
        encoded = sum(
            1
            for r in rules_list
            if isinstance(r, dict) and isinstance(r.get("overrides", []), list)
            for o in r.get("overrides", [])
            if isinstance(o, dict) and is_target_encoded(o, provisions)
        )
        print(
            f"{bid}: {len(rules_list)} rules, {edges} override edges "
            f"({encoded} resolve inside the block, {edges - encoded} marked unencoded)"
        )
        for x in failures:
            print(" -", x)
        if failures:
            print(f"{bid}: {len(failures)} CHECK FAILURES")
            rc = 1
            continue
        print(f"{bid}: all quote, override-words, section, provision, defLink and formula checks pass")
        if not check_only and corpus is not None:
            render(block, rules, corpus, os.path.join(C.ROOT, "Rules", f"{block['name']}.lean"))
            print(f"{bid}: rendered Rules/{block['name']}.lean")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
