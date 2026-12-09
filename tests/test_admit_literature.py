"""Offline admission tests. Existing public examples are replayed in temporary folders only."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import admit_literature as gate


class Admission(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for d in ("catalog", "provenance"):
            (self.root / d).mkdir()
        self.p, = gate.read(ROOT / "catalog/phylogenetic_open.json")
        self.p.pop("verificationCode")
        self.date = self.p["checked"]
        self.as_of = date.fromisoformat(self.date)
        self.audit = {"problem_id": self.p["id"], "source_url": self.p["sources"][0]["url"],
                      "locator": "Conjecture 1.4", "open_statement": self.p["gap"]["en"],
                      "search": {"date": self.date, "databases": ["arXiv", "web search"],
                                 "terms": ["near-sibling reticulations", "Francis Semple conjecture 1.4"],
                                 "notes": self.p["gap"]["en"], "conclusion": "no_resolution_found"}}
        self.review = {"kind": "ai_screening", "decision": "admit_open", "date": self.date,
                       "rationale": "Temporary replay of the existing literature screening example.",
                       "checks": dict.fromkeys(gate.CHECKS, True)}
        self.packet = {"problem": self.p, "audit": self.audit, "review": self.review}
        self.bind()
        self.path = self.root / "packet.json"
        self.path.write_text(json.dumps(self.packet), encoding="utf-8")

    def bind(self):
        self.review.update(proposal_sha256=gate.digest(self.p), audit_sha256=gate.digest(self.audit))

    def run_cli(self, args, expected=0):
        with patch.object(gate, "ROOT", self.root), patch.object(gate.gate, "known_problems", return_value={}), \
                patch("socket.create_connection", side_effect=AssertionError), \
                patch("subprocess.run", side_effect=AssertionError), redirect_stdout(StringIO()) as out:
            self.assertEqual(gate.main(args + ["--as-of", self.date]), expected, out.getvalue())
        return json.loads(out.getvalue())

    def test_full_replay_and_receipt_tampering(self):
        self.assertFalse(self.run_cli([str(self.path)])["appended"])
        self.assertEqual(list((self.root / "catalog").iterdir()), [])
        result = self.run_cli([str(self.path), "--apply"])
        self.assertTrue(result["appended"])
        self.assertFalse(result["published"])
        self.assertEqual(self.run_cli(["--verify-existing"])["verified_existing"], 1)
        source = self.root / "catalog/MS-L003.json"
        self.assertEqual(gate.read(source), [self.p])
        self.run_cli([str(self.path), "--apply"], 1)
        self.assertEqual(gate.read(source), [self.p])
        source.write_text(json.dumps([dict(self.p, formula="0")]))
        self.run_cli(["--verify-existing"], 1)
        source.unlink()
        self.run_cli(["--verify-existing"], 1)

    def test_bound_inputs_and_all_checks_required(self):
        for field in gate.CHECKS:
            for value in (0, 1, False, "true"):
                with self.subTest(field=field, value=value), patch.dict(self.review["checks"], {field:value}):
                    with self.assertRaises(ValueError):
                        gate.inspect(self.packet, self.as_of, {})
        for record, key in ((self.p, "formula"), (self.audit, "locator")):
            with patch.dict(record, {key:"new value 5"}), self.assertRaises(ValueError):
                gate.inspect(self.packet, self.as_of, {})
        with patch.dict(self.review, kind="independent_peer_review"), self.assertRaises(ValueError):
            gate.inspect(self.packet, self.as_of, {})
        with self.assertRaises(ValueError):
            gate.inspect(self.packet, date.fromordinal(self.as_of.toordinal()+1), {})

    def test_reject_overlaps_even_with_new_id(self):
        other = deepcopy(self.p)
        for mode in ("title", "sources", "definition"):
            previous = {"id":"MS-L004", "sources":[], "title":{"ja":"別", "en":"Different"},
                        "definition":{"ja":"他", "en":"Other"}, mode:other[mode]}
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                gate.inspect(self.packet, self.as_of, {previous["id"]:previous})
        with self.assertRaises(ValueError):
            gate.inspect(self.packet, self.as_of, {self.p["id"]:self.p})

    def test_scope_schema_privacy_and_markup(self):
        for obj,key,value in (
            (self.p,"status","SOLVED"), (self.p,"type","C"), (self.p,"origin","project"),
            (self.p,"history",[{}]), (self.p,"id","../../x"), (self.p,"verificationCode","other.py"),
            (self.p["sources"][0],"token","x"), (self.p["sources"][1],"url","https://example.org/profile"),
            (self.p["sources"][1],"url","https://pubmed.ncbi.nlm.nih.gov/11/?key=test"),
            (self.p["sources"][0],"doi","10.1234/other"), (self.p["title"],"ja","非公開＠example.org"),
            (self.audit,"locator","unclear"), (self.audit["search"],"conclusion","uncertain"),
            (self.audit["search"],"terms",["one","One!"]), (self.audit["search"],"databases",["one"]),
            (self.p["gap"],"en","<script>alert(1)</script>"), (self.p["gap"],"en","\u202esecret"),
            (self.review,"rationale","This should not include private info or an email x\x40example.org"),
            (self.review,"rationale","This should not include any api_key=123456789"),
            (self.p,"formula",r"\input{file}"), (self.p,"formula","x\n$$"),
            (self.p,"formula",r"\href{link}{label}"), (self.p,"formula",r"\def\A{\A}\A"),
            (self.p,"formula","^^5cinput"), (self.p,"formula","{x"),
        ):
            with self.subTest(key=key, value=value), patch.dict(obj,{key:value}):
                self.bind()
                with self.assertRaises(ValueError):
                    gate.inspect(self.packet, self.as_of, {})

    def test_input_bounds_and_no_error_echo(self):
        for bad in (b'{"private\x40example.invalid":1,"private\x40example.invalid":2}', b"\xff",
                    b" "*(gate.LIMIT+1), b'{"private\x40example.invalid":1}'):
            self.path.write_bytes(bad)
            self.assertNotIn("private@", self.run_cli([str(self.path),"--apply"], 1)["reason"])
        self.assertFalse((self.root / "provenance/ai-curation").exists())

    def test_output_cannot_overwrite_or_follow_links(self):
        existing = self.root / "catalog/MS-L003.json"
        existing.write_text("untouched")
        with self.assertRaises(FileExistsError):
            gate.append(self.root, self.p["id"], self.packet)
        self.assertEqual(existing.read_text(), "untouched")
        out = self.root / "provenance/ai-curation"
        self.assertEqual(list(out.iterdir()), [])
        out.rmdir()
        out.symlink_to(self.root)
        self.run_cli([str(self.path),"--apply"], 1)
        self.assertFalse((self.root / "MS-L003.json").exists())


if __name__ == "__main__":
    unittest.main()
