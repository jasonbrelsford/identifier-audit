# Methodology

## Design rules

1. **Deterministic verdicts.** A verdict is produced by code checking an
   identifier against a pinned reference release. LLMs may help extract
   candidate identifiers from text; they never decide validity.
2. **Pinned references.** Every verdict records the reference name, release
   version, and code version. Re-running with the same three inputs must
   reproduce the verdict exactly.
3. **Audit trail.** Each checked identifier keeps its source location
   (paper, section, table/figure where available), the extracted string,
   the normalized form, and the verdict with reason.
4. **Known false-positive rate.** A hand-verified sample accompanies every
   audit, so reported error rates come with measured precision.

## Why identifiers

Identifier errors are uniquely checkable: a gene symbol either exists in the
pinned HGNC release or it does not; an HGVS description either parses against
its reference transcript or it does not. Published error rates are high
(Excel-corrupted gene symbols alone appeared in roughly 20-31% of papers
with supplementary gene lists in 2016 and 2021 studies), and each error
silently propagates into downstream reuse.

## Scope limits

- Open-access full text only (e.g. PubMed Central OA subset), so audits are
  legal to run and reproduce.
- Validity and consistency of identifiers only. This project does not judge
  experimental design, statistical analysis, or scientific conclusions.
