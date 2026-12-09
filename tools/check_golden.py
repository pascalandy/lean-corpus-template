#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Golden check: the adapter must reproduce the hand-written golden
expectations exactly. A mismatch fails the run.

Usage:
  uv run tools/check_golden.py adapters/<name>/golden.json

The golden file is written from the raw source, before generation,
by someone who is not the adapter's author (METHOD.md, step 02). It
names its corpus; the check reads src-data/<corpus>/corpus.json and
recomputes the fault lists with tools/corpus.py. Every key below is
optional except "corpus" and "documents"; a key that is present is
compared exactly.

{
  "corpus": "<corpus id>",
  "author": "<role and model family; not the adapter author>",
  "method": "<how the expectations were derived>",
  "documents": {
    "<document id>": {
      "sectionCount": 91,
      "placeholderCount": 0,
      "definitions": ["<every defined term; compared as a set>"],
      "referenceCounts": {"internal": 2, "external": 71, "definition": 26},
      "faults": {
        "internal": [["<site>", "<target>"]],
        "external": [],
        "definition": []
      },
      "excludedCounts": {"<reason>": 59},
      "sections": [
        {"ctx": "body", "label": "8",
         "subdivisions": ["ss:(1)", "ss:(2)", "p:(a)"],
         "placeholder": false,
         "textStartsWith": "8 (1) Personal information"}
      ]
    }
  }
}

Fault lists compare as multisets (order ignored, repeats counted).
excludedCounts compares every reason the golden file or corpus.json
names; a reason the golden file omits expects 0.
"""

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C  # noqa: E402


def check(golden, corpus=None):
    corpus = corpus or C.load(C.corpus_path(golden["corpus"]))
    index = C.index_of(corpus)
    docs = {d["id"]: d for d in corpus["documents"]}
    problems, n = [], 0

    def cmp(where, want, got):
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
            cmp(f"{did} placeholderCount", exp["placeholderCount"],
                sum(1 for s in doc["sections"] if s.get("placeholder")))
        if "definitions" in exp:
            want, got = set(exp["definitions"]), set(doc["definitions"])
            cmp(f"{did} definitions missing", [], sorted(want - got))
            cmp(f"{did} definitions extra", [], sorted(got - want))
        if "referenceCounts" in exp:
            got = Counter(r["kind"] for r in doc["references"])
            for k, v in exp["referenceCounts"].items():
                cmp(f"{did} referenceCounts.{k}", v, got.get(k, 0))
        if "faults" in exp:
            f = C.faults(doc, index)
            for k, rows in exp["faults"].items():
                want = Counter(tuple(r) for r in rows)
                got = Counter(f[k])
                cmp(f"{did} faults.{k} missing", [], sorted((want - got).elements()))
                cmp(f"{did} faults.{k} extra", [], sorted((got - want).elements()))
        if "excludedCounts" in exp:
            want = exp["excludedCounts"]
            got = Counter(x["reason"] for x in doc.get("excluded", []))
            for k in sorted(want.keys() | got.keys()):
                cmp(f"{did} excludedCounts.{k}", want.get(k, 0), got.get(k, 0))
        by_id = {(s["ctx"], s["label"]): s for s in doc["sections"]}
        for s in exp.get("sections", []):
            key = (s["ctx"], s["label"])
            got = by_id.get(key)
            if got is None:
                n += 1
                problems.append(f"{did} section {key}: missing")
                continue
            if "subdivisions" in s:
                cmp(f"{did} {key} subdivisions", s["subdivisions"], got["subdivisions"])
            if "placeholder" in s:
                cmp(f"{did} {key} placeholder", s["placeholder"], bool(got.get("placeholder")))
            if "textStartsWith" in s:
                n += 1
                if not got["text"].startswith(s["textStartsWith"]):
                    problems.append(f"{did} {key} text starts {got['text'][:80]!r}")
    return n, problems


def main():
    if len(sys.argv) < 2:
        print("0 golden files: nothing to check")
        return
    bad = 0
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            golden = json.load(f)
        n, problems = check(golden)
        for p in problems:
            print(" -", p)
        print(f"{path}: {n - len(problems)} of {n} expectations hold")
        bad += len(problems)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
