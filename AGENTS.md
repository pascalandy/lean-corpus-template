# AGENTS.md

How to change and run this repository. `README.md` says what it is; `METHOD.md` says how a corpus goes from source to Lean.

## Run

- `just check` runs everything from the raw sources: fetch, parse, validate, generate, check rules, `lake build`, golden, lint, seeded faults. It must exit 0 before any commit
- CI runs `just check`, then fails if `git status --porcelain -- Gen Rules results` prints anything: commit regenerated files, new ones included, with the change that caused them
- Python runs with `uv run <script>` (each script carries its own inline header). Lean comes from `lean-toolchain` through elan

## Rules

- Never edit `Gen/`, `Rules/` or `results/` by hand. Change the adapter, the rules data or the tool, then regenerate
- Never use `sorry` or `native_decide`. Proofs are `decide` only (`just lint-lean` enforces it)
- Shared parts (`Corpus/`, `tools/`, `schema/`, `justfile`, `.github/`) must stay corpus-neutral. A change that only one corpus needs belongs in its adapter or its rules file
- A change to an adapter's behaviour changes its `MODEL.md` in the same commit. A changed golden expectation needs a dated entry in the golden file's `rulings`
- The author of an adapter or a rules block does not verify or judge it (`METHOD.md`, three guards). Second readings go to a separate agent, ideally from another model family, with only the packet `prompts/06-judge-block.md` names
- A new verified finding becomes an entry in `docs/error-patterns.md`
- Docs and prompts are in English
- Keep it small: add machinery only when a real corpus needs it, and write a short proposal first for a new rule kind, field or check

## Where things live

- `CHARTER.md` at the root: the project's charter. Its Names section gives the names the prompts use. Each example keeps its own charter in its adapter folder, because the template holds two corpora
- `adapters/<name>/`: `fetch.py`, `parse.py`, `MODEL.md`, `golden.json`, `verification-report.md`, `VERIFICATION.md`
- `blocks/<block-id>.py`: one rules block; `verifications/<block-id>/`: its readings
- `src-data/`: raw sources and `corpus.json` files, gitignored
- `sources/<corpus-id>/`: the files of a corpus published nowhere, committed; its `fetch.py` copies them into `src-data/`
- `tests/fixture/`: a tiny corpus, golden file and rules block that `tools/seeded_faults.py` plants its faults in; shared, never deleted
