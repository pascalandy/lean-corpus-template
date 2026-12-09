# The error-pattern library

The record of every way encodings have actually been wrong, kept as a checklist. Entries 1 to 15 are adapted from `docs/error-patterns.md` of [lean-canadian-law](https://github.com/richardsondx/lean-canadian-law) (MIT), generalised from Canadian law to any corpus. Entries 16 onward were found while building this template's examples.

**Standing rule: every new verified finding, from any source (golden author, verifier, second reading, cross-family judge, outside reader), becomes a new entry here before its work closes.** Each discovery is paid for once and then runs free.

Each entry: the pattern, one real instance, and the check that catches it.

## Structural layer (adapters)

### 1. Reprinted material charged to the host document
Blocks that reprint another document's provisions, or provisions not yet in force, were read as the host's own text. Instance: Employment Insurance Act, schedule 8, published as dangling references of the Act. Check: set-aside material goes in `excluded` with a reason; the golden file counts exclusions by reason.

### 2. Combined and ranged labels compared as strings
A label naming several sections ("154 and 155", "168 to 186") was compared whole. Check: labels are split into the designations they name; a golden case carries a combined label.

### 3. Adapted or quoted texts counted as host sections
Sections presented "as read" or quoted were counted as the host's own and collided with the real ones (98 false duplicates in the Employment Insurance Act). Check: quoted and adapted text is set aside.

### 4. Definitions stated in running text missed
A term counted as defined only inside a formal definition element; a section that defines a term in its own words was missed (2,077 false faults). Check: harvest term elements wherever they stand.

### 5. One language's terms read from the other's element
Check: each language's terms come from its own element.

### 6. Annexed documents charged to the host
Treaties annexed to the orders that bring them into force were charged to the order. Check: annexed text is set aside.

### 7. Combined reference targets compared whole
"317(1) and (2)" was checked as one string. Check: targets are split into the designations they name.

### 8. Numbering restarts inside a schedule's parts
Section identity had no part component, so parts that restart at 1 collided. Check: identity is (context, label), and the context carries the part.

### 9. References re-attributed on a naming in the wrong provision
Check: re-attribute only on a naming in the reference's own provision; publish the split as a heuristic with its margin.

### 10. References in notes counted as enacted text
References in marginal notes and headings are not part of the enacted text. Check: every reference records `where` it sits.

### 11. Repealed or withdrawn placeholders resolved as live targets
Check: placeholders are their own class (`placeholder: true`), counted separately.

### 12. Tagging differences counted as content differences
Check: file tagging gaps separately.

## Rules layer

### 13. A gate encoded as an exemption
A provision that fixes when another rule applies was encoded as an exemption, inventing an exempt class. Instance: the GAAR gate, Income Tax Act s. 245(4); and again in this template's Privacy Act block, s. 5(3) ("Subsections (1) and (2) do not apply where compliance therewith might ..."), caught by the cross-family second reading. Check: the second reading checks kind against text first.

### 14. A saving encoded as a condition
Check: the second reading's kind call.

### 15. A second deeming in one provision missed
Check: count deeming sentences against deeming edges.

### 16. The dropped formula floor
A formula whose text says "the amount, if any" was drafted as a bare subtraction. Every number was right and the missing words were the law. Check: phrase accounting; `excess` instead of `sub`.

### 17. Dropped definition links
A rule used a defined term without linking its definition (10 of 17 defects in lean-canadian-law's Canada Workers Benefit block; in this template, the Privacy Act s. 5(3) rule). Check: the judge's definition pass.

### 18. A carve-out read as an override edge
"Except in accordance with this section" in Privacy Act s. 8(1) limits the prohibition itself, but the draft encoded it as exception edges to s. 8(2) and to "subsections 8(3) to 8(8)". The first reading flagged the edge as too narrow; the re-judge ruled that no edge belonged there at all. Check: `docs/rule-shape.md` now says a carve-out of the rule itself is a condition; an edge's target is a provision whose effect is overridden.

### 19. Glosses from outside the packet
NIST AC-2 rules glossed organisation-defined parameters ("prerequisites and criteria", "personnel or roles") from knowledge of the catalog's parameter labels, which the provision text does not carry. The judge, holding only the packet, could not verify them (6 statements wrong, 5 conditions contestable). Check: a statement carries only what the quoted text supports; a value the text leaves to someone else is named as a gap in the statement.

### 20. Items silently left out of a block
The NIST AC-2 draft encoded items a, b, c, e, f, g, j, k, l and skipped d, h and i with no gap marker. Check: the judge's coverage step; encode the item or name it as a gap.

### 21a. A fix in one field that drops content from another
Fixing the NIST AC-2 statements (naming each parameter there) removed the parameter constraints from conditions, so the re-judge found five rules missing conditions (the per-account scope of item d, the three notice deadlines of item h, the three criteria of item i). Check: a re-judge reads every field of every changed rule, not only the field that was flagged.

## Method patterns

### 21. An assumptions register that points at code
`MODEL.md` rule B2 said "the elements listed in `SUB_KINDS`", a name in the adapter, which the golden author was not allowed to read. The golden author left out `ContinuedDefinition` and the golden check failed. Check: every `MODEL.md` rule names its elements and strings in the register itself; the golden author reads only the register and the raw source.

### 22. A declared rule the adapter did not apply
`MODEL.md` said terms inside set-aside material are listed in `excluded`; the Canadian adapter excluded them without listing them (12 occurrences). Found by the golden check (`excludedCounts`). Check: the golden file counts exclusions by reason.

### 23. A scope word missing from a rule
The NIST register said "a link with any other `rel` is excluded" without saying whether links on parts count; the adapter ignored 3,713 `assessment-for` links on assessment objectives, which is a silent drop. Found by the golden author. Check: say where a rule applies (which objects, at which depth).
