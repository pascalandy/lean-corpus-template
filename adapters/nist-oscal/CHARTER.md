# Charter: nist-800-53r5 example

## The job

2026-12-09. Show the template end to end on a standard rather than a law: the NIST SP 800-53 rev5 control catalog in OSCAL JSON, to kernel-checked Lean, with one rules block.

## Scope

- In: the whole catalog (20 families, 1,196 controls and enhancements, 182 withdrawn), one document, at a pinned commit of `usnistgov/oscal-content`
- In: control links (`related`, `required`, `incorporated-into`, `moved-to`) as internal references, `reference` links to back-matter resources as external references, parameter inserts as definition references
- In: one rules block, AC-2 Account Management (items a to l, enhancements AC-2(1) and AC-2(3))
- Out: guidance and assessment parts (`MODEL.md`, T2), baselines and profiles, parameter values (organisation-defined)

## Completion predicate

1. `just check` exits 0 from a fresh clone of the branch, within the memory of a standard CI runner
2. `golden.json` was written from the raw JSON by an agent other than the adapter's author, and all its expectations hold
3. `Gen/Nist80053r5/Doc_SP800_53r5.lean` states the exact fault lists and the kernel proves them
4. The rules block passes `tools/check_rules.py` and its kernel theorems, and a second reader from another model family has judged every field, with corrections applied and re-judged

## Roles

- Adapter and rules author: Claude Opus 5.5 (lead agent)
- Golden author: GPT-6.2-Sol, blind to the adapter and its outputs
- Second reader and re-judges: GPT-6.2-Sol, fresh contexts, packet only

## Gaps

- Not done for this example: the full step-04 structural verification. See `VERIFICATION.md`
