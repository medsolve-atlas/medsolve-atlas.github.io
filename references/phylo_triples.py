#!/usr/bin/env python3
"""Bounded candidate-pair check for MS-L003. Python 3.10+, standard library.

Run python3 phylo_triples.py pair.json on your own machine. Use two lists of
[parent, child] arcs with shared leaf labels. For example, these are two
*different* trees with different rooted triples, a negative test case.

[
  [["r","x"],["r","c"],["x","a"],["x","b"]],
  [["r","y"],["r","b"],["y","a"],["y","c"]]
]

Labels are 1 to 40 ASCII letters, digits, underscores, dots or hyphens.
Limits per graph are 3 to 16 leaves and 0 to 8 reticulations. Inputs
outside these bounds are unassessed. A positive result needs independent
confirmation. A negative result says nothing about other network pairs.

Model definitions from Francis & Semple (2026), Conjecture 1.4
https://doi.org/10.1007/s00285-026-02483-2
"""
from argparse import ArgumentParser
from graphlib import TopologicalSorter
from itertools import combinations, product
import json
from pathlib import Path
import re


class Network:
    def __init__(self, arcs):
        if not isinstance(arcs, list) or not 1 <= len(arcs) <= 54:
            raise ValueError("Expected a nonempty list of up to 54 arcs")
        self.arcs = set()
        for arc in arcs:
            if not isinstance(arc, list) or len(arc) != 2 or not all(
                isinstance(v, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,40}", v) for v in arc
            ):
                raise ValueError("Invalid arc or vertex label")
            a, b = arc
            if a == b or (a, b) in self.arcs:
                raise ValueError("Loop or duplicate arc")
            self.arcs.add((a, b))
        vertices = {w for arc in self.arcs for w in arc}
        parents = self.parents = {v: set() for v in vertices}
        children = self.children = {v: set() for v in vertices}
        for u, v in self.arcs:
            parents[v].add(u)
            children[u].add(v)
        self.order = tuple(TopologicalSorter(parents).static_order())
        degrees = {v: (len(parents[v]), len(children[v])) for v in vertices}
        if list(degrees.values()).count((0, 2)) != 1 or not set(degrees.values()) <= {
            (0, 2), (1, 2), (1, 0), (2, 1)
        }:
            raise ValueError("Expected a single root and binary degrees")
        self.leaves = {v for v in vertices if not children[v]}
        ret = self.ret = {v for v in vertices if len(parents[v]) == 2}
        if not 3 <= len(self.leaves) <= 16 or len(ret) > 8:
            raise ValueError("Outside checker bounds")
        # In a finite DAG, a unique source reaches every vertex.
        desc = {}
        for u in reversed(self.order):
            kids = children[u]
            if kids and not (kids - ret):
                raise ValueError("The tree-child condition fails")
            desc[u] = set(kids)
            for v in kids:
                desc[u].update(desc[v])
            if any(desc[v] & kids & ret for v in kids):
                raise ValueError("Shortcut into a reticulation")
            if degrees[u] == (1, 2) and kids & ret:
                for v in kids - ret:
                    if (children[v] & ret) - kids:
                        raise ValueError("Near-sibling reticulations")

    def triples(self):
        # Every embedded triple uses at most one incoming arc per
        # reticulation, so it extends to at least one full switching.
        # Conversely each switching is a subgraph. A cluster containing
        # a and b but excluding c witnesses ab|c, even with unary vertices.
        result = set()
        ret = sorted(self.ret)
        for choice in product(*(sorted(self.parents[v]) for v in ret)):
            kept = dict(zip(ret, choice))
            cluster = {}
            for u in reversed(self.order):
                below = {u} if u in self.leaves else set()
                for v in self.children[u]:
                    if kept.get(v, u) == u:
                        below.update(cluster[v])
                cluster[u] = below
                outside = self.leaves - below
                for a, b in combinations(sorted(below), 2):
                    result.update((a, b, c) for c in outside)
        return result

    def isomorphic(self, other):
        # A leaf-fixing isomorphism is forced. Every nonleaf has a child
        # of indegree one, so a mapped child forces the parent's image.
        if self.leaves != other.leaves or len(self.order) != len(other.order):
            return False
        image = {x: x for x in self.leaves}
        for u in reversed(self.order):
            if u in self.leaves:
                continue
            child = min(self.children[u] - self.ret)
            candidates = other.parents[image[child]]
            if len(candidates) != 1:
                return False
            image[u] = next(iter(candidates))
        return len(set(image.values())) == len(image) and {
            (image[a], image[b]) for a, b in self.arcs
        } == other.arcs


def check(pair):
    if not isinstance(pair, list) or len(pair) != 2:
        raise ValueError("Expected two arc lists")
    a, b = map(Network, pair)
    if a.leaves != b.leaves:
        raise ValueError("Leaf sets differ")
    left, right = a.triples(), b.triples()
    iso = a.isomorphic(b)
    return {
        "problem_id": "MS-L003",
        "leaves": sorted(a.leaves),
        "reticulations": [len(a.ret), len(b.ret)],
        "triples": [sorted(left), sorted(right)],
        "symmetric_difference_size": len(left ^ right),
        "isomorphic": iso,
        "candidate_counterexample": left == right and not iso,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path)
    args = parser.parse_args()
    try:
        with args.pair.open("rb") as src:
            raw = src.read(65537)
        if len(raw) > 65536:
            raise ValueError("File exceeds 64 KiB")
        print(json.dumps(check(json.loads(raw.decode("utf-8"))), indent=2))
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
