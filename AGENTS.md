# AGENTS.md

Commands, enforced rules, and layout for this repository. Read `README.md` for scope and `METHOD.md` for the seven-step workflow.

## Commands

- `just check`: run all local checks before every commit
- `just mutate [base]`: run `mutmut` on changed `tools/*.py` files against `base` (default `origin/main`)
- `uv run <script>`: run a Python tool directly (Lean comes from `lean-toolchain` through elan)

## Rule Table

| Rule | Enforced by |
|---|---|
| Regenerate `Gen/`, `Rules/`, and `results/` instead of editing them by hand; commit regenerated files | `.github/workflows/check.yml` (`git status --porcelain -- Gen Rules results` after `just check`) |
| Use `decide` only in Lean proofs; do not use `sorry` or `native_decide` | `just lint-lean` (in `just check` and CI) |
| Keep shared paths (`Corpus/`, `tools/`, `schema/`, `justfile`, `.github/`, `prompts/`, `docs/`, `tests/`, `template/`, `pyproject.toml`) corpus-neutral | `.github/workflows/check.yml` (`just remove-examples && just check`) and `just lint-contracts` (partial: verifies stripped template, derived `template/*` starter files, and prompt paths; corpus-specific logic in shared code is checked in PR review) |
| Do not track two paths that differ only by letter case | `just lint-paths` (in `just check` and CI) |
| Keep `corpus.json` and `golden.json` valid against `schema/corpus.schema.json` and `schema/golden.schema.json` | `just validate`, `just golden`, and `just lint-tools` (in `just check` and CI) |
| Keep `blocks/*.py` valid (keys, rule ID shape, verbatim quotes, override words, definition closure, formulas) | `just check-rules` and `just seeded-faults` (in `just check` and CI) |
| Keep prompts, docs, schemas, `justfile`, and CI aligned (valid recipes, existing shared paths, no local example paths in prompts, schema patterns, step guards) | `just lint-contracts` (in `just check` and CI) |
| Keep Python tools and tests lint-clean and type-checked | `just lint-tools` (`ruff`, `pyright`, `check-jsonschema`, in `just check` and CI) |
| Default new tests to end-to-end tests in `tests/e2e/`; place model and property tests in `tests/model/`; keep shared fixture data in `tests/fixture/`; omit weak unit tests | `just lint-contracts` (rejects test files outside `tests/e2e/` and `tests/model/`), `just test` (in `just check` and CI), and `just mutate` / CI `mutate` job (`mutmut` fails on any surviving mutant in changed `tools/*.py`, on 0 mutants for changed files, or on `# pragma: no mutate` without `# <reason>`; gap: `mutmut` does not report kills per test like Stryker's `coveredBy`/`killedBy`) |
| Update `adapters/<name>/MODEL.md` in the same commit as adapter behavior changes, and add a dated `rulings` entry when changing a golden expectation | Human / PR review (no automated check) |
| Use an independent agent to verify an adapter or judge a rules block; send second-reading judges another model family and only the packet `prompts/06-judge-block.md` names | Human / workflow gate (`METHOD.md`, no automated check) |
| Add each new verified error class to `docs/error-patterns.md` | Human / PR review (no automated check) |
| Write docs and prompts in English, and write a short proposal before adding a rule kind, field, or check | Human / PR review (no automated check) |

## Layout

- `CHARTER.md`: project charter at root; each bundled example keeps its charter in its adapter folder
- `adapters/<name>/`: adapter scripts, `MODEL.md`, `golden.json`, and verification records
- `blocks/<block-id>.py` and `verifications/<block-id>/`: rules data and second readings
- `sources/<corpus-id>/`: committed raw files for unpublished corpora; `src-data/`: gitignored working sources and `corpus.json`
- `tests/e2e/`, `tests/model/`, and `tests/fixture/`: shared end-to-end tests, model tests, and seeded-fault fixture
- `template/`: starter `justfile`, `check.yml`, and `AGENTS.md` installed into derived corpus projects by `just remove-examples` (then deleted)
