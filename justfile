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

# Plant known defects in temporary copies and confirm each is caught
seeded-faults:
    uv run tools/seeded_faults.py

# Everything, from the raw sources to the kernel
check: fetch parse generate check-rules build golden lint-lean seeded-faults
