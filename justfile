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

# Static checks on shared Python tools and JSON Schemas
lint-tools:
    uvx ruff check tools tests
    uvx --with jsonschema==4.23.0 pyright tools
    uvx check-jsonschema --check-metaschema schema/corpus.schema.json schema/golden.schema.json

# Plant known defects in temporary copies and confirm each is caught
seeded-faults:
    uv run tools/seeded_faults.py

# Each path is named, so a second run, or a run in a project with its
# own corpus, deletes nothing of yours.
# Delete the two examples, to start your own corpus
remove-examples:
    rm -rf adapters/canada-justice-xml adapters/nist-oscal \
        blocks/privacy-act-collection-use-disclosure.py blocks/nist-ac-2-account-management.py \
        Gen/CanadaPrivacyAct Gen/CanadaPrivacyAct.lean Gen/Nist80053r5 Gen/Nist80053r5.lean \
        Rules/PrivacyActCollectionUseDisclosure.lean Rules/NistAc2AccountManagement.lean \
        results/canada-privacy-act.json results/nist-800-53r5.json \
        verifications/privacy-act-collection-use-disclosure verifications/nist-ac-2-account-management \
        src-data/canada-privacy-act src-data/nist-800-53r5

# Everything, from the raw sources to the kernel
check: lint-paths lint-contracts lint-tools fetch parse generate check-rules build golden lint-lean seeded-faults
