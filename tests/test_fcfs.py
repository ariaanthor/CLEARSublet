from datetime import date

import pytest

from clearsublet.fcfs import run_fcfs, run_fcfs_random
from clearsublet.market import Buyer, Listing, Market
from clearsublet.metrics import total_surplus
from clearsublet.vcg import optimal_surplus

SUMMER = (date(2027, 5, 15), date(2027, 8, 15))


def test_fcfs_never_beats_optimum(random_markets):
    for m in random_markets:
        best = optimal_surplus(m)[0]
        for r in run_fcfs_random(m, n_orders=20):
            assert total_surplus(m, r.assignment) <= best


def test_first_arrival_takes_best_payoff_and_pays_posted_rent():
    l1 = Listing("L1", "a", *SUMMER, 800, 700)
    l2 = Listing("L2", "b", *SUMMER, 600, 500)
    early = Buyer("B1", *SUMMER, {"L1": 850, "L2": 700})  # payoffs 50, 100 -> takes L2
    late = Buyer("B2", *SUMMER, {"L1": 820, "L2": 900})
    r = run_fcfs(Market([l1, l2], [early, late]), order=["B1", "B2"])
    assert r.assignment == {"B1": "L2", "B2": "L1"}
    assert r.prices == {"L1": 800, "L2": 600}


def test_ties_go_to_lowest_listing_id():
    l1 = Listing("L1", "a", *SUMMER, 800, 700)
    l2 = Listing("L2", "b", *SUMMER, 800, 700)
    b = Buyer("B1", *SUMMER, {"L1": 900, "L2": 900})
    assert run_fcfs(Market([l2, l1], [b]), order=["B1"]).assignment == {"B1": "L1"}


def test_negative_payoff_stays_unassigned():
    l1 = Listing("L1", "a", *SUMMER, 800, 700)
    b = Buyer("B1", *SUMMER, {"L1": 750})
    assert run_fcfs(Market([l1], [b]), order=["B1"]).assignment == {"B1": None}
