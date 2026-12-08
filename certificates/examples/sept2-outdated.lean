/-
  Identifier-audit verdict certificate (Lean 4, no imports beyond core).

  Claim: "SEPT2" is an outdated (previous) symbol; the approved symbol is "SEPTIN2".
  Verdict class: outdated-previous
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
  { hgncId := "HGNC:7729",
    approvedSymbol := "SEPTIN2",
    prevSymbols := ["DIFF6", "NEDD5", "SEPT2"] }

def approvedGap : List String := ["SEPSECS-DT", "SEPTIN1"]
-- Predecessor/successor of "SEPT2" in the sorted approved-symbol list
-- of the pinned reference. "SEPT2" lies strictly between them, which is
-- where it would sit if it were approved. Confirming these really are the
-- neighbours requires the pinned file (hash above).

theorem verdict :
    "SEPT2" ∈ referenceRow.prevSymbols ∧
    referenceRow.approvedSymbol = "SEPTIN2" ∧
    "SEPT2" ∉ approvedGap ∧
    "SEPSECS-DT" < "SEPT2" ∧ "SEPT2" < "SEPTIN1" := by
  decide
