/-!
# Corpus.Rules: typed rules over a corpus

Ported from `CaLaw/Rules.lean` of Richardson Dackam's
lean-canadian-law (MIT), with neutral names. A rule records the
kind of norm a provision states, the provision it comes from, a
one-sentence statement in our words, the conditions the provision
attaches, its override edges, and a verbatim quote of the source
words. `tools/check_rules.py` checks the quote and the override
words against the provision text in `corpus.json` (executable
layer); the theorems in each rendered `Rules/*.lean` file are
proved by `decide` (kernel layer).

Representation choices:

- A rule is data, not a formula. A second reader measures whether
  the encoding is faithful; nothing here claims that reasoning
  over the corpus is automated.
- Overrides are edges, not deletions. A provision that says
  "subject to X", "notwithstanding Y", "for greater certainty" or
  "except ..." keeps its own rule, and the edge names the target
  provision and quotes the override words. A target that is not
  encoded in the same block (another document, a whole part, a
  fact) carries `targetEncoded = false`.
- Nine rule kinds, five override kinds, and exact amounts as a
  numerator/denominator pair (Lean core has no arithmetic
  instances for its own rational type, and no rounding rule is
  invented).
-/

namespace Corpus.Rules

/-- The kind of norm a provision states. -/
inductive RuleKind where
  | duty
  | prohibition
  | permission
  | power
  | definition
  | penalty
  | exemption
  | applicationGate
  | saving
  deriving DecidableEq, Repr

/-- How one provision overrides, limits or clarifies another.
    `deeming` is the fiction case: the provision directs that a
    thing be treated as another thing. -/
inductive OverrideKind where
  | subjectTo
  | notwithstanding
  | forGreaterCertainty
  | exception
  | deeming
  deriving DecidableEq, Repr

/-- One override edge out of a rule. `target` is the provision
    designation overridden, or, when the override aims outside the
    block, the words that name the target. `words` quotes the
    override words in the source. `note` records anything the
    second reader needs to know about the edge. -/
structure OverrideEdge where
  kind : OverrideKind
  target : String
  targetEncoded : Bool
  words : String
  note : String
  deriving DecidableEq, Repr

/-- An exact quantity: `num / den` of the unit in play. Equality
    and order are by cross-multiplication, so values need no
    normalisation and every operation reduces in the kernel. -/
structure Amount where
  num : Int
  den : Nat
  deriving DecidableEq, Repr

/-- A whole number of units as an amount. -/
def Amount.ofInt (n : Int) : Amount := ⟨n, 1⟩

def amountEq (a b : Amount) : Bool := a.num * b.den == b.num * a.den

def amountLe (a b : Amount) : Bool := a.num * b.den ≤ b.num * a.den

def amountAdd (a b : Amount) : Amount :=
  ⟨a.num * b.den + b.num * a.den, a.den * b.den⟩

def amountSub (a b : Amount) : Amount :=
  ⟨a.num * b.den - b.num * a.den, a.den * b.den⟩

def amountMul (a b : Amount) : Amount := ⟨a.num * b.num, a.den * b.den⟩

def amountMin (a b : Amount) : Amount := if amountLe a b then a else b

def amountMax (a b : Amount) : Amount := if amountLe a b then b else a

/-- The amount, if any, by which `a` exceeds `b`, floored at zero. -/
def amountExcess (a b : Amount) : Amount := amountMax (Amount.ofInt 0) (amountSub a b)

/-- A typed arithmetic expression over amounts, for provisions
    that compute. Variables are named amounts computed elsewhere;
    an environment supplies their values. -/
inductive Expr where
  | lit : Amount → Expr
  | var : String → Expr
  | add : Expr → Expr → Expr
  | sub : Expr → Expr → Expr
  | mul : Expr → Expr → Expr
  | rate : Amount → Expr → Expr
  | lesser : Expr → Expr → Expr
  | greater : Expr → Expr → Expr
  | excess : Expr → Expr → Expr
  deriving DecidableEq, Repr

/-- Look up a variable; an unbound variable is zero. -/
def lookupAmount (env : List (String × Amount)) (n : String) : Amount :=
  match env with
  | [] => Amount.ofInt 0
  | (k, v) :: rest => if k == n then v else lookupAmount rest n

/-- Evaluate an expression under an environment. -/
def evalExpr (env : List (String × Amount)) : Expr → Amount
  | .lit q => q
  | .var n => lookupAmount env n
  | .add a b => amountAdd (evalExpr env a) (evalExpr env b)
  | .sub a b => amountSub (evalExpr env a) (evalExpr env b)
  | .mul a b => amountMul (evalExpr env a) (evalExpr env b)
  | .rate r e => amountMul r (evalExpr env e)
  | .lesser a b => amountMin (evalExpr env a) (evalExpr env b)
  | .greater a b => amountMax (evalExpr env a) (evalExpr env b)
  | .excess a b => amountExcess (evalExpr env a) (evalExpr env b)

/-- One encoded rule. `provision` is the designation of the
    provision encoded; `sectionLabel` is its section label in the
    structural layer. `statement` is the rule in our words; `quote`
    is the source's words, verbatim from the section text in
    `corpus.json`. `formula`, `amounts` and `defLinks` default to
    empty. -/
structure Rule where
  id : String
  provision : String
  sectionLabel : String
  kind : RuleKind
  actor : String
  statement : String
  conditions : List String
  overrides : List OverrideEdge
  quote : String
  formula : Option Expr := none
  amounts : List (String × Amount) := []
  defLinks : List String := []
  deriving DecidableEq, Repr

/-- All rule ids in the list are distinct. -/
def idsUnique (rules : List Rule) : Bool :=
  (rules.map (·.id)).eraseDups.length == rules.length

/-- Every rule's section exists in the given section label list. -/
def sectionsExist (labels : List String) (rules : List Rule) : Bool :=
  rules.all (fun r => labels.contains r.sectionLabel)

/-- Prefix check on character lists. `String.startsWith` does not
    reduce in the kernel in Lean 4.23, so the check below is stated
    on `String.toList`. -/
def charsPrefixOf : List Char → List Char → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && charsPrefixOf as bs

/-- The provision is the section label itself, or the label
    followed by a subdivision designation that starts with one of
    the corpus's `openers` (for example `'('` in `"8(2)(a)"`).
    The opener rule keeps `"80(1)"` from matching label `"8"`. -/
def provisionMatchesSection (openers : List Char) (provision label : String) : Bool :=
  provision == label ||
    openers.any (fun c => charsPrefixOf (label.toList ++ [c]) provision.toList)

/-- Every rule's provision designation matches its section label. -/
def provisionsMatchSections (openers : List Char) (rules : List Rule) : Bool :=
  rules.all (fun r => provisionMatchesSection openers r.provision r.sectionLabel)

/-- Every rule carries a non-empty source quote. -/
def quotesPresent (rules : List Rule) : Bool :=
  rules.all (fun r => !r.quote.isEmpty)

/-- Every override edge marked `targetEncoded` resolves to the
    provision of some rule in the same list. -/
def overridesResolve (rules : List Rule) : Bool :=
  rules.all (fun r => r.overrides.all (fun o =>
    !o.targetEncoded || rules.any (fun r2 => r2.provision == o.target)))

/-- Every definition link names a rule in the definition list. -/
def defLinksResolve (definitionIds : List String) (rules : List Rule) : Bool :=
  rules.all (fun r => r.defLinks.all (fun d => definitionIds.contains d))

/-- A named override edge exists: rule `id` carries an override of
    kind `kind` aimed at `target`. Used for combination theorems:
    facts about how encoded rules interact, proved over the
    encoding, not conclusions about the corpus. -/
def edgeExists (rules : List Rule) (id target : String)
    (kind : OverrideKind) : Bool :=
  rules.any (fun r => r.id == id && r.overrides.any
    (fun o => o.target == target && o.kind == kind))

end Corpus.Rules
