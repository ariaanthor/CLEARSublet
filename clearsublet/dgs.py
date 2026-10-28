"""Demange-Gale-Sotomayor ascending auction (E&K Ch. 10).

Runs on net values w_ij = v_ij - f_j with prices p'_j starting at 0; the reported
price of listing j is f_j + p'_j. Each round:
  1. Build the preferred-seller graph (each buyer -> listings maximizing w_ij - p'_j).
  2. Find a maximum matching (augmenting paths).
  3. If it is perfect, stop.
  4. Otherwise find a *minimal* over-demanded set S of listings and raise every
     price in S.

A set S of listings is over-demanded when more buyers demand only listings in S
than S has listings. Raising prices on a minimal over-demanded set (not just any
constricted set) is what guarantees the final prices are the minimum clearing
prices, which equal VCG prices. tests/test_dgs.py checks this against vcg.py. (D-03)

Step size (D-11): textbook DGS raises S by 1 per round. While S stays the same
minimal over-demanded set, those unit rounds are identical, so each round here
raises S by the number of unit steps until some buyer in S's constricted set
becomes indifferent to a listing outside S. `accelerate=False` gives plain unit
steps; the tests check both give the same outcome.

`rule="all-demanded"` is an ablation for experiment E1: it raises every listing
that anyone demands whenever that set is constricted (a legal choice under the
textbook "any constricted set" rule) and shows why minimality matters.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from clearsublet.market import Market


@dataclass
class RoundLog:
    round: int
    prices: dict[str, int]  # net prices p'_j at the start of the round (dummies included)
    preferred_edges: list[tuple[str, str]]
    matching: dict[str, str]  # buyer_id -> listing_id
    constricted_set: list[str]  # buyer ids demanding only listings in the neighborhood; empty on the final round
    neighborhood: list[str]  # listing ids whose prices rise (the minimal over-demanded set)
    step: int = 0  # how much those prices rise


@dataclass
class DGSResult:
    assignment: dict[str, str | None]  # real buyer id -> real listing id, or None if unassigned
    prices: dict[str, int]  # real listing id -> reported price f_j + p'_j
    rounds: list[RoundLog] = field(default_factory=list)


def run_dgs(market: Market, accelerate: bool = True, rule: str = "minimal") -> DGSResult:
    W, buyer_ids, listing_ids = market.padded_net_matrix()
    n = len(W)
    p = np.zeros(n, dtype=int)
    rounds = []

    while True:
        demand = [_demand_set(W[i] - p) for i in range(n)]
        match = _max_matching(demand, range(n))
        log = RoundLog(
            round=len(rounds),
            prices={listing_ids[j]: int(p[j]) for j in range(n)},
            preferred_edges=[(buyer_ids[i], listing_ids[j]) for i in range(n) for j in sorted(demand[i])],
            matching={buyer_ids[i]: listing_ids[j] for i, j in sorted(match.items())},
            constricted_set=[],
            neighborhood=[],
        )
        rounds.append(log)
        if len(match) == n:
            break

        S = _minimal_overdemanded(demand, n) if rule == "minimal" else _all_demanded(demand, n)
        T = [i for i in range(n) if demand[i] <= S]
        step = min(_gap(W[i] - p, S) for i in T) if accelerate and rule == "minimal" else 1
        p[sorted(S)] += step
        log.constricted_set = [buyer_ids[i] for i in T]
        log.neighborhood = [listing_ids[j] for j in sorted(S)]
        log.step = step

    assignment: dict[str, str | None] = {b.id: None for b in market.buyers}
    for i, j in match.items():
        b, l = buyer_ids[i], listing_ids[j]
        if b in market.buyer_by_id and l in market.listing_by_id:
            w = market.net_value(market.buyer_by_id[b], market.listing_by_id[l])
            # Clipped (missing or non-positive) edges mean unassigned, as in vcg.optimal_surplus.
            if w is not None and w > 0:
                assignment[b] = l
    prices = {l.id: l.floor + int(p[j]) for j, l in enumerate(market.listings)}
    return DGSResult(assignment, prices, rounds)


def _demand_set(payoffs: np.ndarray) -> frozenset[int]:
    return frozenset(np.flatnonzero(payoffs == payoffs.max()).tolist())


def _max_matching(demand: list[frozenset[int]], buyers) -> dict[int, int]:
    """Maximum matching of `buyers` into their demand sets (augmenting paths). Returns buyer -> item."""
    owner: dict[int, int] = {}  # item -> buyer

    def augment(i: int, seen: set[int]) -> bool:
        for j in sorted(demand[i]):
            if j not in seen:
                seen.add(j)
                if j not in owner or augment(owner[j], seen):
                    owner[j] = i
                    return True
        return False

    for i in buyers:
        augment(i, set())
    return {i: j for j, i in owner.items()}


def _overdemanded_within(demand: list[frozenset[int]], A: frozenset[int]) -> frozenset[int] | None:
    """An over-demanded set S ⊆ A, or None if no subset of A is over-demanded.

    Some subset of A is over-demanded iff the buyers demanding only listings in A
    cannot all be matched (Hall's theorem). If they can't, the listings reachable
    by alternating paths from an unmatched buyer form one.
    """
    B = [i for i in range(len(demand)) if demand[i] <= A]
    match = _max_matching(demand, B)
    owner = {j: i for i, j in match.items()}
    frontier = [i for i in B if i not in match]
    if not frontier:
        return None
    seen_items: set[int] = set()
    while frontier:
        i = frontier.pop()
        for j in demand[i] - seen_items:
            seen_items.add(j)
            frontier.append(owner[j])  # every reached item is matched, else the matching wasn't maximum
    return frozenset(seen_items)


def _minimal_overdemanded(demand: list[frozenset[int]], n: int) -> frozenset[int]:
    """Shrink an over-demanded set until no listing can be dropped from it."""
    S = _overdemanded_within(demand, frozenset(range(n)))
    shrunk = True
    while shrunk:
        shrunk = False
        for j in sorted(S):
            smaller = _overdemanded_within(demand, S - {j})
            if smaller is not None:
                S, shrunk = smaller, True
                break
    return S


def _all_demanded(demand: list[frozenset[int]], n: int) -> frozenset[int]:
    """Every demanded listing, if all buyers together form a constricted set; else the alternating-path set."""
    union = frozenset().union(*demand)
    return union if len(union) < n else _overdemanded_within(demand, frozenset(range(n)))


def _gap(payoffs: np.ndarray, S: frozenset[int]) -> int:
    """Price rise on S after which this buyer first also demands a listing outside S."""
    inside = [j in S for j in range(len(payoffs))]
    return int(payoffs[inside].max() - payoffs[np.logical_not(inside)].max())
