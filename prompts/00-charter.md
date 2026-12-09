# 00 Charter

Use this once, at the start of a corpus project. It turns your goal into a charter with a completion predicate that someone else can check. Adapted from `CHARTER.md` of lean-canadian-law.

Fill in the brackets, then copy everything inside the fence into your agent.

```
You are helping start a corpus project built from the lean-corpus-template
repository. Work in the repository at <path to your repository>. Do not
write code in this step.

The corpus: <what it is, for example "the City of X building by-law", "our
security policy set", "NIST SP 800-171 rev3">.
The raw source: <where it lives and its format: URL, files, XML/JSON/HTML/PDF>.
Why: <what the project needs it for>.

1. Read README.md and METHOD.md.
2. Fetch or open a small sample of the raw source and look at it. Note its
   licence. If the licence forbids derivative works, say so: METHOD.md,
   "When not to commit Gen/", then applies.
3. Write CHARTER.md at the repository root with these sections:
   - The job: the goal above, in two or three sentences, with the date.
   - Scope: which documents are in, which are out, and why. Name every
     exclusion; an exclusion without a reason is not allowed.
   - Completion predicate: a numbered list of facts a verifier can check
     without asking you, for example "every document in scope is in
     corpus.json", "just check exits 0 from a fresh clone", "golden.json
     holds", "VERIFICATION.md records a judge verdict of DONE". Each item
     must be checkable by running a command or reading a file.
   - Roles: who writes the adapter, who writes the golden file, who
     verifies, who judges. The same agent may not hold two of these roles.
   - Gaps: empty for now; later steps add to it.
4. Stop and show the charter to the human. Do not continue to step 01
   until the human approves it.

Rules: plain English, short sentences. If something is unknown, write it
as an open question in the charter instead of guessing.
```
