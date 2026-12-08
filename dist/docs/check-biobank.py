#!/usr/bin/env python3
"""Cross-cohort GWAS sentinel audit, standard library only. Use original v1 ZIPs locally.
Example: python check-biobank.py BC hum0197.v3.BBJ.BC.v1.zip hum0197.v3.EUR.BC.v1.zip
Outputs a JSON certificate. Public historical holdout, not a secret prediction test.
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile


@contextmanager
def summary(path, required):
    with ZipFile(path) as archive:
        members = [x for x in archive.namelist() if x.lower().endswith(".auto.txt.gz")]
        if len(members) != 1:
            raise ValueError(f"Expected one autosomal member in {path}, found {members}")
        with archive.open(members[0]) as packed, gzip.open(packed, "rt", encoding="utf-8-sig") as source:
            reader = csv.DictReader(source, delimiter="\t")
            missing = required.difference(reader.fieldnames or ())
            if missing:
                raise ValueError(f"Missing required columns in {members[0]}: {sorted(missing)}")
            yield reader


def number(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return math.nan
    return result


def variant(row):
    try:
        chrom, pos = int(row["CHR"]), int(row["POS"])
    except (TypeError, ValueError):
        return None
    ref, alt = row["Allele1"], row["Allele2"]
    if not 1 <= chrom <= 22 or pos <= 0 or ref not in {"A","C","G","T"} or alt not in {"A","C","G","T"}:
        return None
    if ref == alt or ref+alt in {"AT","TA","CG","GC"}:
        return None
    return (chrom, pos, ref, alt)


def select(rows):
    leads = {}
    for row in rows:
        key = variant(row)
        if not key:
            continue
        freq, info = number(row["AF_Allele2"]), number(row["imputationInfo"])
        beta, p = number(row["BETA"]), number(row["p.value"])
        if not (0.01 <= freq <= 0.99 and 0.8 <= info <= 1 and
                0 <= p <= 1 and math.isfinite(beta) and beta != 0):
            continue
        chrom = key[0]
        best = leads.get(chrom)
        if best is None or (p, key) < (best["discovery_p"], best["key"]):
            leads[chrom] = dict(key=key, discovery_p=p, discovery_beta=beta)
        elif key == best["key"] and p == best["discovery_p"] and beta != best["discovery_beta"]:
            raise ValueError(f"Inconsistent duplicate discovery record {key}")
    return {v["key"]:v for v in leads.values()}


def audit(leads, rows):
    hits = {}
    for row in rows:
        key = variant(row)
        if key not in leads:
            continue
        if key in hits:
            raise ValueError(f"Duplicate validation record {key}")
        p, beta = number(row["p.value"]), number(row["BETA"])
        hits[key] = (p, beta) if 0 <= p <= 1 and math.isfinite(beta) else None
    # The registered family always has 22 tests; a missing discovery or validation row gets P=1.
    items = []
    by_chrom = {key[0]: key for key in leads}
    for chrom in range(1, 23):
        key = by_chrom.get(chrom)
        hit = hits.get(key)
        item = dict(chr=chrom, matched=hit is not None, adjusted_p=None, replicated=False)
        if key is not None:
            item.update(leads[key])
        if hit is not None:
            item.update(validation_p=hit[0], validation_beta=hit[1])
        items.append(item)
    order = sorted(items, key=lambda item:item.get("validation_p", 1))
    previous = 0.0
    for index,item in enumerate(order):
        adjusted = min(1.0, max(previous, (22-index)*item.get("validation_p", 1)))
        previous = adjusted
        if item["matched"]:
            item["adjusted_p"] = adjusted
            item["replicated"] = adjusted <= 0.05 and item["discovery_beta"]*item["validation_beta"] > 0
    return dict(selected=len(leads), matched=sum(x["matched"] for x in items),
                replicated=sum(x["replicated"] for x in items), family_size=22, chromosomes=items)


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("code", help="phenotype release code from the problem")
    ap.add_argument("japan", type=Path)
    ap.add_argument("europe", type=Path)
    args = ap.parse_args()
    common = {"CHR","POS","Allele1","Allele2","BETA","p.value"}
    for path, cohort in [(args.japan,"BBJ"),(args.europe,"EUR")]:
        expected = f"hum0197.v3.{cohort}.{args.code}.v1.zip"
        if path.name != expected:
            ap.error(f"Use the original {cohort} archive {expected}")
    with summary(args.japan, common|{"AF_Allele2","imputationInfo"}) as discovery:
        selected = select(discovery)
    with summary(args.europe, common) as validation:
        result = audit(selected, validation)
    result.update(phenotype=args.code, discovery_sha256=checksum(args.japan),
                  validation_sha256=checksum(args.europe), access="NHA000162")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
