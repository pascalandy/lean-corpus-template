#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Fetch the raw source for the canada-privacy-act example.

Downloads, at a pinned commit of justicecanada/laws-lois-xml:
  - the Act XML files named in ACTS (one small file each, never the
    340 MB clone);
  - the repository file list, from which parse.py builds the
    catalog of every federal Act and regulation (valid external
    reference targets).

Usage: uv run adapters/canada-justice-xml/fetch.py
Writes: src-data/canada-privacy-act/
Set GITHUB_TOKEN to lift the anonymous GitHub API rate limit.
"""

import json
import os
import urllib.request

REPO = "justicecanada/laws-lois-xml"
COMMIT = "855cdfc65207a6906c414e09a77d7f93267c5356"  # main on 2026-11-16
ACTS = ["P-21"]  # Privacy Act, R.S.C., 1985, c. P-21
CORPUS_ID = "canada-privacy-act"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "src-data", CORPUS_ID)


def get(url, api=False):
    headers = {"User-Agent": "lean-corpus-template-fetch"}
    token = os.environ.get("GITHUB_TOKEN")
    if api and token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main():
    os.makedirs(OUT, exist_ok=True)
    for act in ACTS:
        data = get(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/eng/acts/{act}.xml")
        with open(os.path.join(OUT, f"{act}.xml"), "wb") as f:
            f.write(data)
        print(f"{act}.xml: {len(data)} bytes")
    tree = json.loads(get(f"https://api.github.com/repos/{REPO}/git/trees/{COMMIT}?recursive=1", api=True))
    if tree.get("truncated"):
        raise SystemExit("GitHub tree listing is truncated; the catalog would be incomplete")
    files = sorted(e["path"] for e in tree["tree"]
                   if e["type"] == "blob" and e["path"].endswith(".xml")
                   and e["path"].startswith(("eng/acts/", "eng/regulations/")))
    with open(os.path.join(OUT, "files.json"), "w", encoding="utf-8") as f:
        json.dump({"repo": REPO, "commit": COMMIT, "files": files}, f, indent=0)
    print(f"files.json: {len(files)} English Acts and regulations listed")


if __name__ == "__main__":
    main()
