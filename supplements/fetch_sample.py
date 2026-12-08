#!/usr/bin/env python3
"""Fetch a supplement-rich sample from Europe PMC.

The full-text pilot sample (clinical/genetics-forward titles) turned out to
have almost no spreadsheet supplements (7/350 tagged in XML), so this audit
uses a fresh sample biased toward papers that publish gene lists:
RNA-seq / transcriptomic / differential-expression titles, open access,
human, 2023-2026. That bias is documented in RESULTS.md — rates describe
gene-list-publishing papers, not all genetics papers.
"""
import json, pathlib, time, urllib.parse, urllib.request

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
QUERY = ('OPEN_ACCESS:y AND HAS_FT:y AND HAS_SUPPL:y AND FIRST_PDATE:[2023-01-01 TO 2026-12-08] '
         'AND (TITLE:"RNA-seq" OR TITLE:"transcriptomic" OR TITLE:"transcriptome" '
         'OR TITLE:"differential expression" OR TITLE:"gene expression") AND human')
TARGET = 500
OUT = pathlib.Path(__file__).parent / "data" / "sample.json"

def get(url):
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "identifier-audit-supplements/0.1 (research; github.com/jasonbrelsford/identifier-audit)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))

def main():
    papers, cursor = [], "*"
    while len(papers) < TARGET:
        q = urllib.parse.urlencode({"query": QUERY, "format": "json", "pageSize": 50,
                                    "cursorMark": cursor, "resultType": "lite"})
        d = json.loads(get(f"{BASE}/search?{q}"))
        for r in d["resultList"]["result"]:
            if r.get("pmcid"):
                papers.append({"pmcid": r["pmcid"], "doi": r.get("doi"),
                               "title": r.get("title"),
                               "journal": r.get("journalTitle"),
                               "first_publication_date": r.get("firstPublicationDate") or r.get("pubYear")})
        cursor = d.get("nextCursorMark")
        print(f"collected {len(papers)} hitCount={d['hitCount']}", flush=True)
        if not cursor or not d["resultList"]["result"]:
            break
        time.sleep(1)
    papers = papers[:TARGET]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"query": QUERY, "papers": papers}, indent=1))
    print(f"saved {len(papers)} papers to {OUT}")

if __name__ == "__main__":
    main()
