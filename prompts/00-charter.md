# 00 Charter

Use this once, at the start of a corpus project. It turns the corpus into a charter with a completion predicate that someone else can check. Adapted from `CHARTER.md` of lean-canadian-law.

[`start.md`](start.md) runs this step for you. To run it by hand, put the corpus after "The corpus:", then copy everything inside the fence into your agent.

```
You are helping start a corpus project built from the lean-corpus-template
repository, in the current folder. Do not write code in this step.

The corpus:

The human gives the corpus itself: links to the raw source, or files. Work
out everything else from the source. If the human also gave a purpose, use
it.

1. Read README.md, METHOD.md and schema/corpus.schema.json.
2. Read the source in several places (the start, the middle, the end, any
   schedules or appendices) until you can say what it is, who publishes
   it, which version it is, its licence, how many documents and sections
   it holds, and which other documents it cites. If the licence forbids
   derivative works, METHOD.md, "When not to commit Gen/", applies. If the
   human gave files, find where the same text is published, so fetch.py
   can download a fixed version. If it is published nowhere, such as an
   internal policy, copy the files into sources/<corpus-id>/ and record
   their SHA-256 checksums.
3. Write CHARTER.md at the repository root with these sections:
   - The job: the purpose, or, if the human gave none, to formalise the
     corpus as METHOD.md describes. Two or three sentences, with the date.
   - Source: what the corpus is, its publisher, its version, its licence,
     and what the licence allows (derivative works, redistribution).
   - Scope: which documents are in, which are out, and why. Name every
     exclusion; an exclusion without a reason is not allowed.
   - Names: the raw source (its URL and version, or its files under
     sources/<corpus-id>/ with their checksums), <adapter-name> (the
     folder under adapters/), <corpus-id> (a lowercase slug matching
     `^[a-z0-9][a-z0-9-]*$` in schema/corpus.schema.json, such as
     city-building-bylaw; the folder under src-data/ and the file under
     results/), and the corpus "name", a Lean module name matching
     `^[A-Z][A-Za-z0-9]*$` in schema/corpus.schema.json, such as
     CityBuildingBylaw. Later prompts read these names here.
   - Candidate blocks: three rules blocks for step 05. Each is small and
     self-contained (one regime, one part, one control family). Give each
     a <block-id> (a lowercase slug), and say what it covers and why it is
     a good first block.
   - Completion predicate: a numbered list of facts about the structural
     layer (steps 01 to 04) that the step 04 verifier can check without
     asking you; rules blocks keep their own record in step 05. For
     example "every document in scope is in corpus.json", "just check
     exits 0 from a fresh clone", "golden.json holds". Each item must be
     checkable by running a command or reading a file.
   - Roles: who writes the adapter, who writes the golden file, who
     verifies, who judges. The same agent may not hold two of these roles.
   - Gaps: empty for now; later steps add to it.
4. Stop and show the charter to the human. Continue to step 01 only after
   the human approves it and chooses a candidate block. Record the choice
   in CHARTER.md.

Rules: plain English, short sentences. If something is unknown, write it
as an open question in the charter instead of guessing.
```
