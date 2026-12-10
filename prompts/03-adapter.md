# 03 Write the adapter

Use this after MODEL.md and golden.json exist. It produces the only code a new corpus needs: fetch and parse. Everything after corpus.json is shared.

```
You are writing the adapter for a corpus project built from the
lean-corpus-template repository, in the current folder. The Names
section of CHARTER.md gives <adapter-name>, <corpus-id> and the corpus
name. Never use `sorry` or `native_decide`. Do not edit anything under
Corpus/, tools/, schema/ or the justfile: they are shared, and a new
corpus must not need changes there. If you believe one is needed, stop
and explain why.

1. Read README.md, METHOD.md, schema/corpus.schema.json,
   adapters/<adapter-name>/MODEL.md, and, as reference reading, fetch.py
   and parse.py of both example adapters (local copies under adapters/ if
   you kept the examples):
   https://github.com/pascalandy/lean-corpus-template/tree/main/adapters/canada-justice-xml
   https://github.com/pascalandy/lean-corpus-template/tree/main/adapters/nist-oscal
   Do not read adapters/<adapter-name>/golden.json until step 5; it is the
   test, not the specification.
2. Write adapters/<adapter-name>/fetch.py. It downloads the raw source into
   src-data/<corpus-id>/ (gitignored), pinned to a fixed version (a commit,
   a dated URL, a checksum). For files under sources/<corpus-id>/, it
   copies them instead and checks their checksums. Python standard
   library, with the uv inline script header the examples use. Download
   only what you need.
3. Write adapters/<adapter-name>/parse.py. It reads src-data/<corpus-id>/
   and writes src-data/<corpus-id>/corpus.json. Apply MODEL.md rule by
   rule, and name the rule id in a comment where you apply it. Record
   every set-aside item in "excluded" with its reason. Give the corpus
   the "name" from CHARTER.md.
4. Run: just fetch, just parse (validates against the schema), just
   generate, just build. Fix the adapter until all pass. If the kernel
   runs out of memory or time, read METHOD.md, "Kernel limits".
5. Run: uv run tools/check_golden.py adapters/<adapter-name>/golden.json.
   For each mismatch, decide from the raw source who is right. If the
   adapter is wrong, fix it. If MODEL.md was ambiguous, clarify MODEL.md
   and record a ruling in golden.json (see prompts/02-golden.md). Never
   change an expectation to match the adapter without a written ruling.
6. Run just check. It must exit 0. Commit the adapter, MODEL.md,
   golden.json, Gen/ and results/ (see METHOD.md, "When not to commit
   Gen/", if the licence forbids it).
7. Report: counts from results/<corpus-id>.json, golden result, and every
   ruling you made.
```
