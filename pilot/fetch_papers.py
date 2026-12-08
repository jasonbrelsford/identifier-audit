#!/usr/bin/env python3
"""Fetch a sample of open-access full-text papers from Europe PMC.

Query: human genetics-adjacent papers, open access, full text available,
first published 2023-01-01..2026-12-08. Saves PMCID list + full-text XML.
Only open-access full text is fetched. PMCID/DOI metadata is private
findings data and must not be published with findings attached.
"""
import json, time, urllib.parse, urllib.request, pathlib, sys

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
QUERY = ('OPEN_ACCESS:y AND HAS_FT:y AND FIRST_PDATE:[2023-01-01 TO 2026-12-08] '
         'AND (TITLE:"gene" OR TITLE:"genomic" OR TITLE:"mutation" OR TITLE:"variant") '
         'AND human')
TARGET = 350
OUT = pathlib.Path(__file__).parent / "data"
OUT.mkdir(parents=True, exist_ok=True)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "identifier-audit-pilot/0.1 (research; contact via github.com/jasonbrelsford/identifier-audit)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def main():
    papers, cursor = [], "*"
    while len(papers) < TARGET:
        q = urllib.parse.urlencode({"query": QUERY, "format": "json", "pageSize": 100,
                                    "cursorMark": cursor, "resultType": "core"})
        d = json.loads(get(f"{BASE}/search?{q}"))
        for r in d["resultList"]["result"]:
            if r.get("pmcid"):
                papers.append({"pmcid": r["pmcid"], "doi": r.get("doi"),
                               "title": r.get("title"), "journal": (r.get("journalInfo") or {}).get("journal", {}).get("title"),
                               "first_publication_date": r.get("firstPublicationDate")})
        cursor = d.get("nextCursorMark")
        print(f"collected {len(papers)} hitCount={d['hitCount']}", flush=True)
        if not cursor or not d["resultList"]["result"]:
            break
        time.sleep(0.5)
    papers = papers[:TARGET]
    (OUT / "papers.json").write_text(json.dumps({"query": QUERY, "papers": papers}, indent=1))
    xml_dir = OUT / "xml"; xml_dir.mkdir(exist_ok=True)
    ok = 0
    for i, p in enumerate(papers):
        dest = xml_dir / f"{p['pmcid']}.xml"
        if dest.exists() and dest.stat().st_size > 1000:
            ok += 1; continue
        try:
            data = get(f"{BASE}/{p['pmcid']}/fullTextXML")
            if len(data) > 1000:
                dest.write_bytes(data); ok += 1
        except Exception as e:
            print("fetch fail", p["pmcid"], e, flush=True)
        if i % 50 == 0:
            print(f"xml {i}/{len(papers)} ok={ok}", flush=True)
        time.sleep(0.25)
    print(f"done papers={len(papers)} xml_ok={ok}")

if __name__ == "__main__" and "--xml-only" not in sys.argv:
    main()

# --- parallel XML fetch (used when run with --xml-only) ---
def fetch_xml_parallel(workers=10):
    import concurrent.futures
    meta = json.loads((OUT / "papers.json").read_text())
    papers = meta["papers"]
    xml_dir = OUT / "xml"; xml_dir.mkdir(exist_ok=True)
    def one(p):
        dest = xml_dir / f"{p['pmcid']}.xml"
        if dest.exists() and dest.stat().st_size > 1000:
            return True
        for attempt in range(3):
            try:
                req = urllib.request.Request(f"{BASE}/{p['pmcid']}/fullTextXML",
                    headers={"User-Agent": "identifier-audit-pilot/0.1 (research)"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = r.read()
                if len(data) > 1000:
                    dest.write_bytes(data); return True
            except Exception:
                time.sleep(2 * (attempt + 1))
        return False
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(one, papers))
    print(f"xml ok={sum(results)}/{len(papers)}")

if len(sys.argv) > 1 and sys.argv[1] == "--xml-only":
    fetch_xml_parallel()
