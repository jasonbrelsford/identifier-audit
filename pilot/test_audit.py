#!/usr/bin/env python3
"""Self-check on synthetic examples. Run: python3 test_audit.py"""
from audit import load_hgnc, classify, corrupted_candidate, audit_paper

approved, prev, alias = load_hgnc()

# valid approved symbol
assert classify("TP53", approved, prev, alias) == ("valid", "TP53")
# SEPT2 was renamed SEPTIN2; MARCH1 was renamed MARCHF1 (Excel-date renames)
v, cur = classify("SEPT2", approved, prev, alias)
assert v.startswith("outdated") and cur == "SEPTIN2", (v, cur)
v, cur = classify("MARCH1", approved, prev, alias)
assert v.startswith("outdated") and cur == "MARCHF1", (v, cur)
# Excel corruption mapping
cand, cur = corrupted_candidate("2", "Sep", approved, prev, alias)
assert (cand, cur) == ("SEPT2", "SEPTIN2"), (cand, cur)
cand, cur = corrupted_candidate("1", "Mar", approved, prev, alias)
assert (cand, cur) == ("MARCH1", "MARCHF1"), (cand, cur)
# non-symbol word / ambiguous word excluded
assert classify("CAT", approved, prev, alias)[0] in ("valid", "excluded-ambiguous")
assert classify("ZZZZ9", approved, prev, alias) == ("unknown", None)
assert classify("THE", approved, prev, alias)[0] != "outdated-prev"

# end-to-end on synthetic XML
xml = b"""<article><body>
<p>The <italic>TP53</italic> gene and the SEPT2 gene were sequenced; a mutation
in MARCH1 was also reported in this genomic study of human patients.</p>
<p>Expression of 2-Sep was measured by PCR in the control group samples.</p>
<p>The CAT sat on the mat near the MARCH meeting in September.</p>
</body></article>"""
findings = audit_paper(xml, approved, prev, alias)
by = {(f["token"], f["verdict"]) for f in findings}
assert ("TP53", "valid") in by, by
assert any(t == "SEPT2" and v.startswith("outdated") for t, v in by), by
assert any(t == "MARCH1" and v.startswith("outdated") for t, v in by), by
assert ("2-Sep", "corrupted") in by, by
print("all self-checks passed:", sorted(by))
