#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""NIST SP 800-53 rev5 OSCAL catalog -> corpus.json (nist-800-53r5).

Usage: uv run adapters/nist-oscal/parse.py
Reads:  src-data/nist-800-53r5/catalog.json (from fetch.py)
Writes: src-data/nist-800-53r5/corpus.json

The whole catalog is one document. Each control and each control
enhancement is one section. Every rule is declared in MODEL.md next
to this file; the comments name the rule they apply.
"""

import json
import os
import re

CORPUS_ID = "nist-800-53r5"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "src-data", CORPUS_ID)
COMMIT_NOTE = "usnistgov/oscal-content commit f0de6d8d8c059d374f15e0ae07508d82e370fc1d"
INSERT = re.compile(r"\{\{\s*insert:\s*param,\s*([A-Za-z0-9_.\-]+)\s*\}\}")
# R1: link relations that point at another control
CONTROL_RELS = ("related", "required", "incorporated-into", "moved-to")


def prop(obj, name, cls=None):
    for p in obj.get("props", []):
        if p["name"] == name and p.get("class") == cls:
            return p["value"]
    return None


def walk_parts(part, out_text, out_subs, site, refs):
    """T1, B2, R3: render a statement part, list its items, and
    collect parameter inserts as definition references."""
    label = prop(part, "label")
    prose = part.get("prose", "")
    piece = " ".join(x for x in (label, prose) if x)
    if piece:
        out_text.append(piece)
    for pid in INSERT.findall(prose):
        refs.append({"kind": "definition", "site": site, "target": pid, "where": "statement"})
    for sub in part.get("parts", []):
        if sub.get("name") == "item":
            out_subs.append(f"item:{sub['id']}")
        walk_parts(sub, out_text, out_subs, site, refs)


def part_links(part):
    """Every link on a part and on its sub-parts."""
    out = list(part.get("links", []))
    for sub in part.get("parts", []):
        out += part_links(sub)
    return out


def text_of(obj):
    return json.dumps(obj, ensure_ascii=False)


def control(ctl, group, sections, defs, refs, excluded):
    site = f"{group}:{ctl['id']}"
    withdrawn = prop(ctl, "status") == "withdrawn"
    text, subs = [], []
    for part in ctl.get("parts", []):
        if part["name"] == "statement":
            walk_parts(part, text, subs, site, refs)
        else:
            # T2: guidance and assessment parts are not modelled; an
            # insert inside them is excluded and counted
            for pid in INSERT.findall(text_of(part)):
                excluded.append({"reason": "insert-outside-statement", "what": "definition reference",
                                 "site": site, "detail": f"{part['name']}: {pid}"})
        # R4: links inside parts (for example assessment-for links on
        # assessment objectives) are excluded and counted
        for link in part_links(part):
            excluded.append({"reason": f"link-rel:{link.get('rel', '')}", "what": "reference",
                             "site": site, "detail": link.get("href", "")})
    sec = {"ctx": group, "label": ctl["id"], "text": " ".join(" ".join(text).split()),
           "subdivisions": subs}
    if withdrawn:
        sec["placeholder"] = True  # S2
    sections.append(sec)
    for p in ctl.get("params", []):
        defs.append(p["id"])  # D1
        for pid in INSERT.findall(text_of(p)):
            refs.append({"kind": "definition", "site": site, "target": pid, "where": "param"})
    for link in ctl.get("links", []):
        href, rel = link.get("href", ""), link.get("rel", "")
        if rel in CONTROL_RELS:
            refs.append({"kind": "internal", "site": site, "target": href.lstrip("#"),
                         "where": f"link:{rel}"})
        elif rel == "reference":
            refs.append({"kind": "external", "site": site, "target": href.lstrip("#"),
                         "where": "link:reference"})
        else:
            excluded.append({"reason": f"link-rel:{rel}", "what": "reference", "site": site,
                             "detail": href})
    for enh in ctl.get("controls", []):
        control(enh, group, sections, defs, refs, excluded)


def main():
    with open(os.path.join(SRC, "catalog.json"), encoding="utf-8") as f:
        cat = json.load(f)["catalog"]
    sections, defs, refs, excluded = [], [], [], []
    for g in cat["groups"]:
        for ctl in g.get("controls", []):
            control(ctl, g["id"], sections, defs, refs, excluded)
    resources = [r["uuid"] for r in cat.get("back-matter", {}).get("resources", [])]
    doc = {"id": "SP800-53r5", "title": cat["metadata"]["title"], "sections": sections,
           "definitions": defs, "references": refs, "excluded": excluded}
    corpus = {
        "schemaVersion": 1,
        "id": CORPUS_ID,
        "name": "Nist80053r5",
        "title": "NIST SP 800-53 Revision 5, security and privacy controls (OSCAL catalog)",
        "source": {
            "name": "NIST OSCAL content, SP 800-53 rev5 catalog (JSON)",
            "url": "https://github.com/usnistgov/oscal-content",
            "version": f"{COMMIT_NOTE}; catalog version {cat['metadata'].get('version', '?')}",
            "licence": "Work of the US federal government, not subject to copyright in the "
                       "United States (17 U.S.C. 105).",
        },
        "subdivisionKinds": {"item": "statement item; the label is the OSCAL part id"},
        "catalog": resources,  # E1
        "documents": [doc],
    }
    out = os.path.join(SRC, "corpus.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(corpus, f, indent=1, ensure_ascii=False)
    print(f"{doc['id']}: {len(sections)} sections, {len(defs)} definitions, "
          f"{len(refs)} references, {len(excluded)} excluded; catalog {len(resources)} "
          f"-> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
