/-!
# Corpus.Basic: structural types for any formalised corpus

Ported from `CaLaw/Basic.lean` of Richardson Dackam's
lean-canadian-law (MIT), with neutral names: a corpus is a list of
documents, a document is a list of sections, and references are
checked against lists. The shape follows Lexifina's lean-us-law:
the corpus as plain Lean values, faults as data, checks as
decidable functions whose results the generated files prove with
`decide`. Core Lean only, no Mathlib.
-/

namespace Corpus

/-- One numbered subdivision inside a section, encoded as
    `"kind:label"`, for example `"ss:(1)"` for a subsection or
    `"def:personal information"` for a definition. The kinds are
    the adapter's; `corpus.json` documents them per corpus. -/
abbrev Sub := String

/-- One section of a document. `ctx` is the numbering context
    (`"body"`, `"sch1"` for the first schedule, a control family,
    and so on). Numbering can restart in a new context, so a
    section's identity is the pair (ctx, label), never the label
    alone. -/
structure Section where
  ctx : String
  label : String
  subs : List Sub
  deriving DecidableEq, Repr

/-- One document of the corpus as structural data.
    References are (site, target, position) triples. The position
    is the target's place in the list it must be found in: the
    document's own section labels for `internalRefs`, the corpus
    index for `externalRefs`, the document's defined terms for
    `defRefs`. A target that is not in its list carries the length
    of the list as its position, which is out of range.

    Keeping the position beside the target lets the kernel check
    resolution with one list lookup and one string comparison per
    reference. The scan form (search the whole list for each
    reference) ran out of kernel memory on the largest documents of
    lean-canadian-law (the Criminal Code and the Income Tax Act).
    The generator assigns the position; each check below proves the
    assignment right or wrong against the list itself, in Lean.

    A site is `"ctx:label"` of the citing section, or
    `"frontmatter"` for references before the first section. -/
structure Document where
  id : String
  title : String
  sections : List Section
  defs : List String
  internalRefs : List (String × String × Nat)
  externalRefs : List (String × String × Nat)
  defRefs : List (String × String × Nat)
  deriving DecidableEq, Repr

/-- The flat list of section labels of a document, in order. -/
def labels (d : Document) : List String :=
  d.sections.map fun s => s.label

/-- The element at a position, if any. Written out so the kernel
    reduces it without relying on library lemmas. -/
def nth? : List String → Nat → Option String
  | [], _ => none
  | x :: _, 0 => some x
  | _ :: xs, n + 1 => nth? xs n

/-- The references that do not resolve against a list: the
    position carried by each reference must hold exactly the
    target it names. Returns the (site, target) pairs that fail,
    in order. An empty list is a pass. -/
def resolveFaults (xs : List String) (refs : List (String × String × Nat)) :
    List (String × String) :=
  refs.filterMap fun r =>
    if nth? xs r.2.2 == some r.2.1 then none else some (r.1, r.2.1)

/-- Faults of a concatenation are the concatenated faults. The
    generated files use it to prove a large document chunk by
    chunk: the kernel's memory is per declaration, so one theorem
    per chunk of references keeps each check small. -/
theorem resolveFaults_append (xs : List String) (a b : List (String × String × Nat)) :
    resolveFaults xs (a ++ b) = resolveFaults xs a ++ resolveFaults xs b := by
  simp [resolveFaults, List.filterMap_append]

/-- Internal references that point at no section of this
    document, checked against its label list. -/
def internalFaults (d : Document) : List (String × String) :=
  resolveFaults (labels d) d.internalRefs

/-- External references that do not resolve against the corpus
    index: the documents of the corpus, then the catalog of other
    documents it recognises. -/
def externalFaults (index : List String) (d : Document) : List (String × String) :=
  resolveFaults index d.externalRefs

/-- Definition references whose term is not defined in this same
    document. The check is local scope by design: a term defined
    in another document is a fault here. -/
def defRefFaults (d : Document) : List (String × String) :=
  resolveFaults d.defs d.defRefs

end Corpus
