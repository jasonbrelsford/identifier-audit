# Supplement audit results: gene symbols in supplementary spreadsheets

Aggregate results only. No paper or author is named here; per-paper findings
are private pending hand-verification and author notification, per the
disclosure policy in the repo root. No author or journal was contacted.

## Setup

- **Pinned reference:** HGNC complete gene set downloaded 2026-12-08,
  SHA-256 `e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526`
  — identical to the full-text pilot pin, verified before this run.
- **Sample:** two cohorts of open-access papers (Europe PMC, 2023–2026):
  an expression sample (RNA-seq / transcriptomic / differential-expression
  titles, has supplements; 500 sampled) and the pilot sample
  (genetics-forward titles). Europe PMC supplementary-file downloads were
  extremely slow on 2026-12-08 (tens of seconds per paper, degrading under
  parallelism), so fetching stopped early: supplements were retrieved for
  109 papers (72 expression + 37 pilot), of which **36 had spreadsheet
  supplements** (27 + 9). This is well below the 150–300 target; rates below
  are pilot-scale with wide uncertainty, and the recurring workflow in
  `supplement-audit.yml` is how this scales.
- **Files:** 113 spreadsheet-like files kept; 112 parsed
  (104 xlsx, 7 csv, 1 txt), 1 failed (.xls, unsupported parser).
- **Method:** deterministic validator, no LLM in the verdict path. Verdicts
  restricted to gene-symbol columns (header match or ≥5 exact symbol
  matches). See `audit_supplements.py` docstring and README.

## Headline numbers

Denominators matter. Of 36 papers with spreadsheet supplements, 24 had
recognisable gene-symbol columns with valid approved symbols
(394,364 valid symbol cells).

| Class | Tokens | Papers | % of 36 w/ sheets | % of 24 gene-list |
|---|---|---|---|---|
| Excel-corrupted (date) | 48 | 3 | 8.3% | 12.5% |
| Excel-corrupted (sci-notation candidate) | 0 | 0 | 0% | 0% |
| Outdated (previous symbol) | 5,294 | 18 | 50% | 75% |
| Valid approved symbol | 394,364 | 24 | 67% | 100% |

All 3 corrupted-date papers were in the expression cohort; 0 in the pilot
cohort. Top mangled symbols: MARCH1 (7), MARCH2 (5), SEPT6/SEPT9/SEPT4 (3
each), SEPT1/2/3/7/11, MARCH5/9, DEC1 (2 each). One paper's differential-
expression tables alone contained 45 mangled cells spanning the SEPTIN and
MARCHF families — the classic signature of a gene list that passed through
Excel with default formatting.

## Hand-verification and precision

Every corrupted-date flag was inspected in context:

- 46 of 48 tokens are genuine Excel date corruption in human gene-symbol
  columns (date cells where the symbol belongs, Ensembl IDs and expression
  statistics in neighbouring columns).
- 2 tokens (MARCH1, twice) are in a non-human (chicken Ensembl) gene list —
  still a mangled symbol, but not a human-gene error.
- An early rule version produced 43 extra false positives from the protein
  name "septin 6/7" matching a Sep-6 date pattern; the month regex was
  tightened and the audit re-run. Reported numbers are post-fix.

Precision-adjusted: **2 of 36 papers (5.6%), or 2 of 24 gene-list papers
(8.3%), contain confirmed human Excel-corrupted gene symbols.** That is
below the published 20–31% (2016/2021), plausibly because of the small
sample, conservative gene-column restriction, recent publication years
(post-rename awareness), and expression papers whose symbol columns come
from pipeline annotation rather than hand-edited lists. It is not evidence
the problem is solved: when it occurs, it occurs dozens of times per paper.

**Outdated symbols are the bigger supplement story:** 75% of gene-list
papers contain previous HGNC symbols (5,294 tokens, ~1.3% of symbol cells;
top: SH3D21, HIF1A-AS3, TNKS1BP1, TNFAIP8L3, TMEM30A). Spot-checked contexts
are genuine gene-list rows, so precision is high. This is mostly annotation-
version lag in pipelines, cosmetic for humans, silently breaking for
automated joins on current symbols — the same failure mode as the pilot's
full-text outdated symbols, at much higher paper-level prevalence.

**Scientific-notation corruption: 0 candidates** in gene columns.

## Caveats

- Small, fetch-truncated sample (36 papers with sheets); treat percentages
  as order-of-magnitude. Fetch truncation was by download completion, not
  by paper content, but completion order may correlate with supplement size.
- Expression-title sampling overweights gene-list papers by design; pilot
  cohort had almost no spreadsheet supplements (9/37 fetched).
- Gene-column restriction misses corruption in unlabelled columns and in
  .docx/.pdf/.zip supplements (not parsed); .xls not parsed.
- "Outdated" is vs. the 2026-12-08 HGNC pin, not necessarily wrong at
  publication or under the annotation version the authors used.
- One corrupted paper dominates token counts; paper-level rates are the
  honest headline.
