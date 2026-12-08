# Pilot: human gene symbols in open-access papers

First pilot audit for [identifier-audit](https://github.com/jasonbrelsford/identifier-audit):
how often do recent open-access genetics papers use outdated, corrupted, or
invalid human gene symbols?

## Pinned reference

- HGNC complete gene set, downloaded 2026-12-08 from
  https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt
- SHA-256: `e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526`
- 45,601 records in file; approved symbols + previous symbols + alias symbols used.
- The reference file itself is not committed (17 MB, updated upstream);
  re-download and check the checksum to reproduce exactly.

## Sample

Europe PMC, open-access full text only. Query in `fetch_papers.py`:
human, title contains gene/genomic/mutation/variant, first published
2023-01-01 to 2026-12-08. Full-text XML fetched per paper.
Per-paper identifiers and findings are private (see disclosure policy in the
repo root); only aggregate results are published in `RESULTS.md`.

## Method

`audit.py` — deterministic, no LLM in the verdict path. Extraction and
verdict rules are documented in the module docstring: italic markup or
gene-context keywords gate candidacy; approved = valid, previous/alias =
outdated, Excel date patterns mapping to known symbols = corrupted, and a
strict italic+digit+context rule for invalid candidates. Ambiguous common
words are stoplisted. Precision is estimated by hand-verifying a sample of
flags (see RESULTS.md).

## Run

```sh
python3 fetch_papers.py   # sample + full-text XML into data/
python3 test_audit.py     # synthetic self-checks
python3 audit.py          # aggregate counts; raw per-paper JSON stays local/private
```

## Limits

Pilot estimate, not a field-wide prevalence study. Title-keyword sampling
overweights genetics-forward papers; supplementary files (where Excel
corruption mostly lives) are not audited; alias symbols can be legitimate
in context; recall is deliberately sacrificed for precision.
