# Verification: nist-800-53r5

Date: 2026-12-09. Toolchain: Lean 4.23.0. Source: `usnistgov/oscal-content` at commit `f0de6d8d8c059d374f15e0ae07508d82e370fc1d` (catalog version 5.2.0).

## Golden file (step 02)

Written by GPT-6.2-Sol from the raw `catalog.json`, with its own parser, without access to `parse.py` or any output. It recorded three ambiguities in `MODEL.md`:

- R4 did not say whether links on parts count. The adapter ignored 3,713 `assessment-for` links on assessment objectives, a silent drop. Fixed: the adapter lists them in `excluded`, and R4 now says so (error pattern 23)
- R3 and T2: whether inserts in parameter `guidelines` count. They do; R3a now says so. The adapter already counted them
- S2 and T1: two withdrawn controls (`cp-10.3`, `sc-19`) keep a statement note. S2 now says their text is that note

After the fix: 33 of 33 expectations hold.

## Kernel

`Gen/Nist80053r5/Doc_SP800_53r5.lean` proves the exact fault lists over 6,550 references: internal 2 (`ac-2.10` is incorporated into `ac-2_smt.k`, a statement part, and `sa-12` is incorporated into `sr`, a family; neither is a control, so both are faults by `MODEL.md` R5); external none; definition none.

The first emission proved each reference kind in one theorem; the definition-reference theorem alone peaked at 10.7 GB of memory. `tools/emit_lean.py` now proves lists longer than 250 references one chunk at a time and joins them with `resolveFaults_append`. Measured locally: about 142 seconds and 6.5 GB peak for the whole file.

## Not done

The full step-04 structural verification was not run for this example. The golden file covers the recount; the seeded-fault check runs on the shared fixture in `tests/fixture/`, not on this example.
