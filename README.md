# identifier-audit

Deterministic validation of scientific identifiers against pinned references.

Published papers are full of machine-checkable names and codes: gene symbols,
HGVS variant descriptions, HLA allele names, chemical identifiers, trial
registration numbers. When those identifiers are invalid, outdated, or
corrupted (Excel turning `SEPT2` into `2-Sep` is the famous example), the
error propagates into every database, meta-analysis, and clinical pipeline
that reuses the paper.

This project builds validators that check identifiers the way a compiler
checks types: deterministically, against a pinned reference version, with a
full audit trail. Same input + same pinned reference + same code version =
same verdict, every time. No LLM in the verdict path.

## What is public, what is private

- **Public (this repo):** methods, validator code, reference-pinning
  approach, synthetic examples, and aggregate statistics.
- **Private:** findings naming specific papers or authors. A finding stays
  private until it is hand-verified and the authors have been notified and
  given a chance to correct. See [DISCLOSURE.md](DISCLOSURE.md).

We do not accuse people before findings are proven. An automated flag is an
inconsistency to verify, not an allegation.

## Identifier systems

Planned, in order:

1. Human gene symbols (HGNC) — invalid, outdated, and spreadsheet-corrupted symbols
2. HGVS variant descriptions — syntax and reference-transcript consistency
3. HLA allele names (IPD-IMGT/HLA) — method description; findings remain private

## Method in one paragraph

Extract candidate identifiers from open-access full text, validate each one
deterministically against a pinned reference release, and record the verdict
with the reference version and code version attached. Extraction may use
regex or an LLM; the verdict never does. Aggregate error rates are published;
individual findings follow the disclosure policy.
