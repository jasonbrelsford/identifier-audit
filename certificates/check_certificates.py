#!/usr/bin/env python3
"""Check identifier-audit Lean certificates.

Two independent checks:
  1. Lean kernel check: run `lean` on each certificate file. This proves
     the verdict follows from the excerpt encoded in the file.
  2. Excerpt check (optional, --reference): confirm each certificate's
     SHA-256 commitment, reference row, and approved-list neighbours match
     the pinned reference file on disk. This anchors the excerpt to the
     real reference.

Exit code is non-zero if any check fails.
"""
import argparse
import bisect
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_certificate import load_reference  # noqa: E402


def lean_check(paths, lean_bin):
    ok = True
    for p in paths:
        r = subprocess.run([lean_bin, p], capture_output=True, text=True)
        status = "OK " if r.returncode == 0 else "FAIL"
        print(f"[lean] {status} {p}")
        if r.returncode != 0:
            ok = False
            print(r.stdout[-2000:], r.stderr[-2000:], sep="\n")
    return ok


def excerpt_check(paths, reference_path):
    with open(reference_path, "rb") as f:
        ref_sha = hashlib.sha256(f.read()).hexdigest()
    rows = load_reference(reference_path)
    by_symbol = {r["symbol"]: r for r in rows}
    approved_sorted = sorted(by_symbol)
    ok = True
    for p in paths:
        text = open(p, encoding="utf-8").read()
        problems = []
        m = re.search(r'def referenceSha256 : String := "([0-9a-f]{64})"', text)
        if not m or m.group(1) != ref_sha:
            problems.append("SHA-256 commitment does not match reference file")
        m = re.search(r'hgncId := "([^"]+)",\s*\n\s*approvedSymbol := "([^"]+)",'
                      r'\s*\n\s*prevSymbols := \[([^\]]*)\]', text)
        if not m:
            problems.append("could not parse referenceRow")
        else:
            hgnc_id, approved, prev_raw = m.groups()
            prev = re.findall(r'"([^"]*)"', prev_raw)
            row = by_symbol.get(approved)
            if row is None or row["hgnc_id"] != hgnc_id or row["_prev"] != prev:
                problems.append("referenceRow does not match pinned reference")
        m = re.search(r'def approvedGap : List String := \[([^\]]*)\]', text)
        if m:
            gap = re.findall(r'"([^"]*)"', m.group(1))
            # The gap must be a pair of adjacent approved symbols.
            if len(gap) == 2:
                i = bisect.bisect_left(approved_sorted, gap[0])
                if i >= len(approved_sorted) or approved_sorted[i] != gap[0] \
                        or approved_sorted[i + 1] != gap[1]:
                    problems.append("approvedGap entries are not adjacent approved symbols")
        status = "OK " if not problems else "FAIL"
        print(f"[excerpt] {status} {p}" + ("" if not problems else ": " + "; ".join(problems)))
        ok = ok and not problems
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("certificates", nargs="*", help=".lean files (default: examples/*.lean)")
    ap.add_argument("--reference", help="pinned reference TSV for excerpt check")
    ap.add_argument("--lean", default=shutil.which("lean") or os.path.expanduser("~/.elan/bin/lean"))
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    paths = args.certificates or sorted(glob.glob(os.path.join(here, "examples", "*.lean")))
    if not paths:
        print("no certificates found", file=sys.stderr)
        return 2
    ok = lean_check(paths, args.lean)
    if args.reference:
        ok = excerpt_check(paths, args.reference) and ok
    print("ALL CHECKS PASSED" if ok else "CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
