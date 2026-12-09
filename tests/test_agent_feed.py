"""Release invariants for the public agent queues and per-problem evidence."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "dist"
spec = importlib.util.spec_from_file_location("feed", ROOT / "scripts/agent_feed.py")
feed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(feed)


def read(rel):
    return json.loads((WEB / rel).read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def local(url):
    if not url.startswith("https://medsolve-atlas.github.io/"):
        raise ValueError(url)
    path = (WEB / url.removeprefix(feed.BASE)).resolve()
    if not path.is_relative_to(WEB.resolve()):
        raise ValueError(url)
    return path


class AgentFeed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read("api/v1/agents.json")
        cls.problems = {p["id"]: p for p in read("data/problems.json")}
        cls.subs = read("api/submissions.json")

    def test_manifest_and_discovery(self):
        m = self.manifest
        self.assertEqual(m["version"], 1)
        self.assertEqual(m["page_size"], 20)
        self.assertEqual(dict(m["counts"], as_of=m["as_of"]), read("api/v1/manifest.json"))
        self.assertEqual(m["release_sha256"], digest(feed.encode({k: v for k, v in m.items() if k != "release_sha256"})))
        self.assertEqual(set(m["contexts"]), {s["problem_id"] for s in self.subs} |
                         {event["problem_id"] for event in read("data/activity.json")})
        for url in [m["guide"], m["policy"], m["verification"], m["submission"]["manual"],
                    *m["submission"]["schemas"].values()]:
            self.assertTrue(local(url).is_file(), url)
        discovery = m["discovery"]
        self.assertFalse(discovery["registered"])
        self.assertEqual(discovery["count"], read("api/v1/evidence-gaps/manifest.json")["records"])
        for name, sha in discovery["sha256"].items():
            self.assertEqual(digest(local(discovery[name]).read_bytes()), sha)

    def test_pages_bound_and_complete(self):
        m = self.manifest
        self.assertEqual(set(m["queues"]), {"literature", "benchmark", "project", "proof", "review", "all"})
        for name, meta in m["queues"].items():
            link, ids = meta["first"], []
            self.assertEqual(meta["pages"], len(meta["page_sha256"]))
            self.assertEqual(meta["sha256"], digest(feed.encode(meta["page_sha256"])))
            for page, sha in enumerate(meta["page_sha256"], 1):
                self.assertEqual(link, f"{feed.BASE}api/v1/queues/{name}/{page}.json")
                body = local(link).read_bytes()
                self.assertEqual(sha, digest(body))
                data = json.loads(body)
                self.assertEqual((data["queue"], data["page"], data["pages"], data["count"]),
                                 (name, page, meta["pages"], meta["count"]))
                self.assertLessEqual(len(data["items"]), m["page_size"])
                for item in data["items"]:
                    pid = item["id"]
                    p = self.problems[pid]
                    ids.append(pid)
                    for key in ("title", "origin", "type", "status", "difficulty", "checked"):
                        self.assertEqual(item[key], p[key])
                    self.assertEqual(item["problem_url"], m["problem_template"].format(id=pid))
                    self.assertEqual(item["context_kind"], "dossier" if pid in m["contexts"] else "problem")
                    self.assertEqual(item["context_url"], m["contexts"][pid]["url"] if pid in m["contexts"] else item["problem_url"])
                    self.assertEqual(item["sha256"], digest(local(item["context_url"]).read_bytes()))
                link = data["next"]
            self.assertIsNone(link)
            expected = []
            for pid, p in self.problems.items():
                if (name == "all" or (name == "review" and p["status"] in {"SUBMITTED", "UNDER REVIEW"})
                        or (p["status"] == "OPEN" and (p["origin"] == name or (name == "proof" and p["type"] == "A")))):
                    expected.append(pid)
            self.assertEqual(ids, sorted(expected))
            self.assertEqual(meta["count"], len(ids))

    def test_dossiers_bind_all_versions_and_reviews(self):
        checks, reviews, events = read("api/checks.json"), read("api/reviews.json"), read("data/activity.json")
        for pid, target in self.manifest["contexts"].items():
            raw = local(target["url"]).read_bytes()
            self.assertEqual(target["sha256"], digest(raw))
            doc = json.loads(raw)
            self.assertEqual(doc["id"], pid)
            self.assertEqual(doc["problem"], self.problems[pid])
            self.assertEqual(doc["sources"], self.problems[pid]["sources"])
            self.assertEqual(doc["problem_sha256"], digest(local(doc["problem_url"]).read_bytes()))
            relevant = [s for s in self.subs if s["problem_id"] == pid]
            ids = {s["id"] for s in relevant}
            self.assertEqual(doc["submissions"], relevant)
            self.assertEqual(set(doc["active_submission_ids"]), ids - {s["supersedes"] for s in relevant})
            self.assertEqual(doc["history"], [event for event in events if event["problem_id"] == pid])
            self.assertCountEqual(doc["reviews"], [r for r in reviews if r["submission_id"] in ids])
            self.assertEqual(doc["checks"], {sid: checks[sid] for sid in ids})
            for resource in doc["protocols"]:
                body = local(resource["url"]).read_bytes()
                self.assertEqual(resource["sha256"], digest(body))
                self.assertEqual(resource["protocol_sha256"], digest(feed.encode(json.loads(body))))
            for s in relevant:
                self.assertEqual(checks[s["id"]]["submission_sha256"], digest(feed.encode(s)))
                if checks[s["id"]]["protocol_sha256"]:
                    self.assertIn(checks[s["id"]]["protocol_sha256"], {r["protocol_sha256"] for r in doc["protocols"]})

    def test_rebuild_is_reproducible_and_rejects_stale_bindings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("data", "api"):
                shutil.copytree(WEB / name, root / name)
            stale = [root / "api/v1/queues/all/999999.json", root / "api/v1/contexts/MS-Z999999.json"]
            for path in stale:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"{}")
            self.assertEqual(feed.build(root), self.manifest)
            self.assertFalse(any(path.exists() for path in stale))
            # An accepted registration can have a history before any submission exists.
            pid = next((p["id"] for p in self.problems.values() if p["status"] == "OPEN" and not p["history"]), None)
            if pid:
                events = read("data/activity.json") + [{"problem_id": pid, "kind": "registration"}]
                (root / "data/activity.json").write_bytes(feed.encode(events))
                updated = feed.build(root)
                self.assertIn(pid, updated["contexts"])
                dossier = json.loads((root / f"api/v1/contexts/{pid}.json").read_bytes())
                self.assertFalse(dossier["submissions"])
                self.assertEqual(dossier["history"], events[-1:])
                self.assertNotEqual(updated["release_sha256"], self.manifest["release_sha256"])
            if self.subs:
                edited = [dict(s) for s in self.subs]
                edited[0]["title"] += "!"
                (root / "api/submissions.json").write_bytes(feed.encode(edited))
                with self.assertRaisesRegex(ValueError, "Unbound submission"):
                    feed.build(root)


if __name__ == "__main__":
    unittest.main()
