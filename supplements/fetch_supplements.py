#!/usr/bin/env python3
"""Fetch supplementary files for the pilot sample from Europe PMC.

Reuses the pilot paper list (../pilot/data/papers.json) so supplement results
are directly comparable to the full-text pilot. Downloads each paper's
supplementary-files zip from Europe PMC and keeps only spreadsheet-like
members (xlsx/xls/csv/tsv/txt). Per-paper manifest is private findings data.
"""
import concurrent.futures, io, json, pathlib, time, urllib.request, zipfile

HERE = pathlib.Path(__file__).parent
PAPERS = HERE / "data" / "sample.json"  # supplement-rich sample (fetch_sample.py)
OUT = HERE / "data" / "files"
BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
KEEP = {".xlsx", ".xls", ".csv", ".tsv", ".txt"}
MAX_ZIP = 60_000_000

def fetch_one(p):
    pmcid = p["pmcid"]
    dest = OUT / pmcid
    marker = dest / ".done.json"
    if marker.exists():
        return json.loads(marker.read_text())
    rec = {"pmcid": pmcid, "doi": p.get("doi"), "status": None, "members": [], "kept": []}
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                f"{BASE}/{pmcid}/supplementaryFiles",
                headers={"User-Agent": "identifier-audit-supplements/0.1 (research; github.com/jasonbrelsford/identifier-audit)"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read(MAX_ZIP + 1)
            if len(data) > MAX_ZIP:
                rec["status"] = "too-large"; break
            if not data[:2] == b"PK":
                rec["status"] = "not-zip"; break
            zf = zipfile.ZipFile(io.BytesIO(data))
            rec["members"] = zf.namelist()
            dest.mkdir(parents=True, exist_ok=True)
            for name in rec["members"]:
                if pathlib.Path(name).suffix.lower() in KEEP:
                    safe = name.replace("/", "__")
                    (dest / safe).write_bytes(zf.read(name))
                    rec["kept"].append(safe)
            rec["status"] = "ok"
            break
        except Exception as e:
            rec["status"] = f"error:{type(e).__name__}:{e}"
            time.sleep(3 * (attempt + 1))
    dest.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps(rec))
    return rec

def main():
    papers = json.loads(PAPERS.read_text())["papers"]
    OUT.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        recs = list(ex.map(fetch_one, papers))
    (HERE / "data" / "manifest.json").write_text(json.dumps(recs, indent=1))
    ok = [r for r in recs if r["status"] == "ok"]
    with_sheets = [r for r in ok if r["kept"]]
    print(f"papers={len(recs)} fetch_ok={len(ok)} with_spreadsheet_files={len(with_sheets)} "
          f"files_kept={sum(len(r['kept']) for r in recs)}")
    from collections import Counter
    print(Counter(r["status"].split(":")[0] for r in recs))

if __name__ == "__main__":
    main()
