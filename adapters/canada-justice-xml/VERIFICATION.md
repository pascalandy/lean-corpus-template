# Verification: canada-privacy-act

Date: 2026-12-09. Toolchain: Lean 4.23.0. Source: `justicecanada/laws-lois-xml` at commit `855cdfc65207a6906c414e09a77d7f93267c5356`.

## Golden file (step 02)

Written by GPT-6.2-Sol from the raw `P-21.xml` and the repository file list, with its own parser, without access to `parse.py` or any output. It recorded three ambiguities in `MODEL.md`.

First run of `tools/check_golden.py`: 34 of 36 expectations held. Both mismatches were real:

- `excludedCounts.related-or-not-in-force`: expected 71, got 59. `MODEL.md` B4 said terms inside set-aside material are listed in `excluded`; the adapter excluded them without listing them. Fixed in the adapter (error pattern 22)
- `body:3` subdivisions: the adapter emitted `contdef:` for a `ContinuedDefinition`; the golden author left it out because B2 pointed at a code list it could not read. `MODEL.md` B2 now enumerates the elements, and the golden file records the ruling (error pattern 21)

After the fix and the ruling: 36 of 36 hold.

## Kernel

`Gen/CanadaPrivacyAct/Doc_P_21.lean` proves the exact fault lists: internal none; external 1 (`body:70.1` cites `gazette`, which is not a chapter); definition 20 (terms the Privacy Act uses but defines in other Acts, a fault by the local-scope design of `MODEL.md` D2). It builds in about 6 seconds.

## Seeded faults

`tools/seeded_faults.py` runs on this example: a broken internal reference and a wrong reference position in the generated data (kernel), a broken reference in `corpus.json` (golden), a one-word change in a rule quote (checker), and a rule section the document lacks (kernel). 5 of 5 caught.

## Not done

The full step-04 structural verification (an independent verifier's recount and assumption attack, then a fresh-context judge) was not run for this example. The golden file, written independently from the raw source, covers the recount for this one Act; `MODEL.md` lists the rules no golden case tests (C3, L1, L3).
