#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Seeded faults: plant known defects in temporary copies and confirm
that each layer catches its class. A layer that silently stops
catching shows up here as MISSED.

Usage: uv run tools/seeded_faults.py
Needs: `just generate` and `just check-rules` already run (it copies
Gen/, Rules/ and src-data/ files into a temporary directory and never
edits them in place).

Seeds, on the canada-privacy-act example:
  1. kernel: an internal reference target changed in the generated
     data, the theorem left as it was -> `lake env lean` must fail
  2. kernel: a reference position changed (a generator that lies
     about where the target sits) -> `lake env lean` must fail
  3. golden: a reference target broken in corpus.json -> the fault
     list no longer matches golden.json
  4. checker: a rule quote changed by one word -> check_rules.py must fail
  5. kernel: a rendered rule's section label changed to a label the
     document lacks -> `lake env lean` must fail
Exit 0 when every seed is caught.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C  # noqa: E402

GEN = os.path.join(C.ROOT, "Gen", "CanadaPrivacyAct", "Doc_P_21.lean")
RULES_LEAN = os.path.join(C.ROOT, "Rules", "PrivacyActCollectionUseDisclosure.lean")
RULES_PY = os.path.join(C.ROOT, "rules", "privacy-act-collection-use-disclosure.py")
GOLDEN = os.path.join(C.ROOT, "adapters", "canada-justice-xml", "golden.json")


def lean_fails(path):
    r = subprocess.run(["lake", "env", "lean", path], cwd=C.ROOT, capture_output=True, text=True)
    return r.returncode != 0, (r.stdout + r.stderr).strip().splitlines()[:1]


def seed_text(src, dst, pattern, repl):
    with open(src, encoding="utf-8") as f:
        text = f.read()
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise SystemExit(f"seed pattern not found in {src}: {pattern}")
    with open(dst, "w", encoding="utf-8") as f:
        f.write(new)


def main():
    tmp = tempfile.mkdtemp(prefix="seeded-faults-")
    results = []
    try:
        # 1. internal reference target changed: ("site", "2", 1) -> ("site", "2999", 1)
        p = os.path.join(tmp, "seed1.lean")
        seed_text(GEN, p, r'(internalRefs := \[\("[^"]*", ")([^"]*)(", \d+\))', r"\g<1>2999\3")
        results.append(("kernel: broken internal reference", *lean_fails(p)))

        # 2. position changed: the generator claims the target sits elsewhere
        p = os.path.join(tmp, "seed2.lean")
        seed_text(GEN, p, r'(internalRefs := \[\("[^"]*", "[^"]*", )(\d+)\)',
                  lambda m: f"{m.group(1)}{int(m.group(2)) + 1})")
        results.append(("kernel: wrong reference position", *lean_fails(p)))

        # 3. golden: a reference target broken in a copy of corpus.json
        corpus = C.load(C.corpus_path("canada-privacy-act"))
        doc = corpus["documents"][0]
        ref = next(r for r in doc["references"] if r["kind"] == "internal")
        ref["target"] = "2999"
        with open(GOLDEN, encoding="utf-8") as f:
            want = sorted(tuple(x) for x in json.load(f)["documents"]["P-21"]["faults"]["internal"])
        got = sorted(C.faults(doc, C.index_of(corpus))["internal"])
        results.append(("golden: broken reference in corpus.json", want != got,
                        [f"expected internal faults {want}, got {got}"]))

        # 4. checker: one word of a quote changed
        p = os.path.join(tmp, "seed4.py")
        seed_text(RULES_PY, p, r'"No personal information shall be collected',
                  '"No personal information may be collected')
        r = subprocess.run(["uv", "run", os.path.join(C.ROOT, "tools", "check_rules.py"),
                            "--check-only", p], cwd=C.ROOT, capture_output=True, text=True)
        lines = [x for x in r.stdout.splitlines() if "quote" in x][:1]
        results.append(("checker: wrong quote", r.returncode != 0, lines))

        # 5. kernel: a rule's section label the document lacks
        p = os.path.join(tmp, "seed5.lean")
        seed_text(RULES_LEAN, p, r'sectionLabel := "4"', 'sectionLabel := "4999"')
        results.append(("kernel: rule section missing from document", *lean_fails(p)))
    finally:
        shutil.rmtree(tmp)

    for name, caught, detail in results:
        print(f"{'CAUGHT' if caught else 'MISSED'}  {name}  {detail[0][:140] if detail else ''}")
    caught = sum(1 for _, c, _ in results if c)
    print(f"seeded faults: {caught} of {len(results)} caught")
    sys.exit(0 if caught == len(results) else 1)


if __name__ == "__main__":
    main()
