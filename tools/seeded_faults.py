#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema==4.23.0"]
# ///
"""Seeded faults: plant known defects in temporary copies and confirm
that each layer catches its class. A layer that silently stops
catching shows up here as MISSED.

Usage: uv run tools/seeded_faults.py
Needs: `just build` already run (the Corpus library). It works on the
fixture in tests/fixture/ (a one-document corpus, its golden file and
its rules block), which ships with the template and never depends on
an example. It generates and renders the fixture into a temporary
directory as one Lean file and never writes into the repository.

Baseline: the clean fixture must validate, kernel-check, match its
golden file and pass the rules checker, so no seed counts as caught
for an unrelated reason.

Seeds:
  1. kernel: an internal reference target changed in the generated
     data, the theorem left as it was -> `lake env lean` must fail
  2. kernel: a reference position changed (a generator that lies
     about where the target sits) -> `lake env lean` must fail
  3. golden: a reference target broken in corpus.json -> the golden
     check no longer holds
  4. checker: a rule quote changed by one word -> check_rules.py must fail
  5. kernel: a rendered rule's section label changed to a label the
     document lacks -> `lake env lean` must fail
  6. checker: a formula literal with a zero denominator -> check_rules.py must fail
  7. checker: an override edge with empty words -> check_rules.py must fail
  8. golden: an exclusion under a reason the golden file does not list
     -> the golden check no longer holds
  9. checker: a non-conforming rule id -> check_rules.py must fail
 10. checker: a rule using a block-defined term without defLinks
     -> check_rules.py must fail
 11. golden: an unknown key in golden.json -> schema check must fail
 12. golden: a duplicate (ctx, label) section in corpus.json -> validator accepts it
     and check_golden reports the extra duplicate
Exit 0 when the baseline holds and every seed is caught.
"""

from __future__ import annotations

import copy
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable

if __package__:
    from . import check_golden as G
    from . import check_rules as R
    from . import corpus as C
    from . import emit_lean as E
    from . import validate_corpus as V
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import check_golden as G  # type: ignore[import-not-found]
    import check_rules as R  # type: ignore[import-not-found]
    import corpus as C  # type: ignore[import-not-found]
    import emit_lean as E  # type: ignore[import-not-found]
    import validate_corpus as V  # type: ignore[import-not-found]

FIXTURE = os.path.join(C.ROOT, "tests", "fixture")


def _first(lines: list[str]) -> str:
    return lines[0] if lines else ""


def lean_fails(path: str) -> tuple[bool, str]:
    r = subprocess.run(["lake", "env", "lean", path], check=False, cwd=C.ROOT, capture_output=True, text=True)
    return r.returncode != 0, _first((r.stdout + r.stderr).strip().splitlines())


def standalone(texts: list[str], path: str) -> None:
    """Join generated Lean files into one file `lake env lean` checks
    without building Gen/ or Rules/: Gen imports dropped, since the
    file itself defines what they would import."""
    imports: list[str] = []
    body: list[str] = []
    for text in texts:
        for line in text.splitlines():
            if not line.startswith("import "):
                body.append(line)
            elif not line.startswith("import Gen.") and line not in imports:
                imports.append(line)
    C.write_text(path, "\n".join(imports + body) + "\n")


def seed_text(src: str, dst: str, pattern: str, repl: str | Callable[[re.Match[str]], str]) -> None:
    text = C.read_text(src)
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise SystemExit(f"seed pattern not found in {src}: {pattern}")
    C.write_text(dst, new)


def main() -> int:
    corpus_json = os.path.join(FIXTURE, "corpus.json")
    corpus = C.load(corpus_json)
    golden = C.load(os.path.join(FIXTURE, "golden.json"))
    block, rules = R.load_block(os.path.join(FIXTURE, "rules.py"))
    doc = corpus["documents"][0]
    tmp = tempfile.mkdtemp(prefix="seeded-faults-")  # pragma: no mutate  # cosmetic temp dir prefix deleted in finally
    baseline: list[tuple[str, bool, str]] = []
    results: list[tuple[str, bool, str]] = []
    try:
        index = C.index_of(corpus)
        doc_lean, rules_lean, clean = (os.path.join(tmp, n) for n in ("doc.lean", "rules.lean", "clean.lean"))
        E.emit_document(corpus["name"], doc, index, doc_lean)
        _, failures = R.check(block, rules, corpus)
        R.render(block, rules, corpus, rules_lean)
        standalone([E.index_text(corpus, index), C.read_text(doc_lean), C.read_text(rules_lean)], clean)

        r = subprocess.run(
            ["uv", "run", os.path.join(C.ROOT, "tools", "validate_corpus.py"), corpus_json],
            check=False,
            cwd=C.ROOT,
            capture_output=True,
            text=True,
        )
        baseline.append(("schema: fixture corpus.json validates", r.returncode == 0, _first(r.stdout.splitlines()[-1:])))
        failed, detail = lean_fails(clean)
        baseline.append(("kernel: fixture data and rules check", not failed, detail))
        _, problems = G.check(golden, corpus)
        baseline.append(("golden: fixture expectations hold", not problems, _first(problems)))
        baseline.append(("checker: fixture rules pass", not failures, _first(failures)))

        # 1. internal reference target changed: ("body:3", "2", 1) -> ("body:3", "2999", 1)
        p = os.path.join(tmp, "seed1.lean")
        seed_text(clean, p, r'(internalRefs := \[\("[^"]*", ")([^"]*)(", \d+\))', r"\g<1>2999\3")
        results.append(("kernel: broken internal reference", *lean_fails(p)))

        # 2. position changed: the generator claims the target sits elsewhere
        p = os.path.join(tmp, "seed2.lean")
        seed_text(
            clean,
            p,
            r'(internalRefs := \[\("[^"]*", "[^"]*", )(\d+)\)',
            lambda m: f"{m.group(1)}{int(m.group(2)) + 1})",
        )
        results.append(("kernel: wrong reference position", *lean_fails(p)))

        # 3. golden: a reference target broken in a copy of corpus.json
        broken = copy.deepcopy(corpus)
        next(ref for ref in broken["documents"][0]["references"] if ref["kind"] == "internal")["target"] = "2999"
        _, problems = G.check(golden, broken)
        results.append(
            ("golden: broken reference in corpus.json", any("faults.internal extra" in x for x in problems), _first(problems))
        )

        # 4. checker: one word of a quote changed
        seeded = copy.deepcopy(rules)
        rule = next(rl for rl in seeded if " shall " in rl["quote"])
        rule["quote"] = rule["quote"].replace(" shall ", " may ")
        _, failures = R.check(block, seeded, corpus)
        results.append(("checker: wrong quote", any("quote is not a verbatim substring" in x for x in failures), _first(failures)))

        # 5. kernel: a rule's section label the document lacks
        p = os.path.join(tmp, "seed5.lean")
        seed_text(clean, p, r'sectionLabel := "1"', 'sectionLabel := "1999"')
        results.append(("kernel: rule section missing from document", *lean_fails(p)))

        # 6. checker: a formula literal with a zero denominator
        seeded = copy.deepcopy(rules)
        seeded[0]["formula"] = {"lit": "0/0"}
        _, failures = R.check(block, seeded, corpus)
        results.append(
            ("checker: zero denominator", any("bad formula node {'lit': '0/0'}" in x for x in failures), _first(failures))
        )

        # 7. checker: an override edge with empty words
        seeded = copy.deepcopy(rules)
        next(rl for rl in seeded if rl["overrides"])["overrides"][0]["words"] = ""
        _, failures = R.check(block, seeded, corpus)
        results.append(("checker: empty override words", any("empty override words" in x for x in failures), _first(failures)))

        # 8. golden: an exclusion under a reason the golden file does not list
        broken = copy.deepcopy(corpus)
        broken["documents"][0].setdefault("excluded", []).append({"reason": "seeded", "what": "section"})
        _, problems = G.check(golden, broken)
        results.append(
            ("golden: unlisted exclusion reason", any("excludedCounts.seeded" in x for x in problems), _first(problems))
        )

        # 9. checker: a rule id that violates <PREFIX>-<flattened_provision>
        seeded = copy.deepcopy(rules)
        seeded[1]["id"] = "BADID"
        _, failures = R.check(block, seeded, corpus)
        results.append(
            ("checker: bad rule id format", any("rule id 'BADID'" in x for x in failures), _first(failures))
        )

        # 10. checker: a rule using a block-defined term without linking it in defLinks
        seeded = copy.deepcopy(rules)
        seeded[1]["defLinks"] = []
        _, failures = R.check(block, seeded, corpus)
        results.append(("checker: missing defLink", any("without linking it in defLinks" in x for x in failures), _first(failures)))

        # 11. golden: an unknown key in golden.json (e.g. typo 'sectionCounts')
        bad_golden = copy.deepcopy(golden)
        bad_golden["documents"]["F-1"]["sectionCounts"] = 3
        _, problems = G.check(bad_golden, corpus)
        results.append(
            (
                "golden: unknown golden.json key",
                any("Additional properties are not allowed ('sectionCounts' was unexpected)" in x for x in problems),
                _first(problems),
            )
        )

        # 12. golden: a duplicate (ctx, label) section passes validation and is reported by golden
        dup_corpus = copy.deepcopy(corpus)
        dup_corpus["documents"][0]["sections"].append(dup_corpus["documents"][0]["sections"][1])
        dup_golden = copy.deepcopy(golden)
        dup_golden["documents"]["F-1"]["sectionCount"] = len(dup_corpus["documents"][0]["sections"])
        val_probs = V.validate(dup_corpus)
        _, problems = G.check(dup_golden, dup_corpus)
        results.append(
            (
                "golden: duplicate section identity",
                not val_probs and any("duplicates extra" in x for x in problems),
                _first(val_probs or problems),
            )
        )
    finally:
        shutil.rmtree(tmp)

    for name, ok, detail in baseline:
        print(f"{'OK    ' if ok else 'BROKEN'}  {name}  {detail[:140]}")
    for name, caught, detail in results:
        print(f"{'CAUGHT' if caught else 'MISSED'}  {name}  {detail[:140]}")
    caught = sum(1 for _, c, _ in results if c)
    print(f"seeded faults: {caught} of {len(results)} caught")
    return 0 if caught == len(results) and all(ok for _, ok, _ in baseline) else 1


if __name__ == "__main__":
    raise SystemExit(main())
