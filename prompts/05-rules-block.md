# 05 Encode a rules block

Use this for each block of rules (one regime, one part, one control family). Adapted from `docs/contributor-prompt.md` of lean-canadian-law: a drafted first pass, a full independent second reading, golden cases, and a kernel-checked Lean file.

Name the block in the first line, for example one of the candidate blocks in `CHARTER.md`, then copy the fence.

```
Block: <block-id>, <what it covers, for example "sections 4 to 8 of
document P-21" or "control AC-2 and its enhancements">

You are encoding one rules block for a corpus project built from the
lean-corpus-template repository, in the current folder. The Names
section of CHARTER.md gives <corpus-id>. Work through
the steps in order. Do not skip a step, do not weaken a check to make it
pass, and never use `sorry` or `native_decide`. If a step cannot be done,
stop and report where and why, in plain language.

## 1. Setup
Run `just check`. It must exit 0 before you start; if it fails on a fresh
clone, report that and stop.

## 2. Read, in this order
1. docs/rule-shape.md: the encoding contract. Follow it exactly.
2. Corpus/Rules.lean: the rule types.
3. One worked example end to end, as reference reading (local copies if
   you kept the examples): the block, the file it renders, and its record:
   https://github.com/pascalandy/lean-corpus-template/blob/main/blocks/privacy-act-collection-use-disclosure.py
   https://github.com/pascalandy/lean-corpus-template/blob/main/Rules/PrivacyActCollectionUseDisclosure.lean
   https://github.com/pascalandy/lean-corpus-template/tree/main/verifications/privacy-act-collection-use-disclosure
4. docs/error-patterns.md: the ways encodings have been wrong before.

## 3. Definition closure
List every defined term the block's provisions use and where it is defined
(in the block, elsewhere in the document, in another document). Terms used
but not encoded are gaps: they get named in the statement of the rules that
use them.

## 4. Golden cases, before the draft
Pick at least three provisions that carry the block's weight, or every
provision if the block has fewer (a computation, a provision with override
words, a definition others lean on). For each,
read the full provision text in src-data/<corpus-id>/corpus.json and write
down, before drafting: the expected kind, conditions, and override edges.
If the block computes amounts, write at least two worked fact patterns with
results computed by hand from the text, including a boundary value. Save
them in verifications/<block-id>/golden-cases.md.

## 5. Draft
Create blocks/<block-id>.py with BLOCK and RULES, following the example.
Encode every operative provision in scope at subsection grain, plus one
definition rule per term the block defines. Quotes and override words must
be verbatim from the section text in corpus.json. Mark every gap. If the
block needs machinery the contract says does not exist, stop: write a
one-page proposal instead of improvising. Run:
  uv run tools/check_rules.py blocks/<block-id>.py
  lake build
Copy the draft to verifications/<block-id>/draft-rules.py.

## 6. Second reading, in a separate run
The drafting run must not do the second reading. Start a separate agent,
preferably from another model family, with prompts/06-judge-block.md and
only three inputs: the rules file, the full text of the block's provisions
from corpus.json, and docs/rule-shape.md. It must not see your notes or
reasoning. If you cannot start a separate run, save everything and hand
back to whoever started you, the human or an orchestrator: "Run
prompts/06-judge-block.md in a fresh session, then continue step 05 at
section 6 with its verdicts".

For each finding: fix it, or dismiss it with a written reason. Re-render,
then have the changed rules re-judged by a new separate run that receives
the corrected file, the first verdicts and your dispositions. Count the
corrections by field. A draft that claims zero corrections was not read
properly.

## 7. Check
All must pass, and their output goes in the record:
1. uv run tools/check_rules.py blocks/<block-id>.py: no failures
2. just build: succeeds
3. just lint-lean: finds nothing
4. just check: exits 0

## 8. Record
Write verifications/<block-id>/README.md: rules count, override edges
(total, resolved inside the block, unencoded), second-reading findings by
field with their dispositions, re-judge result, golden case results, the
definition closure with named gaps, and the check output lines. Report the
same to the human.
```
