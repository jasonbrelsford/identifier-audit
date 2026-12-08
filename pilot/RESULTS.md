# Pilot results: human gene symbols in open-access papers

Aggregate results only. No paper or author is named here; per-paper findings
are private pending hand-verification and author notification, per the
disclosure policy in the repo root.

## Setup

- **Pinned reference:** HGNC complete gene set downloaded 2026-12-08,
  SHA-256 `e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526`.
  45,601 approved symbols; 15,765 previous symbols; 43,498 alias symbols.
- **Sample:** 350 open-access papers with full text, sampled from Europe PMC
  (human; title contains gene/genomic/mutation/variant; first published
  2023-01-01 to 2026-12-08; 48,302 hits at sampling). Full-text XML via
  NCBI PMC efetch. Journal mix is broad (top journal 11/350 papers).
- **Method:** deterministic validator, no LLM in the verdict path.
  Conservative extraction (italic markup or gene-context keywords gate
  candidacy; ambiguous abbreviations stoplisted). See `audit.py` docstring.
  Recall is deliberately sacrificed for precision, so rates below are
  lower bounds for the classes measured.

## Headline numbers

| Class | Unique-per-paper tokens | Papers with ≥1 | Share of 350 |
|---|---|---|---|
| Valid approved symbol | 2,430 | 281 | 80.3% |
| Outdated (previous approved symbol) | 61 | 42 | 12.0% |
| Non-approved alias in use | 184 | 96 | 27.4% |
| Excel-corrupted (date pattern) | 0 | 0 | 0.0% |
| Invalid candidate (unverified) | 28 | 26 | 7.4% |

## Hand-verification and precision

All 61 outdated-previous flags and all 28 invalid candidates were
hand-checked against their surrounding text.

- **Outdated-previous: ~60% precision** for "superseded symbol used as the
  gene's name" (e.g. SEPT2 for SEPTIN2, MLL2/MLL3 for KMT2D/KMT2C,
  H3F3A/H3F3B for H3-3A/H3-3B, GBA for GBA1, KIAA1109, CECR1 for ADA2).
  The rest were disease/locus names, protein names, "also known as"
  synonym mentions (legitimate), or abbreviations coinciding with symbols.
  Precision-adjusted, roughly **7% of sampled papers** (42 × ~0.6 / 350)
  use at least one superseded gene symbol as a gene name. Most such errors
  look cosmetic for a human reader but meaning-changing for automated
  reuse: a database join on the old symbol silently misses or misfiles
  the gene.
- **Alias class is not an error class.** It is dominated by protein and
  common names (HER2, PD-L1, IL-6, PI3K) whose use is legitimate. It is
  reported for scale only and excluded from the headline.
- **Invalid candidates: ~25-35% precision.** A few look like genuine
  symbol typos (letter transpositions in otherwise clear gene context);
  most are protein names, other species' genes, or non-HGNC identifiers.
  This class is **discarded as a headline metric** and kept only as a
  hand-verification queue.
- **Excel corruption: 0 in full text.** Expected — date-mangled symbols
  live in supplementary spreadsheets, which this pilot did not audit.
  Published rates there are 20-31% of papers with supplementary gene
  lists (Ziemann et al. 2016; Abeysooriya et al. 2021). Auditing
  supplements is the obvious next step.

## Caveats

- Pilot estimate, not field-wide prevalence. Title-keyword sampling
  overweights genetics-forward papers; recent years only.
- A symbol valid at publication may have been renamed since; verdicts are
  against the 2026-12-08 pinned reference, so "outdated" means outdated
  now, not necessarily wrong when written.
- Conservative extraction misses non-italic, context-free symbol mentions,
  so true rates are higher than measured.
- No finding here has been through author notification; nothing in this
  file names a paper or author.
