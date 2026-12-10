# The rule shape: the encoding contract for rules blocks

What an encoded rule must look like. Adapted from `docs/rule-shape.md` of [lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) (MIT), with "Act" generalised to "document". Where this contract is silent, it says so instead of inventing a convention. New machinery (a field, a kind, a check) starts as a short written proposal, never as a silent extension inside a block.

## Where a rule lives

A rule is data, not a formula. A block is one Python file, `blocks/<block-id>.py`, holding a `BLOCK` dict and a `RULES` list. `tools/check_rules.py` checks the data against `corpus.json` and renders `Rules/<Name>.lean`, which the Lean kernel then checks. Never edit a rendered `Rules/*.lean` file by hand: edit the data and re-render. One block, one rendered file.

## The block

- `id`: stable lowercase slug, also the file name and the folder name under `verifications/`
- `name`: Lean module name of the rendered file (`PrivacyActCollectionUseDisclosure`)
- `title`: one line
- `corpus`: the corpus id; the checker reads `src-data/<corpus>/corpus.json`
- `document`: the document id the rules come from
- `openers`: the characters that start a subdivision designation after a section label in this corpus (`"("` for `8(2)(a)`, `"_"` for OSCAL part ids such as `ac-2_smt.a`)
- `combos`: optional list of `(rule id, target, override kind)` facts to prove (combination theorems)
- `variables`: optional list of variable names a `formula` may use
- `theorems`: optional list of `(name, Lean statement)` pairs, each proved by `decide` (for example golden evaluations of a formula)

## The record

Each rule has exactly these fields:

- **id**: unique in the block. Form: a document prefix, a hyphen, the provision flattened with hyphens, and an optional suffix when one provision yields several rules (`PA-8-1`, `PA-3-PI`, `NIST-ac-2-smt-a`). `tools/check_rules.py` checks this form
- **provision**: the provision designation as cited (`"8(2)"`, `"ac-2_smt.c"`). It is the section label itself, or the section label followed by an opener and the rest of the designation. The checker and the kernel both check this
- **section**: the provision's section label in the structural layer (`"8"`, `"ac-2"`). The checker and the kernel both check that the section exists in the document. Add optional **ctx** when the same section label appears in more than one numbering context
- **kind**: one of the nine kinds below
- **actor**: who bears the norm, in plain words. Definition rules carry `"the Act"`, `"the standard"` or the document's own word
- **statement**: the rule in our words, one operative statement. It may, and where true must, record partial coverage (see Marked gaps)
- **conditions**: the conditions the provision attaches, as plain strings, including extent limits and carve-outs written inside the provision's own text
- **overrides**: the override edges, below. Empty list when the provision states none
- **quote**: the source's words, verbatim from the section's `text` in `corpus.json`. The checker verifies the quote is a substring of that text, and verifies every override edge's `words` the same way. Take quotes from runs of operative text
- **formula**, **amounts**, **defLinks**: optional, below

## The nine kinds

- **duty**: someone must do something
- **prohibition**: something must not be done or may not happen
- **permission**: something may be done or allowed
- **power**: someone is authorised to act on the world (inspect, enter, order)
- **definition**: the provision fixes what a term or a computed amount means. By convention this kind also carries purpose and principle statements and scope provisions
- **penalty**: liability to a penalty and its measure
- **exemption**: a class is taken out of a charge or a duty
- **applicationGate**: a provision that fixes when another rule applies at all. Encoding a gate as an exemption is an error: it invents an exempt class
- **saving**: a provision that preserves a right, a power or a liability from the effect of another rule. Encoding a saving as a condition is an error

## Override edges

An override is an edge, never a deletion: the overridden rule keeps its own record. Each edge has:

- **kind**: `subjectTo` ("subject to X"), `notwithstanding` ("notwithstanding Y"), `forGreaterCertainty`, `exception` ("except ...", "does not apply"), `deeming` (the provision directs that one thing be treated as another)
- **target**: the provision designation overridden, or, when the override aims outside the block, the words that name the target (`"any other Act of Parliament"`)
- **words**: the override words, verbatim, substring-checked like the quote. The edge sits on the provision whose text contains the words, never on the provision they describe
- **note**: anything the second reader needs about the edge; may be empty. One phrase that carries several edges gets the full note on the first edge
- **targetEncoded**: computed by the checker (the target is the provision of another rule in the block). Never set it by hand. The kernel proves every encoded edge resolves

An edge's target is the provision (or the outside thing) whose effect the words override. A carve-out that limits the rule itself is a condition, not an edge, even when it describes the excepted case by citing another provision: "collect directly from the individual ... except where personal information may be disclosed to the institution under subsection 8(2)" limits the collection duty and leaves subsection 8(2) untouched, so it is a condition of that duty. (Clarified after a second reading on 2026-12-09 read the old wording both ways.)

Deeming edges target a subject matter, not a provision, so they are never encoded. A provision can deem more than once; every deeming needs its own edge.

## Definitions and definition links

- Every defined term a block relies on gets its own rule, kind **definition**, one rule per term
- A rule that uses a defined term lists the definition rule's id in **defLinks**. `tools/check_rules.py` rejects rules whose quote or actor uses a block-defined term without linking it, and the kernel proves every link names a definition rule of the block
- A definition by cross-reference ("has the meaning assigned by section 38") records the reference in its statement, not as an override edge
- Terms a block uses but does not encode are named as gaps. When `corpus.json` records a `definition` reference in the rule's section whose term appears in the quote and is not encoded in the block, `tools/check_rules.py` requires the term to be named in **statement**

## Formulas and amounts

- **formula**: a typed expression for provisions that compute, as nested one-key dicts: `{"lit": "1428"}`, `{"var": "income"}`, `{"rate": ["27/100", expr]}`, and `add`, `sub`, `mul`, `lesser`, `greater`, `excess` with two sub-expressions. `excess a b` is "the amount, if any, by which a exceeds b", floored at zero. Variables must be declared in `BLOCK["variables"]`
- **amounts**: the rule's quantity constants as `[name, "num/den"]` pairs (dollar amounts, rates, counts of days). Dates and deadlines are not quantities and live in conditions
- A number, in a `lit`, a `rate` or an amount, is an integer or a decimal, optionally negative, optionally over a positive integer denominator: `12`, `-0.5`, `7.5/100`. The checker rejects anything else, such as `1/`, `5/-2` or `0/0`
- Where the source says "the amount, if any", the formula must floor at zero (`excess`), never a bare subtraction

## Marked gaps

Nothing is silently dropped. A gap is marked in one of three ways, all visible in the rendered file:

1. An override edge whose target is outside the block (`targetEncoded = false`)
2. A statement that names what is not encoded ("Only the chapeau is encoded; the listed cases are not")
3. A provision carried under a convention (purpose as definition) with the strain recorded in the statement or the edge note

Meaning that lives outside the corpus (a value an organisation chooses, a case-law test) is a gap of the second kind: state what the text states, name what it does not.

## What is proved

The kernel proves, by `decide`, over the rendered data: `ids_unique`, `sections_exist` (against the generated document's own label list), `provisions_match_sections`, `quotes_present`, `overrides_resolve`, `def_links_resolve`, the block's `combo_edge_N` facts, and any extra `theorems`. These are facts about the encoding, not conclusions about the corpus.

The checker proves, outside the kernel, that every quote and every edge's words are verbatim substrings of the section text in `corpus.json`. Both layers must pass.

Neither layer proves the encoding is faithful. The second reading does that, and it is measured (prompts 05 and 06).
