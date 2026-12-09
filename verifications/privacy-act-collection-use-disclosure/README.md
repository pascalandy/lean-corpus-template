# Verification record: privacy-act-collection-use-disclosure

Block: Privacy Act (P-21), ss. 3 (government institution, personal information), 4, 5(1), 5(2), 5(3), 7, 8(1), 8(2). Data: `blocks/privacy-act-collection-use-disclosure.py`. Rendered: `Rules/PrivacyActCollectionUseDisclosure.lean`.

Drafter: Claude Opus 5.5. Every reading: GPT-6.2-Sol via Codex, a different model family, fresh context, packet only (the rules file, the provision text from `corpus.json`, `docs/rule-shape.md`; for re-judges also the previous verdicts and the drafter's dispositions). The readers were not told the drafter's model family.

## Final state

- 9 rules: 2 definitions, 3 prohibitions or duties on collection, 1 application gate, 1 use prohibition, 1 disclosure prohibition, 1 disclosure permission
- 3 override edges: 2 resolve inside the block (5(3) to 5(1) and 5(2), exception), 1 marked unencoded (8(2) subject to "any other Act of Parliament")
- Kernel theorems: ids unique, sections exist, provisions match sections, quotes present, overrides resolve, definition links resolve, 2 combination edges
- Named gaps: the schedule's list of institutions, section 83 of the Financial Administration Act, the inclusions and exclusions of "personal information", the definition of "administrative purpose", paragraphs 8(2)(b) to (m), subsections 8(3) to 8(8)

## Readings and corrections

| Run | File | Judged | Findings | Disposition |
|---|---|---|---|---|
| Draft | `draft-rules.py` | | | |
| Reading 1 | `reading-1-gpt-6.2-sol.json` | 81 fields, 9 rules | 11: kind 1 wrong; statement 3 missing, 2 contestable; conditions 1 missing; overrides 1 wrong, 2 missing; defLinks 1 missing | 9 sustained and fixed, 2 dismissed (`dispositions-1.md`) |
| Reading 2 | `reading-2-gpt-6.2-sol.json` | every reading-1 finding, 10 changed fields | 8 fixed, 1 not fixed, 2 dismissals upheld; 1 new defect; 1 condition still missing | 3 sustained and fixed (`dispositions-2.md`) |
| Reading 3 | `reading-3-gpt-6.2-sol.json` | the 3 open items, 19 fields of the two changed rules, the whole block for new defects | 3 fixed, 19 of 19 fields ok, 0 new defects | clean |

Corrections applied, by field: kind 1, statement 5, conditions 2, overrides 2, defLinks 1. Total 11 field corrections over two fix cycles. Dismissals upheld: 2.

What the readings caught, in short:

- PA-5-3 was drafted as an exemption; it is an application gate (error pattern 13)
- PA-5-3 lacked its definition links (error pattern 17)
- Gaps were marked in conditions or edge notes instead of statements
- PA-8-1: "except in accordance with this section" was drafted as an exception edge to 8(2). Reading 1 found the edge too narrow; reading 2 ruled it is a carve-out of 8(1) itself, which `docs/rule-shape.md` (clarified during this run) puts in conditions (error pattern 18)
- The two dismissed findings asked for edges from 5(1) and 7 to 8(2). Both are carve-outs of the rule itself; reading 2 upheld the dismissal

## Checks

```
$ uv run tools/check_rules.py blocks/privacy-act-collection-use-disclosure.py
privacy-act-collection-use-disclosure: 9 rules, 3 override edges (2 resolve inside the block, 1 marked unencoded)
privacy-act-collection-use-disclosure: all quote, override-words, section, provision, defLink and formula checks pass
```

`lake build` checks the rendered file; `just check` exits 0.

## Not checked

The French text; other Acts the provisions cite; case law; versions after the pinned source commit.
