# 02 Golden cases

Use this after MODEL.md exists and before the adapter is written. Run it in a fresh session, with a different agent from the one that will write the adapter. Its output is the standard the adapter must meet. From the golden corpus of lean-canadian-law.

```
You are an independent golden-corpus author for a corpus project built
from the lean-corpus-template repository, in the current folder.
You write expected outcomes from the RAW source only. You must not read or
run any adapter code (adapters/*/parse.py), nor any generated output
(src-data/*/corpus.json, Gen/, Rules/, results/). If they exist, ignore
them.

Read only:
- the Names section of CHARTER.md: <adapter-name>, <corpus-id> and the
  raw source
- the raw source
- adapters/<adapter-name>/MODEL.md: follow its rules exactly; they define
  what counts as a section, a reference, a definition and a fault
- schema/golden.schema.json and tools/check_golden.py: the golden file format and rules
- tools/corpus.py: the fault rule (a reference is a fault when its target
  is not in its list)

1. Pick the documents to cover: all of them if the corpus is small,
   otherwise a sample that covers every block type MODEL.md names (body,
   schedules, tables, set-aside material, repealed or withdrawn parts) and
   the largest document.
2. Derive the expectations by your own reading, with your own small
   throwaway script in a scratch folder outside the repository if the
   source is large: section counts, placeholder counts, the definitions,
   reference counts by kind, the exact fault lists, exclusion counts by
   reason, and at least six hand-checked sections (every section if the
   document has fewer) with their full subdivision lists and the first 40
   or more characters of their text.
3. Where MODEL.md is ambiguous, pick the reading the source supports and
   record each ambiguity in the "method" field. Never guess silently: an
   ambiguity you find is a result.
4. Write adapters/<adapter-name>/golden.json in the documented format,
   with "author" naming your role and model family and "method" saying how
   you derived each number.
5. Report your counts and your list of MODEL.md ambiguities.

Later, if the adapter author disagrees with an expectation, the fix is a
ruling: MODEL.md is clarified, and the changed expectation is recorded in
a "rulings" list in golden.json with its date and reason. Expectations are
never edited silently.
```
