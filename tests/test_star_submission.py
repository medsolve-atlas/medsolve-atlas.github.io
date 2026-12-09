"""Check the star submission as inert data. No contributor code is executed."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

WEB = Path(__file__).resolve().parents[1] / "dist"
STAR = WEB / "artifacts/star"
SITE = "https://medsolve-atlas.github.io/artifacts/star/"
SID = "sub-star-bd-20261209-v1"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def canonical(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


class StarSubmission(unittest.TestCase):
    def test_artifact_and_protocol_bindings(self):
        manifest = load(STAR / "manifest.json")
        self.assertEqual(manifest["submission_id"], SID)
        self.assertEqual(manifest["problem_id"], "MS-L002")
        sub = next(s for s in load(WEB / "api/submissions.json") if s["id"] == SID)
        result = load(WEB / "api/checks.json")[SID]
        self.assertEqual(canonical(sub), result["submission_sha256"])
        self.assertEqual(manifest["protocol_sha256"], result["protocol_sha256"])
        protocol = load(WEB / "api/v1/protocols/MS-L002.json")
        self.assertEqual(canonical(protocol), result["protocol_sha256"])
        self.assertFalse(result["allow_solved"])
        self.assertIsNone(result["deterministic_check"])
        for item in manifest["files"] + sub["evidence"]:
            self.assertTrue(item["url"].startswith(SITE))
            name = item["url"][len(SITE):]
            self.assertTrue(name and name != ".." and Path(name).name == name)
            raw = (STAR / name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), item["sha256"])
            if "bytes" in item:
                self.assertEqual(len(raw), item["bytes"])

    def test_research_bundle_matches_public_files(self):
        with ZipFile(STAR / "research.zip") as z:
            files = {"README.md", "Star.pdf", "Star.typ", "literature.md", "forward.py",
                     "forward.json", "distribution.py", "distribution.json", "SHA256SUMS"}
            self.assertCountEqual(z.namelist(), ["star/" + name for name in files])
            for name in files:
                path = STAR / name
                self.assertEqual(z.getinfo("star/" + name).file_size, path.stat().st_size)
                self.assertEqual(z.read("star/" + name), path.read_bytes())

    def test_finite_check_summary(self):
        rows = load(STAR / "forward.json")["results"]
        self.assertEqual([r["N"] for r in rows], list(range(2, 18)))
        self.assertEqual(sum(r["transient_states"] for r in rows), 2455)
        for r in rows:
            n = r["N"] - 1
            expected = n*n*(n-1) + sum(Fraction(n, i) for i in range(1, n+1))
            self.assertEqual(Fraction(r["expected_updates"]), expected)
            self.assertEqual(Fraction(r["absorbed_flux"]), 1)
        law = load(STAR / "distribution.json")
        self.assertEqual((law["first_time"], law["last_time"]), (0, 50))
        self.assertCountEqual([(r["N"], r["rule"]) for r in law["cases"]],
                              [(N, label) for N in range(2, 9)
                               for label in ("bd", "db", "mixed", "outward")])
        self.assertTrue(all(r["exact_matches"] == 51 for r in law["cases"]))
        self.assertEqual(sum(r["exact_matches"] for r in law["cases"]), 1428)
