# Pipeline: fetch -> parse (corpus.json, validated) -> generate (Gen/)
# -> check-rules (Rules/) -> build (Lean kernel) -> golden -> lint.
# Python runs with uv; Lean is pinned in lean-toolchain.

# nullglob: a glob with no match expands to nothing, so every recipe
# also runs on a project with no adapter, corpus or rules block yet.
set shell := ["bash", "-O", "nullglob", "-euo", "pipefail", "-c"]

# List the recipes
default:
    @just --list

# Download every adapter's raw source into src-data/ (gitignored)
fetch:
    for f in adapters/*/fetch.py; do uv run "$f"; done

# Turn raw sources into src-data/<corpus>/corpus.json, then validate each
parse:
    for f in adapters/*/parse.py; do uv run "$f"; done
    just validate

# Validate every corpus.json against schema/corpus.schema.json
validate:
    for f in src-data/*/corpus.json; do uv run tools/validate_corpus.py "$f"; done

# Write Gen/<Name>/*.lean and results/<corpus>.json from every corpus.json
generate:
    for f in src-data/*/corpus.json; do uv run tools/emit_lean.py "$f"; done

# Check every rules block against its corpus.json and render Rules/*.lean
check-rules:
    uv run tools/check_rules.py blocks/*.py

# Kernel-check the core, every generated document and every rules block
# (git drops an empty Gen/ or Rules/, and lake fails on a missing one)
build:
    mkdir -p Gen Rules
    lake build

# Compare each adapter's output with its hand-written golden.json
golden:
    uv run tools/check_golden.py adapters/*/golden.json

# No sorry, no native_decide in any Lean source. Only grep's exit 1
# (no match) passes: a read error (exit 2) must fail, not pass.
lint-lean:
    mkdir -p Gen Rules
    rc=0; grep -rnE 'sorry|native_decide' --include='*.lean' Corpus Gen Rules Corpus.lean || rc=$?; test "$rc" -eq 1

# No two tracked paths that differ only by case: macOS and Windows see
# them as one folder or one file. Reads the paths git tracks.
lint-paths:
    git ls-files | awk -F/ '{ p = ""; for (i = 1; i <= NF; i++) { p = (i > 1 ? p "/" : "") $i; if (p in seen) continue; seen[p] = 1; k = tolower(p); if (k in first) { print "differ only by case: " first[k] "  " p; bad = 1 } else first[k] = p } } END { exit bad }'

# Cross-file contracts: prompt/doc paths, justfile recipes, schema patterns, step guards
lint-contracts:
    uv run tools/check_contracts.py

# Static checks on shared Python tools, tests, and JSON Schemas
lint-tools:
    uvx ruff check tools tests
    uvx --with jsonschema==4.23.0 --with pytest pyright tools tests
    uvx check-jsonschema --check-metaschema schema/corpus.schema.json schema/golden.schema.json

# Run end-to-end and model tests for the shared tools (corpus-neutral)
test:
    uvx --with pytest --with jsonschema==4.23.0 pytest

# Mutation-test changed Python production files under tools/ against `base`
mutate base="origin/main":
    #!/usr/bin/env bash
    set -euo pipefail
    base="{{base}}"
    if ! git rev-parse --verify --quiet "${base}^{commit}" >/dev/null; then
      echo "mutate: base ref '${base}' not found (pass a valid git ref, e.g. just mutate HEAD)" >&2
      exit 2
    fi
    mapfile -t changed < <(
      {
        git diff --name-only --diff-filter=ACMR "${base}...HEAD" -- 'tools/*.py'
        git diff --name-only --diff-filter=ACMR HEAD -- 'tools/*.py'
        git ls-files --others --exclude-standard -- 'tools/*.py'
      } | { grep -vx 'tools/__init__.py' || true; } | sort -u | while IFS= read -r f; do
        [ -f "$f" ] && printf '%s\n' "$f"
      done
    )
    if [ "${#changed[@]}" -eq 0 ]; then
      echo "mutate: 0 changed Python production files under tools/ (base: ${base}): nothing to mutate"
      exit 0
    fi
    echo "mutate: changed Python production files (${#changed[@]}): ${changed[*]}"
    python3 - "${changed[@]}" <<'PY'
    import re
    import sys

    bad = []
    pragmas = []
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                if re.search(r"#\s*pragma:\s*no mutate\b", line):
                    if not re.search(r"#\s*pragma:\s*no mutate\s+#\s*\S+", line):
                        bad.append(
                            f"{path}:{lineno}: '# pragma: no mutate' requires an inline '# <reason>'"
                        )
                    else:
                        pragmas.append(f"{path}:{lineno}: {line.strip()}")
    if pragmas:
        print(f"mutate: justified '# pragma: no mutate' directives ({len(pragmas)}):")
        for item in pragmas:
            print(f"  {item}")
    if bad:
        for err in bad:
            print(f"ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    PY
    targets=()
    prefixes=()
    for p in "${changed[@]}"; do
      stem="${p#tools/}"
      stem="${stem%.py}"
      targets+=("tools.${stem}.*")
      prefixes+=("tools.${stem}.")
    done
    trap 'rm -rf mutants' EXIT
    rm -rf mutants
    uvx --python 3.13 --with pytest --with jsonschema==4.23.0 mutmut run "${targets[@]}"
    uvx --python 3.13 --with pytest --with jsonschema==4.23.0 mutmut results --all true > mutants/results.txt
    python3 - "${prefixes[@]}" <<'PY'
    import subprocess
    import sys
    from collections import Counter

    prefixes = tuple(sys.argv[1:])
    counts: Counter[str] = Counter()
    by_mod: dict[str, Counter[str]] = {}
    survivors: list[tuple[str, str]] = []
    with open("mutants/results.txt", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if ": " not in line:
                continue
            name, status = line.rsplit(": ", 1)
            if not name.startswith(prefixes):
                continue
            counts[status] += 1
            mod = name.split(".")[1]
            by_mod.setdefault(mod, Counter())[status] += 1
            if status != "killed":
                survivors.append((name, status))
    total = sum(counts.values())
    killed = counts["killed"]
    print(f"mutate: {killed} of {total} mutants killed ({dict(counts)})")
    if total == 0:
        print("ERROR: mutmut reported 0 mutants for changed files", file=sys.stderr)
        sys.exit(1)
    for mod in sorted(by_mod):
        mc = by_mod[mod]
        print(f"  tools/{mod}.py: {mc['killed']}/{sum(mc.values())} killed ({dict(mc)})")
    if survivors:
        print(f"ERROR: {len(survivors)} non-killed mutants:", file=sys.stderr)
        for name, status in survivors:
            print(f"--- {name} [{status}] ---", file=sys.stderr)
            r = subprocess.run(
                [
                    "uvx",
                    "--python",
                    "3.13",
                    "--with",
                    "pytest",
                    "--with",
                    "jsonschema==4.23.0",
                    "mutmut",
                    "show",
                    name,
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            print(r.stdout.strip(), file=sys.stderr)
        sys.exit(1)
    PY

# Plant known defects in temporary copies and confirm each is caught
seeded-faults:
    uv run tools/seeded_faults.py

# Delete the two examples and template-maintenance machinery, then install the
# corpus-project justfile, CI workflow and AGENTS.md to start your own corpus.
# Each deleted path is named explicitly so nothing of yours is touched.
remove-examples:
    rm -rf adapters/canada-justice-xml adapters/nist-oscal \
        blocks/privacy-act-collection-use-disclosure.py blocks/nist-ac-2-account-management.py \
        Gen/CanadaPrivacyAct Gen/CanadaPrivacyAct.lean Gen/Nist80053r5 Gen/Nist80053r5.lean \
        Rules/PrivacyActCollectionUseDisclosure.lean Rules/NistAc2AccountManagement.lean \
        results/canada-privacy-act.json results/nist-800-53r5.json \
        verifications/privacy-act-collection-use-disclosure verifications/nist-ac-2-account-management \
        src-data/canada-privacy-act src-data/nist-800-53r5 \
        tools/check_contracts.py tests/e2e tests/model pyproject.toml
    cp template/justfile justfile
    cp template/check.yml .github/workflows/check.yml
    cp template/AGENTS.md AGENTS.md
    rm -rf template

# Everything, from the raw sources to the kernel
check: lint-paths lint-contracts lint-tools test fetch parse generate check-rules build golden lint-lean seeded-faults
