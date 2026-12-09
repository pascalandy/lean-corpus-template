"""Shared helpers for the tools: load a corpus.json, build the
corpus index, assign reference positions, and compute fault lists.

The fault semantics mirror Corpus/Basic.lean exactly. Python
computes the expected fault list for each theorem; the kernel then
proves it, so a disagreement between the two fails `lake build`.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DATA = os.path.join(ROOT, "src-data")


def corpus_path(corpus_id):
    """Where an adapter writes its corpus.json (gitignored)."""
    return os.path.join(SRC_DATA, corpus_id, "corpus.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def index_of(corpus):
    """The corpus index: document ids, then the catalog, first
    occurrence wins."""
    out, seen = [], set()
    for x in [d["id"] for d in corpus["documents"]] + corpus.get("catalog", []):
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def positions(items):
    """First position of each item in a list."""
    pos = {}
    for i, x in enumerate(items):
        pos.setdefault(x, i)
    return pos


def triples(doc, index):
    """(site, target, position) triples per reference kind. A target
    missing from its list gets the list length (out of range)."""
    labels = [s["label"] for s in doc["sections"]]
    lists = {"internal": labels, "external": index, "definition": doc["definitions"]}
    pos = {k: positions(v) for k, v in lists.items()}
    out = {"internal": [], "external": [], "definition": []}
    for r in doc["references"]:
        k = r["kind"]
        out[k].append((r["site"], r["target"], pos[k].get(r["target"], len(lists[k]))))
    return out


def faults(doc, index):
    """Fault lists, same rule as the Lean checks: the position must
    hold exactly the target."""
    t = triples(doc, index)
    labels = [s["label"] for s in doc["sections"]]
    lists = {"internal": labels, "external": index, "definition": doc["definitions"]}
    res = {}
    for k, rows in t.items():
        lst = lists[k]
        res[k] = [(s, tg) for s, tg, p in rows if not (p < len(lst) and lst[p] == tg)]
    return res
