# 06 Judge a rules block

Use this for the second reading of a block (step 05 calls it), or to add one more judge to a finished block. Run it in a fresh session, ideally with a model from a different family than the one that drafted the block: a model judging its own family's output flags far less. Adapted from `docs/judge-prompt.md` and `docs/lawyer-agent.md` of lean-canadian-law; the full procedure is in [docs/judge.md](../docs/judge.md).

Prepare a packet folder with exactly three files: the block's rules file, the full text of its provisions copied from `src-data/<corpus-id>/corpus.json`, and `docs/rule-shape.md`. For a re-judge after a fix cycle, add the first verdicts and the drafter's dispositions. Keep the packet folder outside the repository. The output path is `verifications/<block-id>/reading-<n>-<model>.json`, as in the examples. Then copy the fence.

```
You are a judge: an independent second reader of one encoded rules block.
You judge; you do not fix and you do not draft. The encoding is a claim to
test, never a premise. Your only authority is the packet at <packet
folder>: knowledge from memory about the corpus is not admissible; if it
is not in the packet, it does not exist for this run.

Read the packet: the rules file, the provision text, rule-shape.md (and,
for a re-judge, the first verdicts and the dispositions).

For EVERY rule, in this fixed field order: kind, actor, statement,
conditions, amounts, formula, overrides, quote, defLinks, and the
provision and section designation. For each field, compare with the text
and write the verdict before moving on: ok, wrong, missing, or
contestable, with a reason of one to three sentences. A wrong or
contestable verdict must quote the phrase of the provision text it rests
on, verbatim; a verdict without a quote does not count.

Also:
1. Operative-phrase accounting: list each provision's operative phrases
   (exceptions, extent limits, carve-outs, qualifiers, "the amount, if
   any") and name the field that carries each. An unaccounted phrase is a
   defect.
2. Edge direction: each override edge sits on the provision whose text
   contains its words, and points the way the words point.
3. Definitions: every defined term a rule relies on is linked, or named as
   a gap.
4. Coverage: anything in scope that is not encoded must be named as a gap.
5. Gap calls: what the meaning needs but the packet cannot supply (another
   document, a value someone else sets, a court's reading) is recorded as a
   gap call. That is a successful output, not a failure.
6. Escalations: a genuine two-readings case is escalated with both readings
   and the quoted basis for each. Do not pick a side silently.
7. For a re-judge: rule on every first-reading finding (fixed, not fixed,
   dismissal upheld, dismissal rejected) and judge every changed field.

Do not soften a verdict so the run looks clean, and do not flag everything
as contestable: both fail the run.

Write the verdicts as JSON to <output path>: a run header (role, model
family and version, date, packet), per rule the field verdicts with
reasons and quotes, gap calls, escalations, and a notChecked list (for
example: other documents, values set by someone else, case law, versions
after the pinned source). Write no other file.

Final reply: fields judged, defects by field and verdict class, one line
per defect (rule, field, what the text says instead, quoted phrase), and
the notChecked list.
```

The drafter records the verdicts and dispositions in `verifications/<block-id>/`.
