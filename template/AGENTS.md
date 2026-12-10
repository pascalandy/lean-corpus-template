# AGENTS.md

Commands, enforced rules, and layout for this corpus project. Read `README.md` for scope and `METHOD.md` for the seven-step workflow.

## Commands

- `just check`: run all local checks before every commit
- `uv run <script>`: run a Python tool directly (Lean comes from `lean-toolchain` through elan)

## Rule Table

| Rule | Enforced by |
|---|---|
| Regenerate `Gen/`, `Rules/`, and `results/` instead of editing them by hand; commit regenerated files (unless the source licence forbids it; see `METHOD.md`) | `.github/workflows/check.yml` (`git status --porcelain -- Gen Rules results` after `just check`) |
| Use `decide` only in Lean proofs; do not use `sorry` or `native_decide` | `just lint-lean` (in `just check` and CI) |
| Do not track two paths that differ only by letter case | `just lint-paths` (in `just check` and CI) |
| Keep `corpus.json` and `golden.json` valid against `schema/corpus.schema.json` and `schema/golden.schema.json` | `just validate` and `just golden` (in `just check` and CI) |
| Keep `blocks/*.py` valid (keys, rule ID shape, verbatim quotes, override words, definition closure, formulas) | `just check-rules` and `just seeded-faults` (in `just check` and CI) |
| Keep shared core and tooling (`Corpus/`, `tools/`, `schema/`, `justfile`) unchanged for one corpus; stop and propose a change if new machinery is needed | Human / PR review (`prompts/03-adapter.md`, `docs/rule-shape.md`) |
| Update `adapters/<name>/MODEL.md` in the same commit as adapter behavior changes, and add a dated `rulings` entry when changing a golden expectation | Human / PR review (no automated check) |
| Use an independent agent to verify an adapter or judge a rules block; send second-reading judges another model family and only the packet `prompts/06-judge-block.md` names | Human / workflow gate (`METHOD.md`, no automated check) |
| Add each new verified error class to `docs/error-patterns.md` | Human / PR review (no automated check) |
| Write a short proposal before adding a rule kind, field, or check | Human / PR review (no automated check) |

## Layout

- `CHARTER.md`: project charter at root (scope, names, completion predicate, chosen blocks)
- `adapters/<name>/`: adapter scripts (`fetch.py`, `parse.py`), `MODEL.md`, `golden.json`, and verification records
- `blocks/<block-id>.py` and `verifications/<block-id>/`: rules data and second readings
- `sources/<corpus-id>/`: committed raw files for unpublished corpora; `src-data/`: gitignored working sources and `corpus.json`
- `tests/fixture/`: shared seeded-fault fixture used by `just seeded-faults`; keep it
