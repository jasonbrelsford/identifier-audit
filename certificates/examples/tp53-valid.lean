/-
  Identifier-audit verdict certificate (Lean 4, no imports beyond core).

  Claim: "TP53" is the approved symbol for HGNC:11998.
  Verdict class: valid-approved
  Pinned reference: HGNC complete gene set, downloaded 2026-12-08
  Reference SHA-256: e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526

  Checking this file with `lean` proves the claim follows from the excerpt
  below. That the excerpt matches the pinned reference is anchored by the
  SHA-256 above: download the reference, verify the hash, and compare the
  row (and, for outdated verdicts, the approved-list neighbours).
-/

structure ReferenceRow where
  hgncId : String
  approvedSymbol : String
  prevSymbols : List String
deriving DecidableEq, Repr

def referenceName : String := "HGNC complete gene set"
def referenceDate : String := "2026-12-08"
def referenceSha256 : String := "e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526"

def referenceRow : ReferenceRow :=
  { hgncId := "HGNC:11998",
    approvedSymbol := "TP53",
    prevSymbols := [] }

-- No gap excerpt needed: the row itself carries the approved symbol.

theorem verdict :
    referenceRow.approvedSymbol = "TP53" := by
  decide
