#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema==4.23.0"]
# ///
"""Golden check: validate each golden.json against schema/golden.schema.json
and confirm the adapter reproduces every hand-written golden expectation
exactly. A schema violation or mismatch fails the run.

Usage:
  uv run tools/check_golden.py adapters/<name>/golden.json

The golden file is written from the raw source, before generation,
by someone who is not the adapter's author (METHOD.md, step 02). It
names its corpus; the check reads src-data/<corpus>/corpus.json and
recomputes the fault lists with tools/corpus.py. Fault lists compare
as multisets (order ignored, repeats counted). excludedCounts compares
every reason the golden file or corpus.json names; a reason the golden
file omits expects 0.
"""

from __future__ import annotations

import os
import sys
from collections import Counter
from typing import Any

import jsonschema

if __package__:
    from . import corpus as C
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import corpus as C  # type: ignore[import-not-found]


def _load_schema() -> dict[str, Any]:
    return C.load(os.path.join(C.ROOT, "schema", "golden.schema.json"))


def validate_golden_schema(golden: Any) -> list[str]:
    schema = _load_schema()
    validator = jsonschema.Draft202012Validator(
        schema,
        format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,  # pragma: no mutate  # required by json-config-schema; schema has no format keywords yet
    )
    return [
        f"schema: {'/'.join(map(str, e.absolute_path))}: {e.message} "
        "(fix golden.json to match schema/golden.schema.json)"
        for e in validator.iter_errors(golden)
    ]


def check(golden: dict[str, Any], corpus: dict[str, Any] | None = None) -> tuple[int, list[str]]:
    schema_errors = validate_golden_schema(golden)
    if schema_errors:
        return len(schema_errors), schema_errors
    loaded: dict[str, Any] = C.load(C.corpus_path(golden["corpus"])) if corpus is None else corpus
    index = C.index_of(loaded)
    docs = {d["id"]: d for d in loaded["documents"]}
    problems: list[str] = []
    n = 0

    def cmp(where: str, want: Any, got: Any) -> None:
        nonlocal n
        n += 1
        if want != got:
            problems.append(f"{where}: expected {want!r}, got {got!r}")

    for did, exp in golden["documents"].items():
        doc = docs.get(did)
        if doc is None:
            n += 1
            problems.append(f"{did}: document missing from corpus.json")
            continue
        if "sectionCount" in exp:
            cmp(f"{did} sectionCount", exp["sectionCount"], len(doc["sections"]))
        if "placeholderCount" in exp:
            cmp(
                f"{did} placeholderCount",
                exp["placeholderCount"],
                sum(1 for s in doc["sections"] if s.get("placeholder")),
            )
        if "definitions" in exp:
            want_defs, got_defs = set(exp["definitions"]), set(doc["definitions"])
            cmp(f"{did} definitions missing", [], sorted(want_defs - got_defs))
            cmp(f"{did} definitions extra", [], sorted(got_defs - want_defs))
        if "referenceCounts" in exp:
            got_refs = Counter(r["kind"] for r in doc["references"])
            for k, v in exp["referenceCounts"].items():
                cmp(f"{did} referenceCounts.{k}", v, got_refs.get(k, 0))
        if "faults" in exp:
            f = C.faults(doc, index)
            for k, rows in exp["faults"].items():
                want_f = Counter(tuple(r) for r in rows)
                got_f = Counter(f[k])
                cmp(f"{did} faults.{k} missing", [], sorted((want_f - got_f).elements()))
                cmp(f"{did} faults.{k} extra", [], sorted((got_f - want_f).elements()))
        if "excludedCounts" in exp:
            want_ex = exp["excludedCounts"]
            got_ex = Counter(x["reason"] for x in doc.get("excluded", []))
            for k in sorted(want_ex.keys() | got_ex.keys()):
                cmp(f"{did} excludedCounts.{k}", want_ex.get(k, 0), got_ex.get(k, 0))
        by_id = {(s["ctx"], s["label"]): s for s in doc["sections"]}
        for s in exp.get("sections", []):
            key = (s["ctx"], s["label"])
            got_sec = by_id.get(key)
            if got_sec is None:
                n += 1
                problems.append(f"{did} section {key}: missing")
                continue
            if "subdivisions" in s:
                cmp(f"{did} {key} subdivisions", s["subdivisions"], got_sec["subdivisions"])
            if "placeholder" in s:
                cmp(f"{did} {key} placeholder", s["placeholder"], bool(got_sec.get("placeholder")))
            if "textStartsWith" in s:
                n += 1
                if not got_sec["text"].startswith(s["textStartsWith"]):
                    problems.append(f"{did} {key} text starts {got_sec['text'][:80]!r}")
    return n, problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("0 golden files: nothing to check")
        return 0
    rc = 0
    for path in args:
        golden = C.load(path)
        n, problems = check(golden)
        for p in problems:
            print(" -", p)
        print(f"{path}: {n - len(problems)} of {n} expectations hold")
        if problems:
            rc = 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
