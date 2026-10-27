"""VCG prices computed independently of DGS, used to verify that DGS lands on minimum prices.

Buyer i's VCG payment is the externality it imposes on the others:
    (optimal surplus of others without i) - (surplus of others in the optimum with i),
each computed with scipy.optimize.linear_sum_assignment on net values.
The listing i receives is then priced at f_j + payment_i; unassigned listings at f_j.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

from clearsublet.market import Market


def _opt(W: np.ndarray) -> tuple[int, dict[int, int]]:
    if W.size == 0:
        return 0, {}
    rows, cols = linear_sum_assignment(W, maximize=True)
    return int(W[rows, cols].sum()), dict(zip(rows.tolist(), cols.tolist()))


def optimal_surplus(market: Market) -> tuple[int, dict[str, str | None]]:
    """Max total net surplus and an assignment achieving it (buyer id -> listing id or None)."""
    W, buyer_ids, listing_ids = market.padded_net_matrix()
    best, sigma = _opt(W)
    assignment: dict[str, str | None] = {b.id: None for b in market.buyers}
    for i, j in sigma.items():
        if i < len(market.buyers) and j < len(market.listings) and W[i, j] > 0:
            assignment[buyer_ids[i]] = listing_ids[j]
    return best, assignment


def vcg_prices(market: Market) -> dict[str, int]:
    """Real listing id -> VCG price (reported, i.e. floor included)."""
    W, _, _ = market.padded_net_matrix()
    best, sigma = _opt(W)
    net = np.zeros(len(W), dtype=int)
    for i in range(len(market.buyers)):
        j = sigma[i]
        others_with_i = best - W[i, j]
        others_without_i = _opt(np.delete(W, i, axis=0))[0]
        net[j] = others_without_i - others_with_i
    return {l.id: l.floor + int(net[j]) for j, l in enumerate(market.listings)}
