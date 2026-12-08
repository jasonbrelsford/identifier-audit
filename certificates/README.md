# Lean proof certificates for audit verdicts

Milestone 1 of applying AI-math machinery (AlphaProof-style machine-checked
proofs) to scientific identifier auditing.

## Idea

Our audit verdicts are deterministic: "SEPT2 is an outdated symbol; the
approved symbol is SEPTIN2, under the HGNC complete set downloaded
2026-12-08 (SHA-256 `e6f1e245…d90526`)." Today, believing that means
trusting our validator code. A **certificate** turns it into something
anyone can check without trusting us:

1. `generate_certificate.py` takes a verdict and the pinned reference file
   and emits a small Lean 4 source file encoding an *excerpt* of the
   reference: the deciding row (HGNC id, approved symbol, previous-symbol
   list) and, for outdated verdicts, the symbol's predecessor/successor in
   the sorted approved-symbol list — plus a commitment to the whole
   reference (name, download date, SHA-256).
2. The file states the verdict as a Lean theorem and proves it by
   `decide`. `lean certificate.lean` succeeding means Lean's kernel has
   verified the verdict follows from the excerpt.
3. `check_certificates.py` runs that kernel check, and with `--reference`
   also confirms the excerpt (row, neighbours, hash) matches the pinned
   reference file on disk.

Examples (synthetic/example verdicts, no paper findings):
`examples/sept2-outdated.lean`, `examples/march1-outdated.lean`,
`examples/tp53-valid.lean`. All three pass both checks; tampering with
either the claim or the excerpt makes the corresponding check fail.

## What a certificate does and does not prove

**Proves:** given the excerpt, the verdict is correct — the symbol really
is in that row's previous-symbol list, the approved symbol really is the
stated replacement, and the symbol sits strictly between two approved
symbols in sorted order (where it would appear if it were approved).

**Does not prove by itself:** that the excerpt faithfully comes from the
pinned reference. That link is anchored by the published SHA-256: download
the reference, check its hash matches the certificate, and confirm the row
and neighbours — `check_certificates.py --reference` automates exactly
that. So the trust chain is: Lean kernel (proof) + one hash (reference
identity) + a row comparison anyone can redo. No trust in our audit code,
extraction rules, or say-so is required for the verdict itself. (Whether a
flagged token in a paper *meant* the gene is a separate, human-verified
question — see the pilot's precision discussion. Certificates cover the
identifier verdict, not the interpretation.)

A stronger future version could replace the neighbour-gap excerpt with a
Merkle non-membership proof against a published root over the sorted
approved list, removing even the adjacency check against the full file.
The current design is deliberately simple and honest about its anchor.

## Usage

```sh
# Generate (reference = pinned HGNC TSV)
python3 generate_certificate.py --reference hgnc_complete_set.txt \
  --reference-date 2026-12-08 --symbol SEPT2 \
  --class outdated-previous --replacement SEPTIN2 --out sept2.lean

# Check with Lean (toolchain pinned: leanprover/lean4:v4.14.0 via elan)
python3 check_certificates.py                 # examples/*.lean, kernel check
python3 check_certificates.py --reference hgnc_complete_set.txt
```

CI (`.github/workflows/certificates.yml`) installs the pinned Lean
toolchain and kernel-checks the example certificates on every push/PR
touching `certificates/`.

## Generalizing to HLA-Verify

The same shape applies to allele-validity verdicts under a pinned
IPD-IMGT/HLA release: the excerpt is the deciding allele record(s) from
that release, the commitment is the release version + file hash, and the
theorem states validity/invalidity (or renamed-to) exactly as the audit
claimed. A customer or reviewer then verifies the proof and one hash
instead of trusting a black-box API verdict. (No HLA findings are
published here; this is the method only, per the disclosure policy.)
