"""Offline curation gate. Fixtures are local copies, never new catalog entries."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import screen_problem as gate


class ProblemScreen(unittest.TestCase):
    def setUp(self):
        self.original, = gate.read(ROOT / "catalog/phylogenetic_open.json")
        self.p = dict(deepcopy(self.original), id="MS-Z990001")
        self.as_of = date.fromisoformat(self.p["checked"])
        self.audit = {"problem_id": self.p["id"], "source_url": self.p["sources"][0]["url"],
                      "locator": "Conjecture 1.4", "open_statement": self.p["gap"]["en"],
                      "search": {"date": self.p["checked"], "databases": ["arXiv"],
                                 "terms": ["near-sibling reticulations"], "notes": "Test fixture",
                                 "conclusion": "no_resolution_found"}}

    def screen(self, known=None):
        return gate.screen(self.p, self.audit, self.as_of, known or {})

    def test_success_never_admits(self):
        record = self.screen()
        self.assertEqual(record["screening"], "curator_review_required")
        self.assertFalse(record["admitted"] or record["published"])
        self.assertEqual(record["audit_sha256"], gate.digest(self.audit))
        self.p["origin"] = "project"
        self.audit = None
        self.assertIsNone(self.screen()["audit_sha256"])

    def test_old_id_or_invalid_fields(self):
        with self.assertRaises(ValueError):
            self.screen({self.p["id"]: self.p})
        for key, invalid in (("title", {"ja": "言語"}), ("field", {"ja": " ", "en": "Text"}),
                             ("history", [{}]), ("status", "SOLVED"), ("id", "MS-abc"),
                             ("checked", "2026-12-10"), ("checked", "2026-02-29"),
                             ("verificationCode", "../execute.py"),
                             ("sources", [{"title": "a", "url": "https://user@host.org"}])):
            with self.subTest(key=key), self.assertRaises(ValueError), patch.dict(self.p, {key: invalid}):
                self.screen()

    def test_literature_audit_binding(self):
        for key, invalid in (("locator", ""), ("problem_id", "MS-X001"),
                             ("source_url", "https://example.org/"), ("open_statement", " ")):
            with self.subTest(key=key), self.assertRaises(ValueError), patch.dict(self.audit, {key: invalid}):
                self.screen()
        for key, invalid in (("terms", []), ("notes", ""), ("databases", []),
                             ("conclusion", "world_first"), ("date", "2026-12-10")):
            with self.subTest(key=key), self.assertRaises(ValueError), patch.dict(self.audit["search"], {key: invalid}):
                self.screen()
        self.audit = None
        with self.assertRaises(ValueError):
            self.screen()

    def test_hold(self):
        self.p["title"]["en"] = "！" + self.original["title"]["en"].upper().replace(" ", "　")
        self.p["title"]["ja"] = "テスト"
        self.p["sources"] = [{"title": "Test", "url": "https://doi.org/" + self.original["sources"][0]["doi"].upper()}]
        self.audit["source_url"] = self.p["sources"][0]["url"]
        result = self.screen({self.original["id"]: self.original})
        self.assertEqual(result["screening"], "hold")
        self.assertEqual(result["warnings"][0]["matches"], ["title", "doi"])
        for reason in ("resolution_found", "uncertain"):
            self.audit["search"]["conclusion"] = reason
            self.assertEqual(self.screen()["warnings"][0]["reason"], reason)

    def test_cli_is_read_only_and_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "p.json"
            a = Path(tmp) / "audit.json"
            p.write_text(json.dumps(self.p))
            a.write_text(json.dumps(self.audit))
            args = [str(p), "--audit", str(a), "--as-of", self.as_of.isoformat()]
            before = {f.name: f.read_bytes() for f in Path(tmp).iterdir()}
            with patch("socket.create_connection", side_effect=AssertionError), \
                 patch("subprocess.run", side_effect=AssertionError), redirect_stdout(io.StringIO()) as out:
                self.assertEqual(gate.main(args), 1)
            self.assertFalse(json.loads(out.getvalue())["admitted"])
            self.assertEqual(before, {f.name: f.read_bytes() for f in Path(tmp).iterdir()})
            a.write_text('{"date":1,"date":2}')
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(gate.main(args), 2)
            self.assertIn("duplicate JSON key", out.getvalue())


if __name__ == "__main__":
    unittest.main()
