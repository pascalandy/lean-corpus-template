# Charter: canada-privacy-act example

## The job

2026-12-09. Show the template end to end on one small Canadian federal Act with definitions and internal references, from the official Justice Canada XML to kernel-checked Lean, with one rules block.

## Scope

- In: the consolidated English text of the Privacy Act (R.S.C., 1985, c. P-21), `eng/acts/P-21.xml`, at a pinned commit of `justicecanada/laws-lois-xml`
- In: a catalog of every English federal Act and regulation in that repository, so that external references to other Acts resolve
- In: one rules block, collection, use and disclosure of personal information (ss. 3 in part, 4, 5, 7, 8(1), 8(2))
- Out: the French text (the template's examples are English only); the other 11,000 instruments (the template packages the method, it does not republish lean-canadian-law); the cross-instrument re-attribution heuristic (`MODEL.md`, R5)

## Completion predicate

1. `just check` exits 0 from a fresh clone of the branch
2. `golden.json` was written from the raw XML by an agent other than the adapter's author, and all its expectations hold
3. `Gen/CanadaPrivacyAct/Doc_P_21.lean` states the exact fault lists and the kernel proves them
4. The rules block passes `tools/check_rules.py` and its kernel theorems, and a second reader from another model family has judged every field, with corrections applied and re-judged
5. At least one seeded broken reference and one seeded wrong quote are caught

## Roles

- Adapter and rules author: Claude Opus 5.5 (lead agent)
- Golden author: GPT-6.2-Sol, blind to the adapter and its outputs
- Second reader and re-judges: GPT-6.2-Sol, fresh contexts, packet only

## Gaps

- Not done for this example: the full step-04 structural verification (an independent verifier recount plus a fresh-context judge). See `VERIFICATION.md`
