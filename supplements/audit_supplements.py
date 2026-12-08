#!/usr/bin/env python3
"""Deterministic audit of gene symbols in supplementary spreadsheets.

No LLM in the verdict path. Reference: same pinned HGNC complete set as the
full-text pilot (downloaded 2026-12-08, SHA-256
e6f1e245ac6bf195bb71f5b7f0f19f0eff29aebb566efa93a75caae8d0d90526).

Why supplements: Excel famously converts gene symbols like SEPT2, MARCH1 and
DEC1 into dates (2-Sep, 1-Mar, 1-Dec). In a saved workbook the mangled value
is usually an actual date cell, not text. This audit therefore checks:
  corrupted-date   a date/datetime cell (or d-Mon / Mon-d text) in a
                   gene-symbol column whose day+month maps back to a known
                   previous/approved symbol (Sep 2 -> SEPT2, Mar 1 -> MARCH1,
                   Dec 1 -> DEC1, Oct 4 -> OCT4, ...)
  corrupted-sci    scientific-notation text (e.g. 1.00E+02) in a gene column;
                   candidate class only, reported separately
  outdated         cell exactly equals a previous HGNC symbol (not also an
                   approved symbol for another gene), in a gene column
  valid            cell exactly equals an approved symbol, in a gene column

Gene column = header cell matches gene|symbol|hgnc, OR the column contains
>=5 cells that exactly match approved/previous symbols. Restricting verdicts
to gene columns is what separates mangled symbols from genuine dates in
date columns. Recall is sacrificed for precision, deliberately.

Outputs aggregate JSON to stdout; per-paper findings JSON stays local/private.
"""
import collections, csv, datetime, json, pathlib, re, sys

HERE = pathlib.Path(__file__).parent
HGNC = HERE.parent / "pilot" / "data" / "hgnc_complete_set.txt"
FILES = HERE / "data" / "files"

MONTH_SYMBOL = {1: "JAN", 2: "FEB", 3: "MARCH", 4: "APR", 5: "MAY", 6: "JUN",
                7: "JUL", 8: "AUG", 9: "SEPT", 10: "OCT", 11: "NOV", 12: "DEC"}
# Only months whose stem+number is a documented Excel-mangled symbol family.
MANGLE_MONTHS = {3, 9, 10, 12}  # MARCHn, SEPTn, OCTn, DECn
# Month must be abbreviation or full month name, immediately followed by a
# separator/end -- "septin 6" (a protein name) must NOT match as Sep-6.
_MONTH = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE_TEXT = re.compile(r"^\s*(\d{1,2})[-\s/]" + _MONTH + r"\s*$", re.I)
DATE_TEXT2 = re.compile(r"^\s*" + _MONTH + r"[-\s/](\d{1,2})\s*$", re.I)
MONTH_NUM = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
MONTH_NUM["sept"] = 9
SCI = re.compile(r"^\s*\d+(\.\d+)?[Ee]\+\d+\s*$")
HEADER = re.compile(r"gene|symbol|hgnc", re.I)
SYMBOLISH = re.compile(r"^[A-Z][A-Z0-9\-]{1,14}$")

def load_hgnc(path=HGNC):
    approved, prev = {}, {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["status"] != "Approved":
                continue
            sym = row["symbol"].strip()
            approved[sym] = sym
            for s in (row.get("prev_symbol") or "").split("|"):
                s = s.strip()
                if s:
                    prev.setdefault(s, []).append(sym)
    return approved, prev

def mangled_symbol(month, day, approved, prev):
    """Map a date back to a symbol if month/day form a known symbol."""
    if month not in MANGLE_MONTHS or not (1 <= day <= 31):
        return None
    cand = f"{MONTH_SYMBOL[month]}{day}"
    if cand in prev:
        return cand, prev[cand]
    if cand in approved:
        return cand, [cand]
    return None

def read_sheets(path):
    """Yield (sheet_name, rows) where rows are lists of cell values."""
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        for ws in wb.worksheets:
            yield ws.title, ws.iter_rows(values_only=True)
        wb.close()
    elif suffix in (".csv", ".tsv", ".txt"):
        text = path.read_bytes()[:20_000_000].decode("utf-8", "replace")
        delim = "\t" if suffix == ".tsv" or text.count("\t") > text.count(",") else ","
        yield path.name, list(csv.reader(text.splitlines(), delimiter=delim))
    else:
        raise ValueError(f"unsupported {suffix}")

def audit_sheet(rows, approved, prev):
    """Return (flag_findings, valid_count, valid_unique) for one sheet.

    Streams rows: buffers the first 2000 to determine gene columns, then
    processes the rest without materialising huge sheets. Valid symbols are
    counted, not stored (gene lists run to tens of thousands of rows)."""
    import itertools
    it = iter(rows)
    head = [list(r) for r in itertools.islice(it, 2000)]
    if not head:
        return [], 0, set()
    ncols = max(len(r) for r in head)
    def cell(r, c):
        return r[c] if c < len(r) else None
    gene_cols = set()
    for c in range(ncols):
        header_hit = any(isinstance(cell(r, c), str) and HEADER.search(cell(r, c))
                         for r in head[:5])
        symbol_cells = sum(1 for r in head
                           if isinstance(cell(r, c), str)
                           and (cell(r, c).strip() in approved
                                or cell(r, c).strip() in prev))
        if header_hit or symbol_cells >= 5:
            gene_cols.add(c)
    findings, valid_count, valid_unique = [], 0, set()
    if not gene_cols:
        return findings, valid_count, valid_unique
    for ri, r in enumerate(itertools.chain(head, it)):
        r = list(r)
        for c in gene_cols:
            v = cell(r, c)
            if isinstance(v, (datetime.datetime, datetime.date)):
                m = mangled_symbol(v.month, v.day, approved, prev)
                if m:
                    findings.append({"class": "corrupted-date", "value": v.isoformat(),
                                     "symbol": m[0], "current": m[1], "row": ri,
                                     "col": c,
                                     "context": [str(cell(r, cc))[:40] for cc in range(min(len(r), 8))]})
            elif isinstance(v, str):
                s = v.strip()
                if not s:
                    continue
                if s in approved:
                    valid_count += 1; valid_unique.add(s); continue
                dm = DATE_TEXT.match(s) or DATE_TEXT2.match(s)
                if dm:
                    if dm.re is DATE_TEXT:
                        day, mon = int(dm.group(1)), dm.group(2).lower()
                    else:
                        mon, day = dm.group(1).lower(), int(dm.group(2))
                    m = mangled_symbol(MONTH_NUM[mon[:3]], day, approved, prev)
                    if m:
                        findings.append({"class": "corrupted-date", "value": s,
                                         "symbol": m[0], "current": m[1], "row": ri,
                                         "col": c,
                                         "context": [str(cell(r, cc))[:40] for cc in range(min(len(r), 8))]})
                        continue
                if SCI.match(s):
                    findings.append({"class": "corrupted-sci-candidate", "value": s,
                                     "symbol": None, "current": None, "row": ri,
                                     "col": c,
                                     "context": [str(cell(r, cc))[:40] for cc in range(min(len(r), 8))]})
                elif s in prev and SYMBOLISH.match(s) and (any(ch.isdigit() for ch in s) or len(s) >= 5):
                    findings.append({"class": "outdated", "value": s, "symbol": s,
                                     "current": prev[s], "row": ri, "col": c,
                                     "context": [str(cell(r, cc))[:40] for cc in range(min(len(r), 8))]})
    return findings, valid_count, valid_unique

def main():
    approved, prev = load_hgnc()
    manifest = json.loads((HERE / "data" / "manifest.json").read_text())
    per_paper, parse_stats = {}, collections.Counter()
    for rec in manifest:
        if not rec["kept"]:
            continue
        findings = []
        valid_count, valid_unique = 0, set()
        for fname in rec["kept"]:
            path = FILES / rec["pmcid"] / fname
            ext = path.suffix.lower().lstrip(".")
            try:
                for sheet, rows in read_sheets(path):
                    sheet_flags, vc, vu = audit_sheet(rows, approved, prev)
                    valid_count += vc; valid_unique |= vu
                    for f in sheet_flags:
                        f.update(file=fname, sheet=sheet)
                        findings.append(f)
                parse_stats[f"parsed:{ext}"] += 1
            except Exception as e:
                parse_stats[f"failed:{ext}:{type(e).__name__}"] += 1
        per_paper[rec["pmcid"]] = {"doi": rec.get("doi"), "cohort": rec.get("cohort"),
                                   "valid_count": valid_count,
                                   "valid_unique": len(valid_unique),
                                   "findings": findings}
    (HERE / "data" / "audit_raw.json").write_text(json.dumps(per_paper))
    papers = len(per_paper)
    def papers_with(cls):
        return sum(1 for v in per_paper.values()
                   if any(f["class"] == cls for f in v["findings"]))
    def tokens(cls):
        return sum(1 for v in per_paper.values() for f in v["findings"] if f["class"] == cls)
    top = collections.Counter(f["symbol"] for v in per_paper.values()
                              for f in v["findings"] if f["class"] == "corrupted-date")
    top_out = collections.Counter(f["symbol"] for v in per_paper.values()
                                  for f in v["findings"] if f["class"] == "outdated")
    print(json.dumps({
        "papers_with_spreadsheet_supplements": papers,
        "parse_stats": dict(parse_stats),
        "papers_with_valid": sum(1 for v in per_paper.values() if v["valid_count"]),
        "valid_tokens": sum(v["valid_count"] for v in per_paper.values()),
        "papers_with_corrupted_date": papers_with("corrupted-date"),
        "corrupted_date_tokens": tokens("corrupted-date"),
        "papers_with_corrupted_sci_candidate": papers_with("corrupted-sci-candidate"),
        "corrupted_sci_tokens": tokens("corrupted-sci-candidate"),
        "papers_with_outdated": papers_with("outdated"),
        "outdated_tokens": tokens("outdated"),
        "top_corrupted": top.most_common(15),
        "top_outdated": top_out.most_common(15),
    }, indent=1))

if __name__ == "__main__":
    main()
