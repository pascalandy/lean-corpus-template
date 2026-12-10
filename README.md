# lean-corpus-template

Turn any corpus a project must comply with into Lean 4 data with kernel-checked checks. A corpus can be federal, provincial or municipal law, regulations, a standard such as NIST SP 800-53, internal policies, or project requirements.

You write two things for a new corpus: (A) an adapter that turns the raw source into `corpus.json`, and (F) rule blocks. Everything else is shared: the schema, the validator, the Lean core, the generator, the rules checker, the golden check, the seeded-fault check, and CI.

## Credits

This template packages the method of [lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) by Richardson Dackam (MIT), and its provincial siblings [lean-ontario-law](https://github.com/richardsondx/lean-ontario-law) and [lean-alberta-law](https://github.com/richardsondx/lean-alberta-law). The Lean core, the generator's position-form proofs, the rules layer, the rule-shape contract, the judge procedure and the error-pattern library are ported from that work with neutral names. [`NOTICE`](NOTICE) lists each derived file.

The method itself comes from Lexifina: [lean-us-law](https://github.com/lexifina/lean-us-law) and the write-up [Logical errors in US law](https://lexifina.com/blog/logical-errors-in-us-law).

## What it does

```
raw source ──adapter──▶ corpus.json ──emit_lean──▶ Gen/<Name>/*.lean ──lake build──▶ reference theorems
 (XML, JSON,  (A)       (schema-validated)         (data + exact fault lists)       proved by the kernel
  HTML, ...)                │
                            └──check_rules──▶ Rules/<Block>.lean ──lake build──▶ rule theorems
             blocks/<block>.py (F)  quotes checked verbatim against corpus.json
```

For each document, the kernel proves its exact list of faults: internal references that point at no section, external references that name no known document, and definition references to terms the document does not define. A theorem states the list; `decide` proves it. There is no `sorry` and no `native_decide` anywhere.

A rules block encodes provisions as typed records (nine rule kinds, five override kinds, exact amounts). The checker confirms every quote is a verbatim substring of the source text; the kernel proves the block's internal facts (ids unique, sections exist in the generated document, overrides resolve, definition links resolve). A second reader from another model family then judges each field against the text.

## Quick start

Prerequisites: [uv](https://docs.astral.sh/uv/), [just](https://just.systems), and [elan](https://lean-lang.org/install/) (the Lean version comes from `lean-toolchain`).

```sh
just check     # fetch, parse, validate, generate, check rules, lake build, golden, lint, seeded faults
```

The first run downloads the Lean toolchain and both example sources (about 11 MB). The NIST example takes about two and a half minutes to kernel-check and needs about 7 GB of memory.

## Start your own corpus

Give a coding agent (Claude, Codex, or another) the prompt in [`prompts/start.md`](prompts/start.md) and your corpus: links to the raw source, or the files. Nothing else: the agent works out what the corpus is from the source. It creates your repository from this template and runs the method. It stops at three gates for your decisions. You do not need to know Lean.

By hand:

1. Create a repository from this template: "Use this template" on GitHub, or `gh repo create <name> --template pascalandy/lean-corpus-template --private --clone`
2. Run `just remove-examples`, then `just check`. This removes the bundled examples and template-maintenance checks (`tools/check_contracts.py`, `tests/e2e/`, `tests/model/`, `just mutate`) and installs the corpus-project `justfile`, CI workflow and `AGENTS.md`
3. Replace this README with your project's own and review `AGENTS.md`. Keep `LICENSE` and `NOTICE`: they carry the MIT notices and the credits
4. Follow [`METHOD.md`](METHOD.md), one prompt from [`prompts/`](prompts/) per step

## The two examples

| | canada-privacy-act | nist-800-53r5 |
|---|---|---|
| Source | Justice Canada LIMS XML, `P-21.xml` | NIST OSCAL JSON catalog |
| Licence | Open Government Licence - Canada; not an official version | US government work |
| Documents | 1 (Privacy Act), catalog of 5,874 federal Acts and regulations | 1 (whole catalog), 202 back-matter resources |
| Sections | 91 | 1,196 controls and enhancements (182 withdrawn) |
| References | 99 (2 internal, 71 external, 26 definition) | 6,550 (4,427 internal, 838 external, 1,285 definition) |
| Proved faults | 21 (1 external `gazette`, 20 terms defined in other Acts) | 2 (links to a statement part and to a family, not to a control) |
| Rules block | collection, use and disclosure (ss. 3, 4, 5, 7, 8): 9 rules | AC-2 Account Management: 14 rules |
| Golden | 36 of 36 hold | 33 of 33 hold |

Each example lives in its own adapter folder with its assumptions register (`MODEL.md`), its golden file (`golden.json`, written from the raw source by an independent agent), its charter and its verification record. Fault counts come from `results/<corpus>.json`.

## Layout

```
Corpus/Basic.lean        structural types and reference checks        (shared)
Corpus/Rules.lean        rule types and decidable checks              (shared)
schema/                  corpus.schema.json                           (shared)
tools/                   validate, emit_lean, check_rules, check_golden, seeded_faults (shared)
prompts/                 start.md, then one prompt per method step    (shared)
docs/                    rule shape, judge procedure, error patterns  (shared)
tests/fixture/           the corpus the seeded faults run on; keep it (shared)
template/                starter justfile, CI and AGENTS.md for derived projects (removed by `just remove-examples`)
adapters/<name>/         fetch.py, parse.py, MODEL.md, golden.json    (per corpus: A)
blocks/<block>.py        rule data                                    (per corpus: F)
Gen/, Rules/, results/   generated, committed                         (per corpus)
verifications/<block>/   second readings and corrections              (per corpus)
src-data/                raw sources and corpus.json                  (gitignored)
```

## What is proved and what is not

- Proved by the kernel: each document's exact fault lists, from the generated data; each rules block's internal facts
- Checked by Python: the schema, duplicate `(ctx, label)` section identities (reported in `results/<corpus>.json` rather than aborting validation), quotes and override words against the source text, the golden expectations, the seeded faults
- Not proved: that the adapter reads the source correctly (the golden file and an independent verifier test that), and that a rule means what the provision means (the cross-family second reading measures that)

## Target scale and scope

This template targets focused corpora: roughly 1 to 50 documents, including very large single documents such as NIST SP 800-53 (6,550 references) or a full tax statute, handled through chunked Lean proofs (`resolveFaults_append`). Multi-thousand-document sharding across separate sequential builds and bilingual divergence comparison (as in `lean-canadian-law`'s 11,748 English/French federal instruments) are out of scope here. See [`METHOD.md`](METHOD.md) for optional formula-checking layers available upstream if a corpus uses computed formulas.

## A possible later layer: compliance

This template stops at formalising the corpus. Checking whether a project satisfies a requirement, with evidence, is a natural next layer on top of the rules: a project's facts as data, and theorems that link each rule to its evidence. It is not built here.

## Licence

MIT, see [`LICENSE`](LICENSE). The example sources keep their own terms, stated above and in each `corpus.json`.
