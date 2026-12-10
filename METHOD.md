# The method

Seven steps take a corpus from its raw source to kernel-checked Lean. Each step has a prompt in `prompts/` for any coding agent that can run shell commands and edit files (Claude, Codex, or another). [`prompts/start.md`](prompts/start.md) runs them all from the corpus alone. To run one step by hand, copy its prompt: the corpus and adapter names in angle brackets come from the Names section of `CHARTER.md`. You do not need to know Lean. The agent does not need to know this project: each prompt says what to read.

The method is Richardson Dackam's, from [lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) and its provincial siblings, which follow Lexifina's [lean-us-law](https://github.com/lexifina/lean-us-law). This file generalises it from "law" and "Act" to "corpus" and "document".

## Three guards that apply to every step

- **Author, verifier and judge are different agents.** The agent that writes an adapter or a rules block never verifies it. A verifier works from the raw source, not from the author's outputs. A judge works in a fresh context, ideally from another model family, blind to the author's reasoning
- **Gaps are marked, never hidden.** A rule that encodes part of a provision says so in its statement. An external target outside the corpus stays a visible fault or an unencoded edge
- **Nothing is dropped silently.** Material an adapter sets aside goes in `excluded` with a reason and is counted. A step that cannot be done stops and reports where and why; nobody weakens a check to make it pass

## The steps

| Step | What it produces | Prompt |
|---|---|---|
| 00 Charter | `CHARTER.md`: the goal, the scope, and a completion predicate that a verifier can check | [prompts/00-charter.md](prompts/00-charter.md) |
| 01 Read the source | `adapters/<name>/MODEL.md`: the assumptions register, every modelling choice declared | [prompts/01-read-source.md](prompts/01-read-source.md) |
| 02 Golden cases | `adapters/<name>/golden.json`: expected outcomes written by hand from the raw source, before generation, by another agent | [prompts/02-golden.md](prompts/02-golden.md) |
| 03 Adapter | `adapters/<name>/fetch.py` and `parse.py`, writing `src-data/<corpus>/corpus.json`; then `Gen/` | [prompts/03-adapter.md](prompts/03-adapter.md) |
| 04 Structural verification | `adapters/<name>/VERIFICATION.md`: an independent verifier attacks each assumption, then a fresh-context judge rules | [prompts/04-verify.md](prompts/04-verify.md) |
| 05 Rules block | `blocks/<block>.py` and `Rules/<Block>.lean`, with a cross-family second reading | [prompts/05-rules-block.md](prompts/05-rules-block.md) |
| 06 Judge a block | `verifications/<block>/`: verdicts from another model family | [prompts/06-judge-block.md](prompts/06-judge-block.md) |

The prompts point at the two examples as reference reading by their URLs in [the upstream template](https://github.com/pascalandy/lean-corpus-template/tree/main), so they still work after `just remove-examples` deletes the local copies.

Steps 00 to 04 build the structural layer once per corpus. Steps 05 and 06 repeat for each rules block.

## What you write and what is shared

Per corpus you write only:

- **(A) the adapter**: `adapters/<name>/fetch.py` downloads the raw source into `src-data/<corpus>/`, and `parse.py` writes `src-data/<corpus>/corpus.json` in the shape of `schema/corpus.schema.json`
- **(F) rule blocks**: `blocks/<block>.py`, plain Python data in the shape of `docs/rule-shape.md`

Plus the records the method asks for: `MODEL.md`, `golden.json`, `CHARTER.md`, `VERIFICATION.md` and `verifications/`. The justfile, the tools, the Lean core and CI find adapters and blocks by their folders; nothing shared changes.

## The commands

```sh
just fetch         # every adapters/*/fetch.py
just parse         # every adapters/*/parse.py, then validate every corpus.json
just generate      # Gen/<Name>/*.lean and results/<corpus>.json
just check-rules   # check every blocks/*.py and render Rules/*.lean
just build         # lake build: the kernel checks everything
just golden        # every adapters/*/golden.json
just check         # all of the above, plus the sorry/native_decide lint and the seeded faults
```

## The shape of corpus.json

A corpus is a list of documents. A document has sections, definitions and references. A section's identity is its context plus its label, because numbering can restart (a schedule restarts at 1; a control family has its own numbers). Duplicate `(ctx, label)` pairs in a source are valid input (real statutes sometimes carry drafting duplicates): `tools/emit_lean.py` records them under `duplicates` in `results/<corpus>.json`, and `golden.json` can assert them with `duplicates`. A reference is internal (target: a section label of the same document), external (target: a document id in the corpus index) or definition (target: a term defined in the same document). The corpus index is the document ids followed by an optional `catalog` of other documents the corpus recognises without carrying their content (the Canadian example lists every federal Act and regulation; the NIST example lists its back-matter resources).

Choose documents so that the references you care about are checked. The NIST example keeps the whole catalog as one document, so a `related` link from one family to another is internal and the kernel checks that the target control exists.

## Sources without tagged references

Both examples have references tagged in the source (XML elements, OSCAL links). Many sources do not: HTML or PDF text where "subsection 2 (1)" is only words. lean-ontario-law and lean-alberta-law handle that case. Their method, in short:

- Extract references with patterns, and declare each pattern in `MODEL.md` (which citation forms count, which do not, and why)
- Measure the extractor's precision instead of asserting it: draw a stratified random sample of found citations with a fixed seed (per language and reference kind, about 40 each), have someone who did not write the extractor judge each one in context, and publish the score. See `tools/precision.py` in lean-ontario-law
- Write the golden file from the raw text by hand, counting citations by the declared rules. Recall is what the golden file measures: a citation the patterns miss shows up as a missing reference
- Keep classes that read like references but are not (set fines and fees in tables, amendment history, editorial notes) in their own excluded class, so the main classes stay clean

## When not to commit Gen/

`Gen/` is committed by default: readers can browse it, and CI checks that a fresh regeneration matches it byte for byte. Do not commit it when the source licence forbids derivative works or redistribution. Quebec's laws, for example, are published under CC-BY-NC-ND. In that case:

1. Add `Gen/`, `Rules/` and `results/` to `.gitignore`. Leave CI as it is: its check of the committed generated files skips ignored files, so it passes
2. Commit only your adapter, rules data, `MODEL.md` and `golden.json`. They contain no source text beyond short quotes; check the licence for quotes too
3. Others regenerate locally with `just fetch parse generate check-rules build`, from the source under its own terms

## Kernel limits

Large documents are expensive in the kernel. The core keeps two choices from lean-canadian-law that make them fit:

- **Position form.** Each reference carries the position of its target in the list it must be found in. The kernel checks one list lookup and one string comparison per reference, instead of searching the list
- **Chunks.** `tools/emit_lean.py` cuts long lists into definitions of at most 250 items, and proves a document with more than 250 references of one kind one chunk at a time, then joins the chunk theorems with `resolveFaults_append`. Kernel memory is per declaration, so this caps the peak. The full NIST catalog (6,550 references) checks in about two and a half minutes at about 6.5 GB

If a corpus is still too heavy, split it into several documents along a boundary that references rarely cross, and record the choice in `MODEL.md`. This template emits one Lean file per document and checks them in a single `lake build`, which fits focused corpora (roughly 1 to 50 documents, including very large single documents). Multi-thousand-document sharding and bilingual divergence comparison (as in `lean-canadian-law`) are outside the template's scope.

## Formula checks available upstream

If a rules block encodes computed expressions (`formula` in `blocks/<block>.py`) and outgrows hand-written golden `theorems`, `lean-canadian-law` ships four further verification layers that are deliberately left out here until a corpus needs them:

- Universal range proofs over typed formulas ([Properties.lean](https://github.com/richardsondx/lean-canadian-law/blob/main/CaLaw/Rules/Properties.lean))
- Mechanically generated boundary test suites ([boundary.py](https://github.com/richardsondx/lean-canadian-law/blob/main/tools/boundary.py))
- Comparator direction checks against the source text ([comparators.py](https://github.com/richardsondx/lean-canadian-law/blob/main/tools/comparators.py))
- Trigger and number accounting scans ([accounting.py](https://github.com/richardsondx/lean-canadian-law/blob/main/tools/accounting.py))
