#!/usr/bin/env python3
"""Generate Lean 4 proof certificates for identifier-audit verdicts.

A certificate proves, in Lean's kernel, that a verdict follows from an
excerpt of a pinned reference file. The excerpt contains:

  * the full reference row that decides the verdict (HGNC id, approved
    symbol, previous-symbol list),
  * for an "outdated" verdict, the predecessor/successor of the symbol in
    the sorted approved-symbol list (the "gap" the symbol would occupy),
  * a commitment to the whole pinned reference: source name, download
    date, and SHA-256 of the complete file.

What the Lean proof establishes: the symbol is in the row's previous list,
the row's approved symbol is the stated replacement, and the symbol is
not one of its approved-list neighbours (and lies strictly between them
in sorted order). What it does NOT establish on its own: that the excerpt
faithfully comes from the pinned reference file. That link is anchored by
the published SHA-256: anyone can download the reference, check its hash,
and confirm the excerpt row and neighbours match (see check_certificates.py
--reference). The certificate turns "trust our validator code" into
"check this proof, and check one hash".
"""
import argparse
import bisect
import csv
import hashlib
import json
import sys


def load_reference(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        r["_prev"] = [s for s in r.get("prev_symbol", "").strip('"').split("|") if s]
    return rows


def lean_str(s):
    return json.dumps(s)  # JSON string escaping is valid Lean string syntax here


def lean_list(items):
    return "[" + ", ".join(lean_str(i) for i in items) + "]"


def certificate(symbol, verdict_class, replacement, rows, ref_name, ref_date, ref_sha256):
    approved_sorted = sorted(r["symbol"] for r in rows)
    by_symbol = {r["symbol"]: r for r in rows}

    if verdict_class == "outdated-previous":
        if replacement not in by_symbol:
            raise SystemExit(f"replacement {replacement} not an approved symbol")
        row = by_symbol[replacement]
        if symbol not in row["_prev"]:
            raise SystemExit(f"{symbol} is not a previous symbol of {replacement}")
        if symbol in by_symbol:
            raise SystemExit(f"{symbol} is itself approved; verdict class wrong")
        i = bisect.bisect_left(approved_sorted, symbol)
        pred = approved_sorted[i - 1] if i > 0 else ""
        succ = approved_sorted[i] if i < len(approved_sorted) else ""
        gap = [g for g in (pred, succ) if g]
        theorem = f"""theorem verdict :
    {lean_str(symbol)} ∈ referenceRow.prevSymbols ∧
    referenceRow.approvedSymbol = {lean_str(replacement)} ∧
    {lean_str(symbol)} ∉ approvedGap ∧
    {lean_str(pred)} < {lean_str(symbol)} ∧ {lean_str(symbol)} < {lean_str(succ)} := by
  decide"""
        claim = (f'"{symbol}" is an outdated (previous) symbol; the approved '
                 f'symbol is "{replacement}".')
        gap_def = f"""def approvedGap : List String := {lean_list(gap)}
-- Predecessor/successor of "{symbol}" in the sorted approved-symbol list
-- of the pinned reference. "{symbol}" lies strictly between them, which is
-- where it would sit if it were approved. Confirming these really are the
-- neighbours requires the pinned file (hash above)."""
    elif verdict_class == "valid-approved":
        if symbol not in by_symbol:
            raise SystemExit(f"{symbol} is not an approved symbol")
        row = by_symbol[symbol]
        theorem = f"""theorem verdict :
    referenceRow.approvedSymbol = {lean_str(symbol)} := by
  decide"""
        claim = f'"{symbol}" is the approved symbol for {row["hgnc_id"]}.'
        gap_def = "-- No gap excerpt needed: the row itself carries the approved symbol."
    else:
        raise SystemExit(f"unknown verdict class: {verdict_class}")

    return f"""/-
  Identifier-audit verdict certificate (Lean 4, no imports beyond core).

  Claim: {claim}
  Verdict class: {verdict_class}
  Pinned reference: {ref_name}, downloaded {ref_date}
  Reference SHA-256: {ref_sha256}

  Checking this file with `lean` proves the claim follows from the excerpt
  below. That the excerpt matches the pinned reference is anchored by the
  SHA-256 above: download the reference, verify the hash, and compare the
  row (and, for outdated verdicts, the approved-list neighbours).
-/

structure ReferenceRow where
  hgncId : String
  approvedSymbol : String
  prevSymbols : List String
deriving DecidableEq, Repr

def referenceName : String := {lean_str(ref_name)}
def referenceDate : String := {lean_str(ref_date)}
def referenceSha256 : String := {lean_str(ref_sha256)}

def referenceRow : ReferenceRow :=
  {{ hgncId := {lean_str(row["hgnc_id"])},
    approvedSymbol := {lean_str(row["symbol"])},
    prevSymbols := {lean_list(row["_prev"])} }}

{gap_def}

{theorem}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference", required=True, help="pinned HGNC TSV")
    ap.add_argument("--reference-name", default="HGNC complete gene set")
    ap.add_argument("--reference-date", required=True)
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--class", dest="verdict_class", required=True,
                    choices=["outdated-previous", "valid-approved"])
    ap.add_argument("--replacement", help="approved symbol (outdated-previous)")
    ap.add_argument("--out", help="output .lean path (default: stdout)")
    args = ap.parse_args()

    with open(args.reference, "rb") as f:
        ref_sha = hashlib.sha256(f.read()).hexdigest()
    rows = load_reference(args.reference)
    text = certificate(args.symbol, args.verdict_class, args.replacement,
                       rows, args.reference_name, args.reference_date, ref_sha)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
