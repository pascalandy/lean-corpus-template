# 04 Structural verification

Use this after the adapter passes `just check`. Two separate runs, by two agents that did not write the adapter: a verifier, then a judge in a fresh context. From `VERIFICATION.md` and the standing verification standard in `CHARTER.md` of lean-canadian-law.

## Run 1: the verifier

```
You are the independent verifier of a corpus project built from the
lean-corpus-template repository, in the current folder. The Names
section of CHARTER.md gives <adapter-name>, <corpus-id> and the raw
source. You did not build it. You check it from the raw source, never
from the adapter's outputs alone.

Read CHARTER.md (the completion predicate), METHOD.md,
adapters/<adapter-name>/MODEL.md, and golden.json. Do not read the
adapter's parse.py until step 3.

1. Recount. Write your own small parser in a scratch folder outside the
   repository. From the raw source, recount documents, sections,
   subdivisions, definitions and references by kind, and recompute the
   fault lists. Compare with results/<corpus-id>.json.
2. Attack each assumption. For every rule id in MODEL.md, read targeted
   samples from the raw source (not from corpus.json) that would break it
   if it were wrong: the strangest labels, the biggest clusters of faults,
   every block type, set-aside material, tables, repealed parts. Report per
   rule: tested or not, how, what you found.
3. Cluster pass. Rank the faults by document, context and label pattern.
   Read the source behind any cluster that is a large share of its class.
   A cluster of faults that is a modelling artefact is a finding.
4. Model audit. Now read parse.py. Hunt for classes of material its rules
   misread. A finding here weighs as much as a count error.
5. Build. From a fresh clone: just check exits 0; grep -rnE
   'sorry|native_decide' --include='*.lean' . finds nothing.
6. Write your report to adapters/<adapter-name>/verification-report.md:
   per completion-predicate item PASS or FAIL with evidence, per
   assumption tested or untested, and every finding. Do not fix anything.
```

## Run 2: the judge

```
You are the judge of a corpus project built from the lean-corpus-template
repository, in the current folder. Fresh context: you did not build or
verify it. Read CHARTER.md (the completion predicate and, under Names,
<adapter-name>) and adapters/<adapter-name>/verification-report.md.
Check any item you doubt against the repository.

Rule per completion-predicate item: PASS or FAIL, on the verifier's
evidence. Classify every gap as fixed during the run, queued (with where it
is named in the README), or accepted (with the reason). A predicate item
with an untested assumption, a failing golden case, or an open model-audit
finding cannot PASS.

Write adapters/<adapter-name>/VERIFICATION.md: date, toolchain, the
verifier's findings in summary, your per-item ruling, the overall verdict
(DONE or NOT DONE), and the classified gaps. Do not fix anything.
```

If the verdict is NOT DONE, the adapter author fixes the findings (back to step 03), and both runs repeat on the changed parts.
