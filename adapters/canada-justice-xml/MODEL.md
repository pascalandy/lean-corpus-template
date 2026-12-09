# Assumptions register: canada-privacy-act

Every modelling choice `parse.py` makes about the Justice Canada LIMS XML, declared so a verifier can attack it. Most rules come from the corrected model of [lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) (`tools/generate.py`, its docstring and `CORRECTIONS.md`), where outside readers found each one the hard way. The comments in `parse.py` name the rule they apply.

Each rule is tested by the golden file (`golden.json`, checked by `tools/check_golden.py`), or it is listed under "Open" at the end.

## Source

- A1. The source is the consolidated English XML of one Act, `eng/acts/P-21.xml`, in `justicecanada/laws-lois-xml` at the commit pinned in `fetch.py`. The consolidation is not an official version.
- A2. The document id is the text of `ConsolidatedNumber` (`P-21`). The title is `ShortTitle`, else `LongTitle`.

## Text

- T1. A section's `text` is the words of the `Section` element without `MarginalNote` and `HistoricalNote` elements. Marginal notes are not part of the enacted text (Interpretation Act, s. 14). Historical notes are amendment citations.
- T2. Inline elements (`DefinedTermEn`, `DefinedTermFr`, `DefinedTerm`, `DefinitionRef`, `XRefExternal`, `XRefInternal`, `Language`, `Emphasis`, `InlineFont`, `Sup`, `Sub`, `FootnoteRef`, `Repealed`, `AbbreviatedTermEn`) join their neighbours with no added space. Every other element is a block, separated by one space. Whitespace is then collapsed to single spaces. Labels stay in the text (`8 (1) Personal information ...`).

## Structure

- B1. Each `Section` element outside set-aside material (B4) is one section.
- B2. Subdivisions are these descendant elements of the section, at any depth, in document order, written `kind:label` where label is the text of the element's direct `Label` child (empty when it has none): `Subsection` ss, `Paragraph` p, `Subparagraph` sp, `Clause` cl, `Subclause` scl, `Subsubclause` sscl, `ContinuedSectionSubsection` and `ContinuedSubsection` cont, `ContinuedParagraph` contp, `ContinuedSubparagraph` contsp, `FormulaParagraph` fp, `ContinuedDefinition` contdef, `ContinuedFormulaParagraph` contfp, `ContinuedClause` contcl. A `Definition` is written `def:<English term>`. (Ruling of 2026-12-09, after the golden author found B2 named no list: the continued forms count.)
- B4. Material inside `RelatedOrNotInForce` (reprinted provisions of other Acts, amendments not in force), `ConventionAgreementTreaty`, `ReadAsText`, `AmendedText` and `QuotedText` is not the Act's own in-force text. Its sections, references and term occurrences are excluded, each listed once in `excluded` with the reason of its nearest set-aside ancestor: `related-or-not-in-force` or `quoted-text:<element>`.

## Section identity

- C1. A section's identity is (context, label). The body context is `body`.
- C2. The Nth `Schedule` element in document order is context `schN`. Numbering restarts in each schedule.
- C3. A schedule with a `PART` heading outside any section gives its sections a part component (`sch2p1`, `sch2p2`; sections before the first part are `sch2p0`).
- L1. One leading `*` in a label is a consolidation marker and is removed.
- L2. One trailing period in a label is punctuation and is removed.
- L3. A combined label (`154 and 155`) or an integer range with a shared head (`168 to 186`) stands for each designation. The text and subdivisions stay with the first designation; the others are label-only sections. A range that is not an integer sequence under one head stays one literal label.
- S2. A section whose text after its label starts with `[Repealed` is a placeholder. It stays a section and a valid target, and is counted as its own class.

## References

- R1. Each `XRefInternal`, `XRefExternal` and `DefinitionRef` is one reference, sited at the enclosing section (`ctx:label`), at `ctx:` before the first section of a schedule, or at `frontmatter` before the first section of the Act. `where` records the element it sits in (`text`, `marginalNote`, `heading`, `footnote`).
- R2. An internal reference names section designations. A combined target (`10 and 15`) is checked as each designation. A subdivided target (`317(1) and (2)`) is checked as its head designation(s). A target that names no designation (`(1)`) is kept as written and faults as written.
- R3. An internal reference inside a table (`TableGroup`, `table`) is excluded with reason `table-internal-reference`: tables in this corpus list provisions of other instruments.
- R5. An internal reference that names another Act in its own provision ("subsection 94(1) of the Accessible Canada Act") stays a fault of this Act. lean-canadian-law re-attributes such references with a heuristic; this example does not, so the internal fault count is an upper bound.

## External references and the catalog

- E1. The catalog is every file under `eng/acts/` and `eng/regulations/` at the pinned commit, by file name without `.xml`, in canonical spelling (E2). The corpus index is the document ids followed by the catalog.
- E2. Canonical spelling of a chapter: underscores become spaces, an en dash becomes a hyphen, `SOR-` and `SI-` become `SOR/` and `SI/`. The same rule spells link attributes and catalog entries.
- E3. An `XRefExternal` whose link is a web address (`isURL="true"`, or starting with `http://` or `https://`) is not a document reference. It is excluded with reason `web-address`.
- E4. An external reference with no `link` attribute has target `""` and is a fault. A link that is not a chapter (for example `gazette`) is a fault.

## Definitions

- D1. A term is defined in the Act when its `DefinedTermEn` (or `DefinedTerm`) element stands anywhere in the Act's own text, outside set-aside material, not only inside a `Definition` element. The list keeps first occurrences in document order.
- D2. Definition references are checked in local scope: a term defined in another Act (for example the Access to Information Act) is a fault here by design.

## Open

- Untested by the golden file at the time of writing: C3 (the Privacy Act has no schedule with parts), L1 and L3 (no labels of that form in this Act). They come from the parent project, where its golden corpus tests them.
