# 01 Read the source, write MODEL.md

Use this after the charter is approved. It produces the assumptions register: every modelling choice the adapter will make, declared before code, so a verifier can attack each one. The idea comes from the verification standard of lean-canadian-law and the `MODEL.md` files of lean-ontario-law and lean-alberta-law.

```
You are writing the assumptions register for a corpus project built from
the lean-corpus-template repository, in the current folder. The Names
section of CHARTER.md gives <adapter-name> and the raw source. Do not
write the adapter yet.

1. Read CHARTER.md, METHOD.md (in full), schema/corpus.schema.json, and,
   as reference reading, both example registers (local copies under
   adapters/ if you kept the examples):
   https://github.com/pascalandy/lean-corpus-template/blob/main/adapters/canada-justice-xml/MODEL.md
   https://github.com/pascalandy/lean-corpus-template/blob/main/adapters/nist-oscal/MODEL.md
2. Read the raw source itself. Read enough of it, in
   several places (the start, the middle, the end, any schedules,
   appendices, tables, repealed or withdrawn parts), to know every kind of
   block it contains. List the element types or block classes you find and
   how many of each.
3. Create adapters/<adapter-name>/MODEL.md. Give each rule an id (A1, B2,
   ...) and group them:
   - Source: what file, which version, how it is pinned.
   - Text: what a section's text is, what is left out (notes, headings).
   - Structure: what is a document, a section, a subdivision; the
     subdivision kinds and their labels.
   - Section identity: the context (body, schedule, family) and label of a
     section; where numbering restarts; how odd labels are normalised.
   - References: what counts as an internal, external, or definition
     reference; where it is sited; combined targets ("10 and 15").
   - External targets and the catalog: what the corpus index contains.
   - Definitions: where a term counts as defined; local scope.
   - Excluded material: what is set aside (reprints, not-in-force text,
     tables, web links) and the reason string recorded for each.
   - Open: rules no golden case will test yet.
   If the source has no tagged references, follow METHOD.md, "Sources
   without tagged references": declare each extraction pattern.
4. Every rule must be specific enough that another agent, reading only the
   raw source and this file, would build the same corpus.json. Name element
   names and exact strings. If you hesitate between two readings, write
   both and pick one with its reason.
5. Report: the block inventory from step 2 and the list of rule ids.
```
