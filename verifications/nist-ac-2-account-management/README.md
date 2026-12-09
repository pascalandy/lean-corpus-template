# Verification record: nist-ac-2-account-management

Block: NIST SP 800-53 rev5, AC-2 Account Management, items a to l, enhancements AC-2(1) and AC-2(3). Data: `blocks/nist-ac-2-account-management.py`. Rendered: `Rules/NistAc2AccountManagement.lean`.

Drafter: Claude Opus 5.5. Every reading: GPT-6.2-Sol via Codex, a different model family, fresh context, packet only (the rules file, the statement text from `corpus.json`, `docs/rule-shape.md`; for re-judges also the previous verdicts and the drafter's dispositions). The readers were not told the drafter's model family.

## Final state

- 14 rules, all duties, one per statement item a to l and one per enhancement
- No override edges: the encoded statements contain no override words
- Kernel theorems: ids unique, sections exist (against the 1,196 labels of the generated catalog), provisions match sections, quotes present, overrides resolve, definition links resolve
- Named gaps: every organisation-defined parameter value, in the statement of each rule that depends on it

## Readings and corrections

| Run | File | Judged | Findings | Disposition |
|---|---|---|---|---|
| Draft | `draft-rules.py` | 11 rules | | |
| Reading 1 | `reading-1-gpt-6.2-sol.json` | 99 fields, 11 rules | statement 6 wrong; conditions 6 contestable; block: items d, h, i omitted with no gap marker; ids lack the provision form | all sustained and fixed except the id finding, dismissed (`dispositions-1.md`) |
| Reading 2 | `reading-2-gpt-6.2-sol.json` | every reading-1 finding, 120 fields of changed and new rules | 16 fixed, 0 not fixed; id dismissal rejected; conditions 5 missing; 6 new defects (the id pattern repeated on the three new rules, and the 5 missing conditions) | all sustained and fixed (`dispositions-2.md`) |
| Reading 3 | `reading-3-gpt-6.2-sol.json` | the 9 open items, 69 fields including all 14 ids | 9 fixed, 69 of 69 ok, 0 new defects | clean |

Corrections applied, by field: statement 6, conditions 11, id 14. Coverage: 3 rules added (items d, h, i). Dismissals upheld: none (the one dismissal was rejected and then fixed).

What the readings caught, in short:

- Parameter glosses written from knowledge of the catalog, not from the packet text (error pattern 19)
- Three statement items skipped with no gap marker (error pattern 20)
- Moving the parameter gaps into statements dropped constraints from conditions, which reading 2 caught
- Rule ids that did not follow the contract's id form

## Checks

```
$ uv run tools/check_rules.py blocks/nist-ac-2-account-management.py
nist-ac-2-account-management: 14 rules, 0 override edges (0 resolve inside the block, 0 marked unencoded)
nist-ac-2-account-management: all quote, override-words, section, provision, defLink and formula checks pass
```

`lake build` checks the rendered file; `just check` exits 0.

## Not checked

Parameter descriptions and allowed values; guidance and assessment text; other controls and baselines; versions after the pinned source commit.
