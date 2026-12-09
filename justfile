# Pipeline: fetch -> parse (corpus.json, validated) -> generate (Gen/)
# -> check-rules (Rules/) -> build (Lean kernel) -> golden -> lint.
# Python runs with uv; Lean is pinned in lean-toolchain.

set shell := ["bash", "-euo", "pipefail", "-c"]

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
    uv run tools/check_rules.py rules/*.py

# Kernel-check the core, every generated document and every rules block
build:
    lake build

# Compare each adapter's output with its hand-written golden.json
golden:
    uv run tools/check_golden.py adapters/*/golden.json

# No sorry, no native_decide in any Lean source
lint-lean:
    ! grep -rnE 'sorry|native_decide' --include='*.lean' Corpus Gen Rules Corpus.lean

# Plant known defects in temporary copies and confirm each is caught
seeded-faults:
    uv run tools/seeded_faults.py

# Everything, from the raw sources to the kernel
check: fetch parse generate check-rules build golden lint-lean seeded-faults
