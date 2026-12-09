#!/usr/bin/env python3
"""Append a trusted curator's approved, public literature packet to a disposable checkout.

The reviewer must inspect the evidence independently of this program. The hashes
detect changed inputs, they do not authenticate a reviewer. Never accept packets
directly from an issue, a pull request, a paper or an anonymous API. No networking,
execution of uploaded code, publication or solution-state changes occur here.
"""
import argparse
import json
from pathlib import Path
import re
import unicodedata

import screen_problem as gate
from schema_build import DATE, HASH, obj, string
from verify import ROOT, digest, object_pairs, read, validate

LIMIT = 65536
CHECKS = "source later_work distinct verifiable nonclinical data_rights privacy safety".split()
REVIEW = obj({
    "kind": {"const": "ai_screening"}, "decision": {"const": "admit_open"},
    "date": string(10, DATE), "proposal_sha256": string(64, HASH),
    "audit_sha256": string(64, HASH), "rationale": string(2000),
    "checks": obj({key: {"const": True} for key in CHECKS}),
})
# Permanent identifiers only. Opaque links, profiles, query strings, fragments,
# credentials, tracking parameters and self-hosted downloads require manual review.
DOI = r"10\.[0-9]{4,9}/[-A-Za-z0-9._;()/+:]{1,180}"
ARTICLE = re.compile(
    r"https://(?:(?:doi\.org/|link\.springer\.com/article/)(" + DOI + r")"
    r"|pubmed\.ncbi\.nlm\.nih\.gov/[0-9]{1,10}/?"
    r"|pmc\.ncbi\.nlm\.nih\.gov/articles/PMC[0-9]{1,10}/?"
    r"|arxiv\.org/abs/[0-9]{4}\.[0-9]{4,5}(?:v[0-9]{1,3})?"
    r"|www\.nature\.com/articles/[A-Za-z0-9-]{1,80})"
)
PRIVATE = re.compile(
    r"@|%40|(?:https?|ftp|file|data|javascript|mailto):(?:/|\S)|www\.|"
    r"\b(?:github_pat_|gh[pousr]_|sk-[a-z0-9_-]{10}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{20})|"
    r"-----BEGIN |\b(?:password|api[_ -]?key|access[_ -]?token|authorization|secret)\s*[:=]|"
    r"\bBearer\s+\S+|(?:^|\s)(?:\+\d{1,3}[- ]?)?0[0-9]{1,4}[- ][0-9]{1,4}[- ][0-9]{4}\b|"
    r"(?:^|\s)/(?:home|Users|workspace|tmp)/|[A-Za-z]:\\|<[/!?A-Za-z][^>]*>|"
    r"```|\$\(|\b(?:eval|exec|__import__|os\.system|subprocess\.\w+)\s*\(",
    re.I,
)
MATH = set((
    "alpha beta gamma delta epsilon varepsilon zeta eta theta iota kappa lambda mu nu xi pi rho "
    "sigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Phi Psi Omega "
    "quad qquad frac dfrac tfrac sqrt sum prod int infty lim min max sup inf log ln exp sin cos "
    "mathbb mathcal mathrm mathbf mathsf operatorname text left right big Big bigl bigr Bigl Bigr "
    "le leq ge geq ne neq approx sim simeq equiv cong propto cdot times pm mp div circ oplus otimes "
    "in notin subset subseteq supset supseteq cap cup setminus emptyset forall exists nexists neg "
    "land lor wedge vee implies iff to mapsto rightarrow leftarrow longrightarrow Rightarrow Leftarrow "
    "leftrightarrow Leftrightarrow Longleftrightarrow Longrightarrow partial nabla ell vert Vert "
    "lvert rvert lVert rVert mid langle rangle ldots cdots dots binom choose perp top Pr det arg mod "
    "bmod pmod colon underbrace overbrace overline underline bar hat tilde vec dot ddot"
).split())


def check(condition, message):
    if not condition:
        raise Hold(message)


class Hold(ValueError):
    """Only constant, non-sensitive messages from this exception may be logged."""


def load(path):
    check(path.is_file() and not path.is_symlink(), "regular input file required")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    check(len(data) <= LIMIT, "packet too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=object_pairs)


def check_text(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in ("url", "source_url"):
                check_text(item)
    elif isinstance(value, list):
        for item in value:
            check_text(item)
    elif isinstance(value, str):
        text = unicodedata.normalize("NFKC", value)
        check(len(value) <= 5000 and all(c.isprintable() for c in text)
              and not PRIVATE.search(text), "private, executable or unsupported free text")


def check_formula(tex):
    check(len(tex) <= 700 and tex.isascii() and not re.search(r"[^A-Za-z0-9 {}()_+*/=,.\[\]^|:;!<>?~'\\-]|\^\^", tex),
          "unsupported formula")
    rest = re.sub(r"\\([a-zA-Z]+|[,;!{}| ])",
                  lambda m: "" if m[1] in MATH or m[1] in ",;!{}| " else m[0], tex)
    check("\\" not in rest, "unsupported TeX command")
    depth = 0
    for ch in rest:
        depth += (ch == "{") - (ch == "}")
        check(0 <= depth <= 16, "unbalanced or deep formula")
    check(depth == 0, "unbalanced formula")


def inspect(packet, as_of, known):
    schema = gate.proposal_schema()
    schema["additionalProperties"] = False
    for field in ("sources", "datasets"):
        schema["properties"][field]["items"]["additionalProperties"] = False
    validate(packet, obj({"problem": schema, "audit": gate.AUDIT, "review": REVIEW}))
    p, audit, review = (packet[k] for k in ("problem", "audit", "review"))
    check(re.fullmatch(r"MS-L[0-9]{3,12}", p["id"]) and p["origin"] == "literature"
          and p["type"] in ("A", "B"), "outside automatic literature scope")
    check(as_of.isoformat() == review["date"] == p["checked"] == audit["search"]["date"],
          "review, search and admission dates must agree")
    check_text(packet)
    check_formula(p["formula"])
    for item in p["sources"] + p["datasets"]:
        url = item["url"]
        match = ARTICLE.fullmatch(url)
        check(match and "/." not in url and "//" not in url[8:], "use a canonical article or dataset identifier")
        if "doi" in item:
            check(re.fullmatch(DOI, item["doi"]) and (not match[1] or match[1].lower() == item["doi"].lower()),
                  "invalid or mismatched DOI")
        if match[1] and "title" in item:
            check("doi" in item, "record the DOI explicitly")
    search = audit["search"]
    check(re.search(r"[0-9]", audit["locator"]) and len(audit["open_statement"].strip()) >= 15
          and len(search["notes"].strip()) >= 30 and len(review["rationale"].strip()) >= 30,
          "provide a precise locator, open statement, search notes and AI rationale")
    for key in ("databases", "terms"):
        check(len({gate.title_key(s) for s in search[key]} - {""}) >= 2, "insufficient follow-up search")
    result = gate.screen(p, audit, as_of, known)
    check(result["screening"] == "curator_review_required" and not result["warnings"],
          "duplicate or unresolved screening warning")
    check(all(review[k] == result[k] for k in ("proposal_sha256", "audit_sha256")),
          "changed problem or audit since AI review")
    primary = audit["source_url"].rstrip("/").lower()
    for other in known.values():
        check(all(primary != s["url"].rstrip("/").lower() for s in other["sources"]),
              "source overlap")
        check(all(gate.title_key(p["definition"][k]) != gate.title_key(other["definition"][k])
                  for k in ("en", "ja")), "duplicate definition")
    return p["id"]


def locations(root):
    cat, prov = root / "catalog", root / "provenance"
    out = prov / "ai-curation"
    check(all(p.is_dir() and not p.is_symlink() for p in (cat, prov))
          and not out.is_symlink() and (not out.exists() or out.is_dir()), "unsafe output directory")
    return cat, out


def verify_existing(root, as_of):
    """Recheck all machine-admitted receipts against their immutable source files."""
    cat, out = locations(root)
    ids = {p.stem for p in cat.glob("MS-L*.json")}
    check({p.stem for p in out.glob("*.json")} == ids, "unpaired prior admission")
    for pid in sorted(ids):
        rows = read(cat / (pid + ".json"))
        receipt = read(out / (pid + ".json"))
        check(isinstance(rows, list) and len(rows) == 1 and isinstance(receipt, dict)
              and set(receipt) == {"audit", "review"}, "invalid prior admission")
        when = gate.day(rows[0]["checked"])
        check(when <= as_of and inspect({"problem": rows[0], **receipt}, when, {}) == pid,
              "invalid prior review date or ID")
    return len(ids)


def append(root, pid, packet):
    check(re.fullmatch(r"MS-L[0-9]{3,12}", pid) and packet["problem"]["id"] == pid, "invalid output ID")
    cat, out = locations(root)
    out.mkdir(exist_ok=True)
    files = [(out / (pid + ".json"), {k: packet[k] for k in ("audit", "review")}),
             (cat / (pid + ".json"), [packet["problem"]])]
    created = []
    try:
        for path, item in files:
            with path.open("x", encoding="utf-8") as f:
                created.append(path)
                json.dump(item, f, ensure_ascii=False, indent=2, allow_nan=False)
                f.write("\n")
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("packet", type=Path, nargs="?")
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--verify-existing", action="store_true")
    args = ap.parse_args(argv)
    try:
        as_of = gate.day(args.as_of)
        n = verify_existing(ROOT, as_of)
        if args.verify_existing:
            check(not args.packet and not args.apply, "verification is read only")
            print(json.dumps({"verified_existing": n}))
            return 0
        check(args.packet is not None, "supply a packet")
        packet = load(args.packet)
        pid = inspect(packet, as_of, gate.known_problems())
        if args.apply:
            append(ROOT, pid, packet)
        print(json.dumps({"problem_id": pid, "eligible": True, "appended": args.apply,
                          "published": False, "status": "OPEN", "kind": "ai_screening"}))
        return 0
    except (ValueError, OSError, TypeError, KeyError, RecursionError, AttributeError) as err:
        reason = str(err) if isinstance(err, Hold) else "invalid packet, duplicate, prior receipt or output"
        print(json.dumps({"eligible": False, "published": False, "reason": reason}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
