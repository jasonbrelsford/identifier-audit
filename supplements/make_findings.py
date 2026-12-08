#!/usr/bin/env python3
"""Generate private per-paper findings markdown from audit_raw.json.
Output contains PMCID/DOI and must only go to the private findings repo."""
import json, pathlib, collections
HERE = pathlib.Path(__file__).parent
raw = json.loads((HERE / "data" / "audit_raw.json").read_text())
manifest = {r["pmcid"]: r for r in json.loads((HERE / "data" / "manifest.json").read_text())}
lines = ["# Supplement audit findings (PRIVATE)", "",
         "Per-paper findings from the 2026-12-08 supplementary-spreadsheet audit.",
         "Do not publish: aggregate results only in the public repo, per DISCLOSURE.md.",
         "No author/journal contacted.", ""]
for pmcid, v in sorted(raw.items()):
    flags = [f for f in v["findings"] if f["class"] != "valid"]
    if not flags:
        continue
    lines.append(f"## {pmcid} (doi: {v.get('doi')})")
    counts = collections.Counter(f["class"] for f in v["findings"])
    lines.append(f"Counts: {dict(counts)}")
    for f in flags[:50]:
        lines.append(f"- {f['class']}: `{f['value']}` -> {f['symbol']} (current: {f['current']}) "
                     f"in {f['file']} sheet={f['sheet']} row={f['row']} col={f['col']} "
                     f"context={f['context']}")
    if len(flags) > 50:
        lines.append(f"- … {len(flags)-50} more flags in audit_raw.json (local)")
    lines.append("")
out = HERE / "findings-private.md"
out.write_text("\n".join(lines))
print(out, len(lines))
