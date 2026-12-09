#!/usr/bin/env python3
"""Exact forward check for neutral birth–death updating on a star.

Reference: Brewster et al., PNAS Nexus (2025), doi:10.1093/pnasnexus/pgaf252,
equation (9).  Python 3.9+ standard library only.  Run "python forward.py"
to recreate forward.json beside this script.  Optional: --max-n 12.

Each state is (c, parts): c leaves share the center's type, and parts lists
the positive multiplicities of all other types in decreasing order. This
partition is sufficient because every ordered replacement probability is
invariant under permutations of leaves and renamings of types. The states
track the population forward from distinct types. There are no lineages.

We solve the balance of expected incoming visits, v = initial + Q^T v,
where Q is the transient part of the one-step transition matrix. Summing v
counts all steps up to and including absorption, including unchanged updates.
The conjectured expression is evaluated only after the exact solution.
"""

import argparse
import json
from collections import Counter, deque
from fractions import Fraction as F
from pathlib import Path


def state(c, parts):
    return c, tuple(sorted((k for k in parts if k), reverse=True))


def replacement_counts(s, n):
    """Weights in units of 1/[n(n+1)] per update, n = number of leaves."""
    c, parts = s
    assert c + sum(parts) == n
    weights = Counter()
    # Each matching leaf can copy the center (weight 1), or be the
    # reproducing leaf that overwrites the center (weight n).
    weights[s] += c * (1 + n)
    # Iterate over types. Equal-size groups are intentionally counted
    # separately, and coincident target states have their weights added.
    for i, k in enumerate(parts):
        others = parts[:i] + parts[i + 1:]
        # The center reproduces and replaces one of k leaves.
        weights[state(c + 1, others + (k - 1,))] += k
        # One of k leaves reproduces and replaces the center.
        weights[state(k, others + (c,))] += n * k
    assert sum(weights.values()) == n * (n + 1)
    return {target: w for target, w in weights.items() if w}


def reachable_chain(n):
    initial, absorbed = (0, (1,) * n), (n, ())
    pending, seen, edges = deque([initial]), {initial, absorbed}, {}
    while pending:
        s = pending.popleft()
        edges[s] = replacement_counts(s, n)
        for target in edges[s]:
            if target not in seen:
                seen.add(target)
                pending.append(target)
    return initial, absorbed, edges


def solve(rows, rhs):
    """Sparse Gaussian elimination in exact fractions, followed by substitution."""
    size = len(rows)
    # This is a nonsingular transient occupation system. Every state can
    # reach consensus by repeated reproduction at the center. Thus I-Q^T
    # is a nonsingular M-matrix, with all leading principal minors positive.
    for i, row in enumerate(rows):
        pivot = row.pop(i)
        assert pivot > 0
        for j in range(i + 1, size):
            below = rows[j].pop(i, 0)
            if not below:
                continue
            factor = F(below, pivot)
            rhs[j] -= factor * rhs[i]
            target = rows[j]
            for col, value in row.items():
                updated = target.get(col, 0) - factor * value
                if updated:
                    target[col] = updated
                else:
                    target.pop(col, None)
        row[i] = pivot
    result = [F(0)] * size
    for i in reversed(range(size)):
        pivot = rows[i].pop(i)
        incoming = sum(coeff * result[j] for j, coeff in rows[i].items())
        result[i] = F(rhs[i] - incoming, pivot)
    return result


def forward_check(N):
    """Compute exact visit totals without referring to the proposed formula."""
    n = N - 1
    scale = n * N
    initial, absorbed, edges = reachable_chain(n)
    # The number of types never grows. Within a layer use an arbitrary
    # deterministic order. The result does not depend on the ordering.
    states = sorted(edges, key=lambda s: (-len(s[1]), s))
    index = {s: i for i, s in enumerate(states)}
    rows = [{i: scale} for i in range(len(states))]
    rhs = [scale * int(s == initial) for s in states]
    for source, outgoing in edges.items():
        col = index[source]
        for dest, weight in outgoing.items():
            if dest != absorbed:
                row = rows[index[dest]]
                row[col] = row.get(col, 0) - weight
    visits = dict(zip(states, solve(rows, rhs)))
    # Recompute every incoming balance separately, including the final
    # probability flux into consensus. All checks are rational equalities.
    incoming = Counter({initial: F(1)})
    for source, outgoing in edges.items():
        assert visits[source] > 0
        for dest, weight in outgoing.items():
            incoming[dest] += visits[source] * F(weight, scale)
    assert all(incoming[s] == visits[s] for s in states)
    assert incoming[absorbed] == 1
    return sum(visits.values()), len(states), incoming[absorbed]


def equation_9(N):
    n = N - 1
    return n**3 - n**2 + n * sum(F(1, k) for k in range(1, n + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-n', type=int, default=17, help='largest vertex count N')
    parser.add_argument('--output', type=Path, default=Path(__file__).with_name('forward.json'))
    args = parser.parse_args()
    if args.max_n < 2:
        parser.error('--max-n must be at least 2')
    results = []
    for N in range(2, args.max_n + 1):
        exact, count, absorbed_flux = forward_check(N)
        predicted = equation_9(N)
        results.append({
            'N': N, 'leaves': N - 1, 'transient_states': count,
            'expected_updates': str(exact), 'equation_9': str(predicted),
            'difference': str(exact - predicted), 'absorbed_flux': str(absorbed_flux)
        })
        print(f'N={N:2}  states={count:4}  E[T]={exact}  difference={exact - predicted}')
    output = {
        'source_doi': '10.1093/pnasnexus/pgaf252',
        'process': 'Neutral birth-death updating, all vertices initially distinct',
        'method': 'Exact forward occupation balance, including self-loops',
        'number_format': 'Reduced rational strings',
        'results': results,
    }
    args.output.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8')
    if any(r['difference'] != '0' for r in results):
        raise SystemExit('At least one discrepancy found.')


if __name__ == '__main__':
    main()
