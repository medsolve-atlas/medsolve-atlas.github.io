#!/usr/bin/env python3
"""Screen a candidate and its literature audit offline. Never admit or publish it."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
from unicodedata import normalize
from urllib.parse import unquote, urlsplit

from schema_build import DATE, URL, arr, enum, obj, string
from verify import ROOT, MAX_REGISTRY, catalog, digest, read, require, validate

AUDIT = obj({
    "problem_id": string(80), "source_url": URL, "locator": string(500),
    "open_statement": string(4000),
    "search": obj({
        "date": string(10, DATE), "databases": arr(string(200), 1, 50),
        "terms": arr(string(500), 1, 100), "notes": string(5000),
        "conclusion": enum(["no_resolution_found", "uncertain", "resolution_found"])
    })
})


def proposal_schema():
    # Adapt the published schema to verify.validate's full-match regexes,
    # explicit array bounds and closed objects. Preserve optional extensions.
    rule = read(ROOT / "dist/api/problem.schema.json")
    rule["additionalProperties"] = {}
    fields = rule["properties"]
    fields["history"].update(minItems=0, items={})
    for name in ("sources", "datasets"):
        item = fields[name]["items"]
        fields[name].update(minItems=1 if name == "sources" else 0, maxItems=256)
        item["properties"]["url"] = URL
        item["additionalProperties"] = {}
    return rule


def day(text):
    require(isinstance(text, str) and re.fullmatch(DATE, text), "expected YYYY-MM-DD")
    return date.fromisoformat(text)


def title_key(text):
    return "".join(c for c in normalize("NFKC", text).casefold() if c.isalnum())


def dois(row):
    out = set()
    for source in row["sources"]:
        raw = source.get("doi", "")
        url = urlsplit(source["url"])
        if url.hostname in ("doi.org", "dx.doi.org"):
            out.add(unquote(url.path.lstrip("/")).casefold())
        if raw:
            out.add(re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "",
                           normalize("NFKC", raw).strip().casefold()))
    return out - {""}


def known_problems():
    # Check both the last published snapshot and pending local admissions.
    known = catalog(ROOT)
    for source in sorted((ROOT / "catalog").glob("*.json")):
        for p in read(source, MAX_REGISTRY):
            known[p["id"]] = p
    return known


def screen(proposal, audit, as_of, known):
    schema = proposal_schema()
    validate(proposal, schema)
    p = proposal
    pid = p["id"]
    require(len(pid) <= 80 and pid not in known, "invalid or already registered problem ID")
    checked = day(p["checked"])
    require(checked <= as_of, "checked is later than --as-of")
    for source in p["sources"] + p["datasets"]:
        u = urlsplit(source["url"])
        require(u.hostname and u.username is None and u.password is None and "\\" not in u.netloc,
                "invalid HTTPS source")
        _ = u.port  # also reject malformed ports
    for code_key in ("verificationCode", "referenceCode"):
        if code_key in p:
            path = p[code_key]
            require(isinstance(path, str) and re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", path)
                    and not {".", ".."}.intersection(path.split("/")), "unsafe checker path")

    warnings = []
    require(p["origin"] != "literature" or audit is not None, "literature requires --audit")
    if audit is not None:
        validate(audit, AUDIT, "audit")
        require(audit["problem_id"] == pid, "audit problem ID mismatch")
        require(audit["source_url"] in {s["url"] for s in p["sources"]}, "audit source is not listed")
        search = audit["search"]
        searched = day(search["date"])
        require(searched <= checked, "search postdates the declared literature check")
        if searched != checked:
            warnings.append({"reason": "confirm_search_date", "date": search["date"]})
        if search["conclusion"] != "no_resolution_found":
            warnings.append({"reason": search["conclusion"]})

    titles = {title_key(t) for t in p["title"].values()} - {""}
    cited = dois(p)
    for key, other in sorted(known.items()):
        matches = []
        if titles.intersection(title_key(t) for t in other["title"].values()):
            matches.append("title")
        if cited & dois(other):
            matches.append("doi")
        if p.get("intakeSourceId") and p["intakeSourceId"] == other.get("intakeSourceId"):
            matches.append("intakeSourceId")
        if matches:
            warnings.append({"reason": "check_overlap", "problem_id": key, "matches": matches})
    return {"problem_id": pid, "as_of": as_of.isoformat(), "checked": p["checked"],
            "catalog_size": len(known), "proposal_sha256": digest(p),
            "audit_sha256": digest(audit) if audit is not None else None,
            "screening": "hold" if warnings else "curator_review_required",
            "warnings": warnings, "admitted": False, "published": False}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("proposal", type=Path)
    ap.add_argument("--audit", type=Path, help="separate audit JSON, required for literature")
    ap.add_argument("--as-of", required=True, help="screening date YYYY-MM-DD")
    args = ap.parse_args(argv)
    try:
        proposal = read(args.proposal)
        audit = read(args.audit) if args.audit else None
        if args.audit:
            require(isinstance(audit, dict), "expected an audit object")
        result = screen(proposal, audit, day(args.as_of), known_problems())
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"screening": "invalid", "reason": str(exc)[:350],
                          "admitted": False, "published": False}))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["warnings"]))


if __name__ == "__main__":
    raise SystemExit(main())
