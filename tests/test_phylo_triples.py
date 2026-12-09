"""Finite, artificial graph checks. No submitter code or external data."""
from pathlib import Path
import importlib.util
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phylo", ROOT / "dist/references/phylo_triples.py")
phylo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phylo)


def arcs(edges):
    return [edge.split("-") for edge in edges.split()]


TREE = arcs("r-x r-c x-a x-b")
SIMPLE = arcs("r-p r-q p-a q-b p-u q-u u-c")
STACK = arcs("r-p r-q p-a p-u q-s q-t s-b s-u t-c t-v u-w w-v w-d v-e")


class RootedTriples(unittest.TestCase):
    def test_source_contract(self):
        row, = json.loads((ROOT / "catalog/phylogenetic_open.json").read_text())
        self.assertEqual(row["id"], "MS-L003")
        self.assertEqual(row["verificationCode"], "references/phylo_triples.py")
        self.assertEqual(row["sources"][0]["doi"], "10.1007/s00285-026-02483-2")

    def test_tree_label_change(self):
        r = phylo.check([TREE, arcs("r-x r-b x-a x-c")])
        self.assertEqual(r["triples"], [[("a", "b", "c")], [("a", "c", "b")]])
        self.assertEqual(r["symmetric_difference_size"], 2)
        self.assertFalse(r["isomorphic"])
        self.assertFalse(r["candidate_counterexample"])

    def test_two_parent_choices(self):
        self.assertEqual(phylo.Network(SIMPLE).triples(), {("a", "c", "b"), ("b", "c", "a")})

    def test_near_stack_is_allowed(self):
        renamed = [[v.upper() if v not in "abcde" else v for v in edge] for edge in reversed(STACK)]
        result = phylo.check([STACK, renamed])
        self.assertTrue(result["isomorphic"])
        self.assertEqual(result["reticulations"], [2, 2])
        self.assertEqual(result["symmetric_difference_size"], 0)
        self.assertFalse(result["candidate_counterexample"])
        self.assertEqual(len({frozenset(t) for t in result["triples"][0]}), 10)

    def test_invalid(self):
        bad = [
            TREE + [TREE[0]], TREE + [["r", "r"]], TREE + [["p", "q"], ["q", "p"]],
            arcs("r-s r-u s-u s-a u-p p-b p-c"),  # shortcut
            arcs("r-p r-q p-u p-t t-v t-a q-s q-w s-u s-b w-v w-c u-d v-e"),  # near-siblings
            arcs("r-t r-u t-u t-v u-v v-p p-a p-q q-b q-c"),  # no tree child
            arcs("r-a r-b"), TREE + [[123, "r"]], TREE + [["a", ""]]
        ]
        for graph in bad:
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                phylo.Network(graph)
        with self.assertRaises(ValueError):
            phylo.check([TREE, arcs("r-x r-z x-a x-b")])


if __name__ == "__main__":
    unittest.main()
