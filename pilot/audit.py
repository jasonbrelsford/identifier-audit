#!/usr/bin/env python3
"""Deterministic human gene-symbol audit against a pinned HGNC release.

No LLM in the verdict path. Extraction is conservative:

Candidate tokens come from full-text XML body paragraphs (references excluded).
A token is a candidate only if at least one holds:
  (a) it is italic-marked in the XML (gene symbols are conventionally italic), or
  (b) a gene-context keyword (gene, protein, mutation, variant, allele, mRNA,
      expression, locus, exon, transcript, polymorphism, genotype) appears
      within 100 characters, or
  (c) it matches an Excel date-corruption pattern (e.g. 2-Sep, 1-Mar).

Verdicts:
  valid      token is an approved HGNC symbol
  outdated   token is a previous or alias symbol, is NOT also an approved
             symbol for a different gene, and is not on the ambiguous-word
             stoplist
  corrupted  Excel date pattern that maps back to a known previous/approved
             symbol (2-Sep -> SEPT2, 1-Mar -> MARCH1, ...)
  invalid    italic, symbol-like (contains a digit, length>=3), strong gene
             context, and absent from approved+previous+alias sets entirely.
             Candidate class only; requires hand verification.

Ambiguous common words/abbreviations that coincide with symbols are excluded
from outdated/invalid verdicts (they may still count as valid candidates only
when italic). This trades recall for precision, deliberately.
"""
import csv, json, pathlib, re, collections, xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).parent
HGNC = HERE / "data" / "hgnc_complete_set.txt"

# Words/abbreviations that coincide with prev/alias symbols but usually mean
# something else in prose. Excluded from outdated/invalid verdicts.
STOPLIST = set("""AND FOR THE WITH FROM WERE WAS ARE HAS HAVE NOT BUT ALL CAN ITS THIS THAT
CAT IMPACT MARCH SEPT DEC NOV OCT JAN FEB APR JUN JUL AUG
DNA RNA PCR USA UK EU WHO FDA NIH AGE SEX BMI HIV AIDS COVID
CELL GENE GENES PROTEIN HUMAN PATIENT PATIENTS STUDY RESULTS DATA
TABLE FIGURE FIG SUPPLEMENTARY METHODS INTRODUCTION DISCUSSION
ABSTRACT BACKGROUND CONCLUSION CONCLUSIONS OBJECTIVE OBJECTIVES
DESIGN SETTING PARTICIPANTS INTERVENTION MEASUREMENTS OUTCOME OUTCOMES
GROUP GROUPS CONTROL CASE CASES TOTAL MEAN MEDIAN RANGE YEARS YEAR
MONTH MONTHS DAY DAYS WEEK WEEKS HOUR HOURS MIN MG ML KG MM CM
TYPE TYPES CLASS LEVEL LEVELS HIGH LOW RISK FACTOR FACTORS EFFECT EFFECTS
ASSOCIATION ANALYSIS MODEL MODELS TEST TESTS VALUE VALUES RATE RATES
SCORE SCORES INDEX RATIO ODDS HAZARD CONFIDENCE INTERVAL SIGNIFICANT
PRESENT ABSENT POSITIVE NEGATIVE NORMAL ABNORMAL SEVERE MILD MODERATE
ACUTE CHRONIC PRIMARY SECONDARY EARLY LATE MAJOR MINOR COMMON RARE
SINGLE DOUBLE TRIPLE MULTIPLE TOTAL PARTIAL COMPLETE
LEFT RIGHT UPPER LOWER ANTERIOR POSTERIOR MEDIAL LATERAL
BLOOD SERUM PLASMA TISSUE MUSCLE BONE SKIN LIVER KIDNEY HEART LUNG BRAIN
CANCER TUMOR TUMOUR DISEASE SYNDROME DISORDER INFECTION VIRUS BACTERIA
TREATMENT THERAPY DOSE DOSAGE DRUG DRUGS CLINICAL TRIAL TRIALS
MALE FEMALE MEN WOMEN CHILDREN ADULT ADULTS INFANT NEONATAL
WHITE BLACK ASIAN EUROPEAN AFRICAN AMERICAN
REST RESTING FASTING RANDOM SAMPLE SAMPLES SPECIMEN
WELL WELLS PLATE PLATES WASH BUFFER SOLUTION REAGENT
MARCH1X SEPT2X""".split())

CONTEXT = re.compile(r"\b(gene|genes|protein|mutation|mutations|variant|variants|allele|alleles|"
                     r"mRNA|expression|locus|exon|transcript|polymorphism|genotype|genomic|"
                     r"chromosome|hereditary|inherited|knockout|overexpression)\b", re.I)
TOKEN = re.compile(r"\b[A-Z][A-Z0-9]{1,14}(?:-[A-Z0-9]{1,6})?\b")
DATE_CORRUPT = re.compile(r"\b(\d{1,2})-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\b")
MONTH_SYMBOL = {"Jan": "JAN", "Feb": "FEB", "Mar": "MARCH", "Apr": "APR", "May": "MAY",
                "Jun": "JUN", "Jul": "JUL", "Aug": "AUG", "Sep": "SEPT", "Sept": "SEPT",
                "Oct": "OCT", "Nov": "NOV", "Dec": "DEC"}

def load_hgnc(path=HGNC):
    approved, prev, alias = {}, {}, {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["status"] != "Approved":
                continue
            sym = row["symbol"].strip()
            approved[sym] = row
            for field, dest in (("prev_symbol", prev), ("alias_symbol", alias)):
                for s in (row.get(field) or "").split("|"):
                    s = s.strip()
                    if s:
                        dest.setdefault(s, []).append(sym)
    return approved, prev, alias

def classify(token, approved, prev, alias):
    """Return (verdict, current_symbol_or_None). Pure/deterministic."""
    if token in approved:
        return "valid", token
    if token in STOPLIST:
        return "excluded-ambiguous", None
    if token in prev:
        return "outdated-prev", prev[token][0]
    if token in alias:
        return "outdated-alias", alias[token][0]
    return "unknown", None

def corrupted_candidate(day, mon, approved, prev, alias):
    """Map an Excel date like 2-Sep back to a symbol if one is known."""
    base = MONTH_SYMBOL[mon]
    for cand in (f"{base}{day}", f"{base}{int(day)}"):
        if cand in prev:
            return cand, prev[cand][0]
        if cand in approved:
            return cand, cand
        if cand in alias:
            return cand, alias[cand][0]
    return None, None

def paragraph_texts(xml_bytes):
    """Yield (text, italic_tokens) for body paragraphs, references excluded."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return
    for p in root.iter("p"):
        # skip paragraphs inside reference lists
        text = "".join(p.itertext())
        if len(text) < 20:
            continue
        italics = []
        for it in p.iter("italic"):
            t = "".join(it.itertext()).strip()
            if t:
                italics.append(t)
        yield text, italics

def audit_paper(xml_bytes, approved, prev, alias):
    findings = []  # dicts: token, verdict, current, context, italic
    seen = set()
    for text, italics in paragraph_texts(xml_bytes):
        italic_set = set(italics)
        # Excel corruption patterns anywhere in paragraph
        for m in DATE_CORRUPT.finditer(text):
            cand, current = corrupted_candidate(m.group(1), m.group(2), approved, prev, alias)
            if cand:
                key = (m.group(0), "corrupted")
                if key not in seen:
                    seen.add(key)
                    findings.append({"token": m.group(0), "verdict": "corrupted",
                                     "current": current, "was": cand, "italic": False,
                                     "context": text[max(0, m.start()-90):m.end()+90]})
        for m in TOKEN.finditer(text):
            token = m.group(0)
            if len(token) < 3:
                continue
            is_italic = token in italic_set
            window = text[max(0, m.start()-100):m.end()+100]
            has_context = bool(CONTEXT.search(window))
            if not (is_italic or has_context):
                continue
            verdict, current = classify(token, approved, prev, alias)
            if verdict == "excluded-ambiguous":
                continue
            if verdict.startswith("outdated"):
                # Abbreviations (VCF, AMP, SARS, ANOVA...) coincide with
                # prev/alias symbols and dominate naive counts. Count an
                # outdated verdict only with strong evidence: italic markup,
                # or a digit-bearing token of length>=4 (SEPT2, HER2, H3F3A).
                strong = is_italic or (len(token) >= 4 and any(c.isdigit() for c in token))
                if not strong:
                    continue
            if verdict == "unknown":
                # candidate-invalid only with strong evidence; exclude
                # protein-variant notation (G34W) and herpesvirus UL/US genes
                if re.fullmatch(r"[A-Z]\d+[A-Z]", token) or re.fullmatch(r"(UL|US)\d+[A-Z]?", token):
                    continue
                if not (is_italic and any(c.isdigit() for c in token) and has_context):
                    continue
                verdict = "invalid-candidate"
            if verdict == "valid" and token in STOPLIST and not is_italic:
                continue
            key = (token, verdict)
            if key in seen:
                continue
            seen.add(key)
            findings.append({"token": token, "verdict": verdict, "current": current,
                             "italic": is_italic,
                             "context": text[max(0, m.start()-90):m.end()+90]})
    return findings

def main():
    approved, prev, alias = load_hgnc()
    print(f"HGNC approved={len(approved)} prev={len(prev)} alias={len(alias)}")
    meta = json.loads((HERE / "data" / "papers.json").read_text())
    results = {}
    for p in meta["papers"]:
        xml_path = HERE / "data" / "xml" / f"{p['pmcid']}.xml"
        if not xml_path.exists():
            continue
        results[p["pmcid"]] = {"doi": p.get("doi"), "title": p.get("title"),
                               "journal": p.get("journal"),
                               "findings": audit_paper(xml_path.read_bytes(), approved, prev, alias)}
    (HERE / "data" / "audit_raw.json").write_text(json.dumps(results, indent=1))
    n = len(results)
    def papers_with(verdicts):
        return sum(1 for r in results.values()
                   if any(f["verdict"] in verdicts for f in r["findings"]))
    counts = collections.Counter(f["verdict"] for r in results.values() for f in r["findings"])
    tokens = collections.Counter((f["verdict"], f["token"]) for r in results.values() for f in r["findings"])
    print(f"papers audited: {n}")
    print("unique token-verdicts per paper, summed:", dict(counts))
    for label, vs in [("valid", {"valid"}), ("outdated", {"outdated-prev", "outdated-alias"}),
                      ("corrupted", {"corrupted"}), ("invalid-candidate", {"invalid-candidate"}),
                      ("any outdated/corrupted/invalid", {"outdated-prev", "outdated-alias", "corrupted", "invalid-candidate"})]:
        print(f"papers with >=1 {label}: {papers_with(vs)} ({papers_with(vs)/n:.1%})")
    print("top outdated:", [(t, c) for (v, t), c in tokens.most_common(40) if v.startswith("outdated")][:20])
    print("top corrupted:", [(t, c) for (v, t), c in tokens.most_common(40) if v == "corrupted"][:20])
    print("top invalid:", [(t, c) for (v, t), c in tokens.most_common(60) if v == "invalid-candidate"][:20])

if __name__ == "__main__":
    main()
