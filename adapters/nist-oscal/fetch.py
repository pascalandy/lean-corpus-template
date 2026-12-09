#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Fetch the raw source for the nist-800-53r5 example: the NIST
SP 800-53 rev5 catalog in OSCAL JSON, at a pinned commit of
usnistgov/oscal-content (about 10 MB).

Usage: uv run adapters/nist-oscal/fetch.py
Writes: src-data/nist-800-53r5/catalog.json
"""

import os
import urllib.request

REPO = "usnistgov/oscal-content"
COMMIT = "f0de6d8d8c059d374f15e0ae07508d82e370fc1d"  # main on 2026-10-22
PATH = "nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json"
CORPUS_ID = "nist-800-53r5"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "src-data", CORPUS_ID)


def main():
    os.makedirs(OUT, exist_ok=True)
    url = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{PATH}"
    req = urllib.request.Request(url, headers={"User-Agent": "lean-corpus-template-fetch"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    with open(os.path.join(OUT, "catalog.json"), "wb") as f:
        f.write(data)
    print(f"catalog.json: {len(data)} bytes")


if __name__ == "__main__":
    main()
