#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema==4.23.0"]
# ///
"""Validate a corpus.json against schema/corpus.schema.json, then run
the checks a schema cannot state.

Usage:
  uv run tools/validate_corpus.py src-data/<corpus-id>/corpus.json

Extra checks: document ids are unique; (ctx, label) is unique inside
each document (numbering may restart per context, never inside one);
every reference site is "frontmatter", "<ctx>:" (context front
matter) or the "<ctx>:<label>" of a section of its document.
Exit 1 on any failure.
"""

import json
import os
import sys

import jsonschema

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: validate_corpus.py <corpus.json>")
    with open(os.path.join(ROOT, "schema", "corpus.schema.json"), encoding="utf-8") as f:
        schema = json.load(f)
    with open(sys.argv[1], encoding="utf-8") as f:
        corpus = json.load(f)
    problems = [f"schema: {'/'.join(map(str, e.absolute_path))}: {e.message}"
                for e in jsonschema.Draft202012Validator(schema).iter_errors(corpus)]
    if not problems:
        ids = [d["id"] for d in corpus["documents"]]
        if len(ids) != len(set(ids)):
            problems.append("duplicate document ids")
        for d in corpus["documents"]:
            seen, sites = set(), {"frontmatter"}
            for s in d["sections"]:
                key = (s["ctx"], s["label"])
                if key in seen:
                    problems.append(f"{d['id']}: duplicate section identity {key}")
                seen.add(key)
                sites.add(f"{s['ctx']}:{s['label']}")
                sites.add(f"{s['ctx']}:")
            for r in d["references"]:
                if r["site"] not in sites:
                    problems.append(f"{d['id']}: reference site {r['site']!r} is no section")
    for p in problems[:50]:
        print(" -", p)
    if problems:
        print(f"{sys.argv[1]}: {len(problems)} problems")
        sys.exit(1)
    n = sum(len(d["sections"]) for d in corpus["documents"])
    print(f"{corpus['id']}: valid ({len(corpus['documents'])} documents, {n} sections)")


if __name__ == "__main__":
    main()
