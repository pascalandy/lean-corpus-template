# Assumptions register: nist-800-53r5

Every modelling choice `parse.py` makes about the NIST SP 800-53 rev5 OSCAL catalog, declared so a verifier can attack it. The comments in `parse.py` name the rule they apply. Each rule is tested by `golden.json` (checked by `tools/check_golden.py`), or it is listed under "Open".

## Source

- A1. The source is `nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json` in `usnistgov/oscal-content` at the commit pinned in `fetch.py`. Its metadata names the catalog version (5.2.0 at that commit).
- A2. Scope decision: the whole catalog is in scope, as one document with id `SP800-53r5`. The brief allowed restricting the example to one control family if the kernel could not hold the full catalog. It can: the generated file checks in about two and a half minutes with a peak of about 6.5 GB of memory, because `tools/emit_lean.py` proves large reference lists one chunk at a time. One document (not one per family) keeps the cross-family `related` links internal, so the kernel checks that each target control exists.

## Structure

- B1. Each control and each control enhancement is one section, in catalog order: a control, then its enhancements.
- B2. Subdivisions are the statement's `item` parts, at any depth, in order, written `item:<part id>` (for example `item:ac-2_smt.d.1`). The part id is the source's own identifier.
- C1. A section's context is its group (family) id (`ac`, `au`, ...). Its label is the control id (`ac-2`, `ac-2.1`), the identifier the source's links use. The printed label (`AC-2`, `AC-2(1)`) is not used.
- S2. A control whose `status` property is `withdrawn` is a placeholder. It stays a section and a valid link target, and is counted as its own class. Its text follows T1 like any other control: most withdrawn controls have no statement, but two (`cp-10.3`, `sc-19`) keep a statement note, and that note is their text.

## Text

- T1. A section's `text` is its `statement` part rendered in order: for each part, its `label` property (if any) and its `prose`, joined by single spaces, then whitespace collapsed. Parameter inserts stay as the source writes them: `{{ insert: param, ac-02_odp.01 }}`.
- T2. `guidance`, `assessment-objective` and `assessment-method` parts are not modelled. Parameter inserts inside them are excluded and listed with reason `insert-outside-statement`.

## References

- R1. A control link with `rel` `related`, `required`, `incorporated-into` or `moved-to` is an internal reference. Its target is the `href` without the leading `#`. `where` is `link:<rel>`.
- R2. A link with `rel` `reference` is an external reference to a back-matter resource. Its target is the resource uuid from the `href`.
- R3. Each parameter insert in statement prose is a definition reference, sited at its control, target the parameter id, `where` `statement`. Each insert inside a parameter's own fields (for example a selection choice) is a definition reference with `where` `param`.
- R4. A control-level link with any other `rel`, and every link on a part or sub-part (for example the `assessment-for` links on assessment objectives), is excluded and listed with reason `link-rel:<rel>`. (Ruling of 2026-12-09, after the golden author found the first wording did not say whether part links count: they are counted as exclusions.)
- R3a. Parameter inserts are found anywhere inside a parameter object, including its `guidelines`.
- R5. An internal target that is not a control id (a statement part id such as `ac-2_smt.k`, or a family id such as `sr`) is a fault in this model: the check asks whether the target is a section.

## External references and the catalog

- E1. The catalog is the list of back-matter resource uuids. The corpus index is the document id followed by the catalog.

## Definitions

- D1. The definitions are the ids of every control's and enhancement's `params`, in catalog order. Definition references are checked against the whole catalog (one document), so a parameter used by an enhancement and declared on its parent control resolves.

## Open

- The rendering in T1 is the adapter's choice. The printed SP 800-53 renders inserts as `[Assignment: organization-defined ...]`; quotes in this example are taken from the OSCAL prose form, not the printed form.
