# The judge: how encoded rules are verified

Adapted from `docs/lawyer-agent.md` of [lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) (MIT), with "law" generalised to "corpus". No human sign-off is assumed. The verification a domain expert would do is done by agents working to this procedure, inside a stack of cheaper mechanical layers, and the stack's effectiveness is measured (seeded faults, recorded correction counts), not asserted.

The reviewer of record for a run is the run itself: role, model family and version, date, and the source version checked against.

## Roles

A judge verifies. It never drafts the rules it judges and never fixes what it finds. Fixes go back to the drafter; a new judge run re-judges the changed fields.

- **Second reading**: a fresh agent, possibly the drafter's model family. A same-family run is labelled as such
- **Cross-family judging**: an agent from a different model family than the drafter, blind to the drafter's reasoning. A model judging its own family's output flags far less than an independent one
- **Adversarial reading**: an agent briefed only with `docs/error-patterns.md` and told to break the encoding
- **Adjudication**: a further agent, from another family, deciding an escalation on the quoted evidence

## The layers

| Layer | What | Where |
|---|---|---|
| 0 Mechanical and kernel | quotes and override words verbatim; sections and provision shapes; kernel theorems; golden files | `tools/check_rules.py`, `lake build`, `tools/check_golden.py` |
| 1 Seeded faults | known defects planted in copies; each layer must catch its class | `tools/seeded_faults.py` |
| 2 Golden fact patterns | for blocks that compute: worked cases, including boundary values, proved by evaluation in Lean | a block's `theorems` |
| 3 Second reading | the procedure below, over every field of every rule | `prompts/06-judge-block.md` |
| 4 Cross-family judging | the same, from another model family | `prompts/06-judge-block.md` |
| 5 Adjudication | escalations decided on quoted evidence; unresolved ones stay marked contestable | a further run |

## The packet

One folder per run, assembled mechanically: the rules file; the full text of every provision the block encodes, copied from `corpus.json`; `docs/rule-shape.md`; and for a re-judge, the earlier verdicts and the drafter's dispositions. Knowledge from model memory is not admissible: if it is not in the packet, it does not exist for the run.

## Procedure

1. State the source version the packet was built from
2. Field by field, in a fixed order per rule: kind, actor, statement, conditions, amounts, formula, overrides, quote, defLinks, designations. Write each verdict before moving on
3. Operative-phrase accounting: list each provision's operative phrases (floor words, extent limits, carve-outs, qualifiers) and name the field that carries each. An unaccounted phrase is a defect
4. Edge direction: every override edge sits on the provision that contains its words and points the way the words point
5. Definitions: every term a rule relies on is linked or named as a gap; check the scope words
6. Boundaries: for a formula, check it one unit past each threshold, not only at the golden points
7. Gap calls: what the meaning needs and the packet cannot supply is recorded as a gap call. A gap call is a successful output
8. Escalations: a genuine two-readings case is escalated with both readings and their quoted bases. Picking a side silently is not allowed
9. Close the run with the record below, including what was not checked

## Output

Per rule: each field's verdict (`ok`, `wrong`, `missing`, `contestable`) with a one-to-three-sentence reason. A `wrong` or `contestable` verdict quotes the packet; a verdict without its quote does not count. Then gap calls, escalations, and a `notChecked` list (other documents, values set by someone else, case law, versions after the pinned source).

The drafter files the raw verdicts, the dispositions (each finding fixed, or dismissed with a written reason) and the correction counts in `verifications/<block-id>/`.

## Failure modes and guards

- **Invented authority**: packet-only authority, every quote in a verdict must exist in the packet
- **Premise acceptance**: the encoding is presented as a claim to test; phrase accounting forces a reading against the text
- **Same-family leniency**: cross-family by construction, blind to earlier reasoning
- **Fluency as evidence**: a purpose argument without a quoted basis goes back for rework
- **Over-flagging**: a run that marks everything contestable fails the same way as one that catches nothing
- **Absence of a finding read as a finding of absence**: the `notChecked` list is mandatory and travels with the block

## When a block is done

Layers 0 to 3 recorded clean, Layer 4 recorded (or waived with a stated reason), and every escalation either fixed or carried as a marked contestable point. "Done" always travels with what was not checked.
