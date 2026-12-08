"""Read the two publishers' public manifests. Never retrieve genome-wide archives."""
import argparse
import csv
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PROV = ROOT / "provenance/biobank"
ATLAS = "https://pheweb.jp/downloads"
DATASET = "https://humandbs.dbcls.jp/en/dataset/NHA000162"


def download(url):
    with urlopen(Request(url, headers={"User-Agent": "MedSolve-public-metadata/1.0"}), timeout=30) as f:
        return f.read()


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.row = None
        self.cell = None
        self.links = []
        self.in_table = False

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_table = True
            self.tables.append([])
        if not self.in_table:
            return
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []
            self.links = []
        elif tag == "a" and self.cell is not None:
            self.links.append(dict(attrs).get("href", ""))

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.cell is not None and tag in ("td", "th"):
            self.row.append((" ".join("".join(self.cell).split()), self.links))
            self.cell = None
        elif self.row is not None and tag == "tr":
            self.tables[-1].append(self.row)
            self.row = None
        elif tag == "table":
            self.in_table = False


def tables(raw):
    parser = Tables()
    parser.feed(raw.decode("utf-8"))
    return parser.tables


def study(table, population):
    data = {}
    for row in table[1:]:
        label = [c[0] for c in row]
        urls = row[-1][1]
        if not urls or not (m := re.fullmatch(rf"https://humandbs\.dbcls\.jp/files/hum0197/hum0197\.v3\.{population}\.(\w+)\.v1\.zip", urls[0])):
            continue
        if not label[0].startswith("ICD10 "):
            continue
        n, case, control = (int(v.replace(",", "")) for v in label[-4:-1])
        data[m[1]] = dict(label=label[1], cohort=label[2], n=n, cases=case,
                          controls=control, url=urls[0])
        if population == "EUR":
            data[m[1]].update(phecode=label[3], finngen=label[4])
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--checked", required=True, help="Date when metadata was reviewed, YYYY-MM-DD")
    args = ap.parse_args()
    atlas = download(ATLAS)
    jap, eur, *_ = tables(atlas)
    bbj, ext = study(jap, "BBJ"), study(eur, "EUR")
    # The repository currently lists 601 files. Inspect all pages to match both archives.
    urls = [f"{DATASET}?files={i}&fileRows=100" for i in range(1, 8)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        repository = list(pool.map(download, urls))
    accession = {}
    for page in repository:
        for table in tables(page):
            for row in table:
                if len(row) >= 3 and row[0][1] and "/files/hum0197/" in row[0][1][0]:
                    accession[urljoin(DATASET, row[0][1][0])] = row[1][0]
    curated = []
    for row in csv.reader((PROV / "endpoints.tsv").read_text().splitlines(), delimiter="\t"):
        if row[0].startswith("#"):
            continue
        problem_id, code, ja, *en = row
        b, e = bbj[code], ext[code]
        if b["label"] != e["label"] or b["cohort"] != "BBJ" or e["cohort"] not in ("UKB", "UKB+FG"):
            raise ValueError((code,b,e))
        for s in (b,e):
            if s["url"] not in accession or s["cases"] + s["controls"] != s["n"]:
                raise ValueError((code, s, accession.get(s["url"])))
        if min(b["cases"], e["cases"]) < 100:
            raise ValueError("fewer than 100 cases for " + code)
        desc = accession[b["url"]]
        m = re.search(r"ICD\s*-?\s*10\s*:\s*(.+)$", desc, re.I)
        curated.append(dict(id=problem_id,code=code, ja=ja, en=en[0] if en else b["label"],
                            bbj_icd10=m[1].strip() if m else None, discovery=b, validation=e))
    if len({r["id"] for r in curated}) != len(curated) or len({r["code"] for r in curated}) != len(curated):
        raise ValueError("Duplicate problem ID or endpoint")
    record = dict(checked=args.checked, doi="10.1038/s41588-021-00931-x", atlas=ATLAS,
                  dataset=DATASET, atlas_sha256=hashlib.sha256(atlas).hexdigest(), records=curated)
    (PROV / "manifest.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(curated)} phenotypes, {2*len(curated)} paired archive links confirmed in both inventories")


if __name__ == "__main__":
    main()
