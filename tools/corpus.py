"""Shared helpers for the tools: load a corpus.json, build the
corpus index, assign reference positions, compute fault lists, and
convert document ids to Lean identifiers.

The fault semantics mirror Corpus/Basic.lean exactly. Python
computes the expected fault list for each theorem; the kernel then
proves it, so a disagreement between the two fails `lake build`.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DATA = os.path.join(ROOT, "src-data")


def ident(s: str) -> str:
    """Turn a document or rule id into a valid Lean identifier segment."""
    return re.sub(r"[^A-Za-z0-9]", "_", s)


def corpus_path(corpus_id: str) -> str:
    """Where an adapter writes its corpus.json (gitignored)."""
    return os.path.join(SRC_DATA, corpus_id, "corpus.json")


def read_text(path: str | os.PathLike[str]) -> str:
    with open(path, encoding="utf-8") as f:  # pragma: no mutate  # explicit UTF-8 for Windows; equivalent on UTF-8 Linux
        return f.read()


def write_text(path: str | os.PathLike[str], text: str) -> None:
    with open(path, "w", encoding="utf-8") as f:  # pragma: no mutate  # explicit UTF-8 for Windows; equivalent on UTF-8 Linux
        f.write(text)


def load(path: str | os.PathLike[str]) -> Any:
    return json.loads(read_text(path))


def index_of(corpus: dict[str, Any]) -> list[str]:
    """The corpus index: document ids, then the catalog, first
    occurrence wins."""
    out: list[str] = []
    seen: set[str] = set()
    for x in [d["id"] for d in corpus["documents"]] + corpus.get("catalog", []):
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def positions(items: list[str]) -> dict[str, int]:
    """First position of each item in a list."""
    pos: dict[str, int] = {}
    for i, x in enumerate(items):
        pos.setdefault(x, i)
    return pos


def triples(doc: dict[str, Any], index: list[str]) -> dict[str, list[tuple[str, str, int]]]:
    """(site, target, position) triples per reference kind. A target
    missing from its list gets the list length (out of range)."""
    labels = [s["label"] for s in doc["sections"]]
    lists = {"internal": labels, "external": index, "definition": doc["definitions"]}
    pos = {k: positions(v) for k, v in lists.items()}
    out: dict[str, list[tuple[str, str, int]]] = {"internal": [], "external": [], "definition": []}
    for r in doc["references"]:
        k = r["kind"]
        out[k].append((r["site"], r["target"], pos[k].get(r["target"], len(lists[k]))))
    return out


def faults(doc: dict[str, Any], index: list[str]) -> dict[str, list[tuple[str, str]]]:
    """Fault lists, same rule as the Lean checks: the position must
    hold exactly the target."""
    t = triples(doc, index)
    labels = [s["label"] for s in doc["sections"]]
    lists = {"internal": labels, "external": index, "definition": doc["definitions"]}
    res: dict[str, list[tuple[str, str]]] = {}
    for k, rows in t.items():
        lst = lists[k]
        res[k] = [(s, tg) for s, tg, p in rows if not (p < len(lst) and lst[p] == tg)]
    return res


def duplicate_sections(doc: dict[str, Any]) -> list[tuple[str, str]]:
    """Section identities (ctx, label) that appear more than once in doc,
    sorted and deduplicated. Executable check only (not proved in Lean)."""
    seen: set[tuple[str, str]] = set()
    dups: set[tuple[str, str]] = set()
    for s in doc["sections"]:
        key = (s["ctx"], s["label"])
        if key in seen:
            dups.add(key)
        seen.add(key)
    return sorted(dups)
