# Supplement audit: gene symbols in supplementary spreadsheets

Second audit for [identifier-audit](https://github.com/jasonbrelsford/identifier-audit),
following the full-text pilot in `../pilot/`. The pilot found zero
Excel-corrupted gene symbols in article full text; published work
(Ziemann et al. 2016; Abeysooriya et al. 2021) shows the corruption lives in
supplementary spreadsheets, where Excel converts symbols like SEPT2, MARCH1
and DEC1 into dates. This audit looks there.

## Pinned reference

Same as the pilot: HGNC complete gene set downloaded 2026-12-08,
SHA-256 `e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526`
(verified identical before this run). Re-download from
https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt
and check the checksum to reproduce exactly. The reference file is not
committed.

## Sample

Two cohorts (Europe PMC, open access, human, 2023–2026): an expression
sample (RNA-seq/transcriptomic/differential-expression titles, has
supplements — `fetch_sample.py`) and the pilot sample. The pilot sample
turned out to have almost no spreadsheet supplements (7/350 tagged in XML),
hence the expression cohort. Supplementary-file zips are fetched from
Europe PMC; only spreadsheet-like members (xlsx/xls/csv/tsv/txt) are kept
and parsed. Fetching on 2026-12-08 was truncated by Europe PMC latency;
see RESULTS.md for the achieved sample.
Per-paper identifiers and findings are private per the disclosure policy in
the repo root; only aggregate results are published in `RESULTS.md`.

## Method

`audit_supplements.py` — deterministic, no LLM in the verdict path.
Verdicts are restricted to gene-symbol columns (header matches
gene|symbol|hgnc, or ≥5 cells exactly match approved/previous symbols),
which is what separates mangled symbols from genuine dates:

- **corrupted-date** — date cell or `d-Mon` text in a gene column mapping
  back to a known symbol (Sep 2 → SEPT2, Mar 1 → MARCH1, Dec 1 → DEC1)
- **corrupted-sci-candidate** — scientific-notation text in a gene column
  (candidate class only)
- **outdated** — cell exactly equals a previous HGNC symbol
- **valid** — cell exactly equals an approved symbol

Precision is estimated by hand-verifying flagged cells in context
(see `RESULTS.md`). Recall is deliberately sacrificed for precision.

## Run

```sh
python3 fetch_sample.py             # expression sample -> data/sample.json
python3 fetch_supplements.py        # supplementary zips -> data/files/
python3 test_audit_supplements.py   # synthetic self-checks
python3 audit_supplements.py        # aggregate JSON; per-paper JSON stays private
```

Requires `openpyxl` for .xlsx parsing.

## Recurring runs

`supplement-audit.yml` (in this folder) is a scheduled GitHub Actions
workflow design for monthly re-audits on a fresh sample. It is **not live**:
workflow files cannot be added through the API integration used to publish
this folder, so it must be copied to `.github/workflows/` via the GitHub web
UI before it will run.

## Limits

Pilot-scale estimate, not field-wide prevalence. Title-keyword sampling
overweights genetics-forward papers; only papers with parseable spreadsheet
supplements contribute; .xls/.docx/.pdf supplements are counted as parse
failures, not audited; gene-column restriction misses corruption in
unlabelled columns; "outdated" is measured against the 2026-12-08 reference,
not necessarily wrong at publication.
