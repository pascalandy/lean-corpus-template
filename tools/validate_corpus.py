#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema==4.23.0"]
# ///
"""Validate a corpus.json against schema/corpus.schema.json, then run
the checks a schema cannot state.

Usage:
  uv run tools/validate_corpus.py src-data/<corpus-id>/corpus.json

Extra checks: document ids are unique and map to distinct Lean module
names (`Doc_<ident>`); (ctx, label) is unique inside each document
(numbering may restart per context, never inside one); every reference
site is "frontmatter", "<ctx>:" (context front matter) or the
"<ctx>:<label>" of a section of its document. Exit 1 on any failure.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any

import jsonschema

if __package__:
    from . import corpus as C
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import corpus as C  # type: ignore[import-not-found]

CTX_FRONTMATTER_RE = re.compile(r"^[^:\s]+:$")


def _load_schema() -> dict[str, Any]:
    return C.load(os.path.join(C.ROOT, "schema", "corpus.schema.json"))


def validate(corpus: Any) -> list[str]:
    schema = _load_schema()
    validator = jsonschema.Draft202012Validator(
        schema,
        format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,  # pragma: no mutate  # required by json-config-schema; schema has no format keywords yet
    )
    problems = [
        f"schema: {'/'.join(map(str, e.absolute_path))}: {e.message} "
        "(fix corpus.json to match schema/corpus.schema.json)"
        for e in validator.iter_errors(corpus)
    ]
    if problems:
        return problems
    seen_ids: set[str] = set()
    seen_idents: dict[str, str] = {}
    for d in corpus["documents"]:
        did = d["id"]
        if did in seen_ids:
            problems.append(f"duplicate document id {did!r} (give each document a unique id in corpus.json)")
        seen_ids.add(did)
        mod = C.ident(did)
        if mod in seen_idents and seen_idents[mod] != did:
            problems.append(
                f"colliding Lean module 'Doc_{mod}' for document ids {seen_idents[mod]!r} and {did!r} "
                "(change one document id so alphanumeric characters differ)"
            )
        else:
            seen_idents[mod] = did
        seen_sec: set[tuple[str, str]] = set()
        sites: set[str] = {"frontmatter"}
        for s in d["sections"]:
            key = (s["ctx"], s["label"])
            if key in seen_sec:
                problems.append(
                    f"{did}: duplicate section identity {key} "
                    "(use a distinct ctx or label in the adapter)"
                )
            seen_sec.add(key)
            sites.add(f"{s['ctx']}:{s['label']}")
        for r in d["references"]:
            site = r["site"]
            if site not in sites and not CTX_FRONTMATTER_RE.fullmatch(site):
                problems.append(
                    f"{did}: reference site {site!r} is no section "
                    "(use 'frontmatter', '<ctx>:', or '<ctx>:<label>' of an existing section)"
                )
    return problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: validate_corpus.py <corpus.json>", file=sys.stderr)
        return 2
    corpus = C.load(args[0])
    problems = validate(corpus)
    for p in problems[:50]:
        print(" -", p)
    if problems:
        print(f"{args[0]}: {len(problems)} problems")
        return 1
    n = sum(len(d["sections"]) for d in corpus["documents"])
    print(f"{corpus['id']}: valid ({len(corpus['documents'])} documents, {n} sections)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
