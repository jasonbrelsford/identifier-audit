#!/usr/bin/env python3
"""Synthetic self-checks for audit_supplements (no network, no HGNC file)."""
import datetime
from audit_supplements import audit_sheet, mangled_symbol

APPROVED = {"TP53": "TP53", "SEPTIN2": "SEPTIN2", "MARCHF1": "MARCHF1",
            "BRCA1": "BRCA1", "EGFR": "EGFR", "MYC": "MYC", "KRAS": "KRAS"}
PREV = {"SEPT2": ["SEPTIN2"], "MARCH1": ["MARCHF1"], "DEC1": ["BHLHE40"]}

assert mangled_symbol(9, 2, APPROVED, PREV)[0] == "SEPT2"
assert mangled_symbol(3, 1, APPROVED, PREV)[0] == "MARCH1"
assert mangled_symbol(12, 1, APPROVED, PREV)[0] == "DEC1"
assert mangled_symbol(9, 15, APPROVED, PREV) is None      # SEPT15 not a symbol
assert mangled_symbol(1, 2, APPROVED, PREV) is None       # January not a mangle family

rows = [["gene_symbol", "log2fc", "sample_date"],
        ["TP53", 1.2, datetime.date(2024, 9, 2)],
        ["BRCA1", -0.4, datetime.date(2024, 3, 1)],
        ["EGFR", 2.0, datetime.date(2024, 12, 1)],
        ["MYC", 0.1, datetime.date(2024, 1, 15)],
        ["KRAS", 0.3, datetime.date(2024, 6, 20)],
        [datetime.date(2023, 9, 2), 1.0, datetime.date(2024, 5, 5)],   # SEPT2 mangled
        ["1-Mar", 0.5, datetime.date(2024, 5, 6)],                      # MARCH1 mangled
        ["SEPT2", 0.7, datetime.date(2024, 5, 7)],                      # outdated, unmangled
        ["1.00E+02", 0.2, datetime.date(2024, 5, 8)]]                   # sci candidate
findings, valid_count, valid_unique = audit_sheet(rows, APPROVED, PREV)
by = {}
for f in findings:
    by.setdefault(f["class"], []).append(f["symbol"] or f["value"])
assert by["corrupted-date"] == ["SEPT2", "MARCH1"], by   # genuine dates in date col ignored
assert by["outdated"] == ["SEPT2"], by
assert by["corrupted-sci-candidate"] == ["1.00E+02"], by
assert valid_count == 5 and valid_unique == {"BRCA1","EGFR","KRAS","MYC","TP53"}
print("all self-checks pass")
