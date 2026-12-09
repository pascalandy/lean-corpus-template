#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Justice Canada LIMS XML -> corpus.json (canada-privacy-act example).

Usage: uv run adapters/canada-justice-xml/parse.py
Reads:  src-data/canada-privacy-act/*.xml and files.json (from fetch.py)
Writes: src-data/canada-privacy-act/corpus.json

Ported from parse_file() in tools/generate.py of lean-canadian-law
(MIT, Richardson Dackam), keeping its corrected modelling rules for
what belongs to the host Act. Every rule is declared in MODEL.md next
to this file; the comments name the rule (A1, B2, ...) they apply.
Dropped from the original: the English/French comparison and the
cross-instrument re-attribution heuristic (MODEL.md, R5).
"""

import json
import os
import re
import xml.etree.ElementTree as ET

CORPUS_ID = "canada-privacy-act"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "src-data", CORPUS_ID)

# B2: subdivision element -> kind
SUB_KINDS = {
    "Subsection": "ss", "Paragraph": "p", "Subparagraph": "sp",
    "Clause": "cl", "Subclause": "scl", "Subsubclause": "sscl",
    "Definition": "def",
    "ContinuedSectionSubsection": "cont", "ContinuedSubsection": "cont",
    "ContinuedParagraph": "contp", "ContinuedSubparagraph": "contsp",
    "FormulaParagraph": "fp", "ContinuedDefinition": "contdef",
    "ContinuedFormulaParagraph": "contfp", "ContinuedClause": "contcl",
}
SUB_MEANING = {
    "ss": "subsection", "p": "paragraph", "sp": "subparagraph", "cl": "clause",
    "scl": "subclause", "sscl": "subsubclause", "def": "definition (label is the term)",
    "cont": "continued text of a section or subsection", "contp": "continued paragraph",
    "contsp": "continued subparagraph", "fp": "formula paragraph",
    "contdef": "continued definition", "contfp": "continued formula paragraph",
    "contcl": "continued clause",
}
# B4: material that is not the host Act's own in-force text
SET_ASIDE = ("RelatedOrNotInForce", "ConventionAgreementTreaty",
             "ReadAsText", "AmendedText", "QuotedText")
# T1: elements whose words are not part of the section text
NOT_TEXT = ("MarginalNote", "HistoricalNote")
# T2: inline elements; every other element is a block and is
# separated from its neighbours by a space
INLINE = {"DefinedTermEn", "DefinedTermFr", "DefinedTerm", "DefinitionRef",
          "XRefExternal", "XRefInternal", "Language", "Emphasis", "InlineFont",
          "Sup", "Sub", "FootnoteRef", "Repealed", "AbbreviatedTermEn"}
PART_RE = re.compile(r"^(PART|Part)\s+([0-9]+|[IVXLCDM]+)(?![a-z])")
DESIG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.]*$")


def norm(s):
    return " ".join(s.split())


def txt(e):
    return "" if e is None else norm("".join(e.itertext()))


def section_text(e):
    """T1, T2: the section's words, marginal and historical notes
    left out, block elements separated by one space."""
    parts = []

    def rec(x):
        if x.tag in NOT_TEXT:
            if x.tail:
                parts.append(x.tail)
            return
        block = x.tag not in INLINE
        if block:
            parts.append(" ")
        if x.text:
            parts.append(x.text)
        for c in x:
            rec(c)
        if block:
            parts.append(" ")
        if x.tail:
            parts.append(x.tail)

    for c in e:
        rec(c)
    return norm("".join(parts))


def canon(ch):
    """E2: one spelling per chapter: underscores to spaces, en dash
    to hyphen, SOR-/SI- to SOR/ and SI/."""
    c = ch.replace("_", " ").replace("–", "-").strip()
    return re.sub(r"^(SOR|SI)-", r"\1/", c)


def expand_label(label):
    """L3: the designations a combined ("154 and 155") or integer
    range ("168 to 186") label stands for, or None."""
    m = re.match(r"^(.+?) (?:and|or) (.+)$", label)
    if m:
        a, b = (x.strip().rstrip(".").rstrip() for x in m.groups())
        if DESIG.match(a) and DESIG.match(b) and any(ch.isdigit() for ch in a) \
                and any(ch.isdigit() for ch in b):
            return [a, b]
        return None
    m = re.match(r"^(.+?) to (.+)$", label)
    if m:
        a, b = (x.strip().rstrip(".").rstrip() for x in m.groups())
        ma, mb = re.match(r"^(.*?)(\d+)$", a), re.match(r"^(.*?)(\d+)$", b)
        if ma and mb and ma.group(1) == mb.group(1):
            lo, hi = int(ma.group(2)), int(mb.group(2))
            if 0 <= hi - lo <= 500:
                w = len(ma.group(2))
                return [f"{ma.group(1)}{str(i).zfill(w)}" for i in range(lo, hi + 1)]
    return None


def internal_targets(raw):
    """R2: the section designations an internal reference names.
    "10 and 15" -> 10, 15; "317(1) and (2)" -> 317; "(1)" stays as
    written and faults as written."""
    cons = expand_label(raw)
    if cons is not None:
        return cons
    if "(" in raw:
        heads = []
        for p in re.split(r",\s+|\s+and\s+|\s+or\s+", raw):
            h = p.split("(")[0].strip().rstrip(",.").strip()
            if h and re.fullmatch(r"[A-Za-z0-9.]+", h) and any(ch.isdigit() for ch in h):
                heads.append(h)
        if heads:
            return heads
    return [raw]


def parse_act(path):
    root = ET.parse(path).getroot()
    chapter = txt(root.find(".//ConsolidatedNumber")) or os.path.basename(path)[:-4]
    title = txt(root.find(".//ShortTitle")) or txt(root.find(".//LongTitle"))
    sections, defs, refs, excluded = [], [], [], []
    st = {"sched": 0, "base": None, "part": 0, "parts": False,
          "aside": [], "table": 0, "secdepth": 0}

    def schedule_has_parts(sch):
        # C3: a schedule restarts numbering at each PART heading that
        # stands outside any section and outside set-aside material
        parent = {c: p for p in sch.iter() for c in p}
        for h in sch.iter("Heading"):
            if not PART_RE.match(txt(h)):
                continue
            a, bad = h, False
            while a in parent:
                a = parent[a]
                if a.tag == "Section" or a.tag in SET_ASIDE:
                    bad = True
                    break
            if not bad:
                return True
        return False

    def ctx_now(ctx):
        if st["base"]:
            return st["base"] + (f"p{st['part']}" if st["parts"] else "")
        return ctx

    def exclude(what, site, detail):
        excluded.append({"reason": st["aside"][-1], "what": what, "site": site, "detail": detail})

    def walk(e, ctx, site, where):
        if e.tag == "MarginalNote":
            where = "marginalNote"
        elif e.tag == "Heading":
            where = "heading"
        elif e.tag == "Footnote":
            where = "footnote"
        if e.tag in SET_ASIDE:
            # B4: reprinted, not-in-force, quoted or annexed text
            st["aside"].append("related-or-not-in-force" if e.tag == "RelatedOrNotInForce"
                               else f"quoted-text:{e.tag}")
            for c in e:
                walk(c, ctx, site, where)
            st["aside"].pop()
            return
        if e.tag in ("TableGroup", "table"):
            st["table"] += 1
            for c in e:
                walk(c, ctx, site, where)
            st["table"] -= 1
            return
        if e.tag == "Schedule":
            # C2: schedules restart numbering
            st["sched"] += 1
            saved = (st["base"], st["part"], st["parts"])
            st["base"], st["part"], st["parts"] = f"sch{st['sched']}", 0, schedule_has_parts(e)
            c0 = ctx_now(ctx)
            for c in e:
                walk(c, c0, f"{c0}:", where)
            st["base"], st["part"], st["parts"] = saved
            return
        if e.tag == "Heading" and st["parts"] and st["secdepth"] == 0 \
                and not st["aside"] and PART_RE.match(txt(e)):
            st["part"] += 1
        if e.tag == "Section":
            lab = txt(e.find("Label"))
            lab = lab[1:].strip() if lab.startswith("*") else lab  # L1
            lab = lab[:-1].rstrip() if lab.endswith(".") and len(lab) > 1 else lab  # L2
            subs = []
            for d in e.iter():
                if d is e or d.tag not in SUB_KINDS:
                    continue
                if d.tag == "Definition":
                    t = d.find(".//DefinedTermEn")
                    t = t if t is not None else d.find(".//DefinedTerm")
                    term = txt(t)
                    subs.append(f"def:{term}")
                else:
                    subs.append(f"{SUB_KINDS[d.tag]}:{txt(d.find('Label'))}")
            body = " ".join(txt(c) for c in e if c.tag not in ("Label", "MarginalNote"))
            c = ctx_now(ctx)
            rec = {"ctx": c, "label": lab, "text": section_text(e), "subdivisions": subs}
            if re.match(r"^\[Repealed", body):
                rec["placeholder"] = True  # S2
            if st["aside"]:
                exclude("section", f"{c}:{lab}", lab)
            else:
                sections.append(rec)
            site = f"{c}:{lab}"
        if e.tag == "XRefInternal":
            raw = txt(e)
            if st["aside"]:
                exclude("internal reference", site, raw)
            elif st["table"]:
                # R3: tables enumerate other instruments' provisions
                excluded.append({"reason": "table-internal-reference", "what": "internal reference",
                                 "site": site, "detail": raw})
            else:
                for t in internal_targets(raw):
                    refs.append({"kind": "internal", "site": site, "target": t, "where": where})
        elif e.tag == "XRefExternal":
            link = e.get("link") or ""
            if e.get("isURL") == "true" or link.startswith(("http://", "https://")):
                # E3: a web address is not a document reference
                excluded.append({"reason": "web-address", "what": "external reference",
                                 "site": site, "detail": link})
            elif st["aside"]:
                exclude("external reference", site, link)
            else:
                refs.append({"kind": "external", "site": site, "target": canon(link), "where": where})
        elif e.tag == "DefinitionRef":
            if st["aside"]:
                exclude("definition reference", site, txt(e))
            else:
                refs.append({"kind": "definition", "site": site, "target": txt(e), "where": where})
        is_sec = e.tag == "Section"
        st["secdepth"] += is_sec
        for c in e:
            walk(c, ctx, site, where)
        st["secdepth"] -= is_sec

    walk(root, "body", "frontmatter", "text")

    # D1: a term is defined wherever its DefinedTermEn element stands
    # in the Act's own text, not only inside a Definition element
    parent = {c: p for p in root.iter() for c in p}
    seen = set()
    for e in root.iter():
        if e.tag not in ("DefinedTermEn", "DefinedTerm"):
            continue
        a, aside = e, None
        while a in parent:
            a = parent[a]
            if a.tag in SET_ASIDE:
                aside = a.tag
                break
        t = txt(e)
        if aside:
            # B4: a term inside set-aside material is listed, not defined
            excluded.append({"reason": "related-or-not-in-force" if aside == "RelatedOrNotInForce"
                             else f"quoted-text:{aside}", "what": "definition", "detail": t})
        elif t and t not in seen:
            seen.add(t)
            defs.append(t)

    # L3: a combined or ranged label stands for each designation;
    # text and subdivisions stay with the first
    expanded = []
    for s in sections:
        cons = expand_label(s["label"])
        if cons is None:
            expanded.append(s)
            continue
        for i, c in enumerate(cons):
            x = dict(s, label=c)
            if i:
                x["text"], x["subdivisions"] = "", []
            expanded.append(x)
    return {"id": chapter, "title": title, "sections": expanded, "definitions": defs,
            "references": refs, "excluded": excluded}


def main():
    with open(os.path.join(SRC, "files.json"), encoding="utf-8") as f:
        listing = json.load(f)
    docs = [parse_act(os.path.join(SRC, n)) for n in sorted(os.listdir(SRC)) if n.endswith(".xml")]
    # E1: the catalog is every English Act and regulation in the
    # source repository, by file name, in canonical spelling
    catalog = [canon(os.path.basename(p)[:-4]) for p in listing["files"]]
    corpus = {
        "schemaVersion": 1,
        "id": CORPUS_ID,
        "name": "CanadaPrivacyAct",
        "title": "Privacy Act (Canada), consolidated English text",
        "source": {
            "name": "Justice Canada, laws-lois-xml",
            "url": f"https://github.com/{listing['repo']}",
            "version": f"commit {listing['commit']}",
            "licence": "Open Government Licence - Canada; Reproduction of Federal Law Order. "
                       "Not an official version.",
        },
        "subdivisionKinds": SUB_MEANING,
        "catalog": catalog,
        "documents": docs,
    }
    out = os.path.join(SRC, "corpus.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(corpus, f, indent=1, ensure_ascii=False)
    for d in docs:
        print(f"{d['id']}: {len(d['sections'])} sections, {len(d['definitions'])} definitions, "
              f"{len(d['references'])} references, {len(d['excluded'])} excluded")
    print(f"catalog: {len(catalog)} documents -> {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
