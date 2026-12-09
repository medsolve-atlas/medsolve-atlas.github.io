"""Only validated AI admissions should have a published screening link."""
from datetime import date
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
from admit_literature import verify_existing


class CurationReceipts(unittest.TestCase):
    def test_only_bound_public_receipts(self):
        day = json.loads((WEB / "api/v1/manifest.json").read_bytes())["as_of"]
        sources = {p.stem: p for p in (ROOT / "provenance/ai-curation").glob("*.json")}
        self.assertEqual(verify_existing(ROOT, date.fromisoformat(day)), len(sources))
        self.assertEqual({p.stem for p in (WEB / "api/v1/curation").glob("*.json")}, set(sources))
        rows = json.loads((WEB / "data/problems.json").read_bytes())
        tagged = {p["id"]: p["curationUrl"] for p in rows if "curationUrl" in p}
        self.assertEqual(set(tagged), set(sources))
        for pid, source in sources.items():
            self.assertEqual(tagged[pid], f"api/v1/curation/{pid}.json")
            self.assertEqual((WEB / tagged[pid]).read_bytes(), source.read_bytes())


if __name__ == "__main__":
    unittest.main()
