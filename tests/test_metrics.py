from datetime import date

import pytest

from clearsublet.market import Buyer, Listing, Market
from clearsublet.metrics import envy_count, gap_pct, total_surplus

SUMMER = (date(2027, 5, 15), date(2027, 8, 15))


def test_gap_pct():
    assert gap_pct(100, 85) == pytest.approx(0.15)
    assert gap_pct(0, 0) == 0.0


def test_surplus_is_net_of_floors_and_ignores_prices():
    l = Listing("L1", "a", *SUMMER, 800, 700)
    m = Market([l], [Buyer("B1", *SUMMER, {"L1": 900}), Buyer("B2", *SUMMER, {"L1": 850})])
    assert total_surplus(m, {"B1": "L1", "B2": None}) == 200


def test_envy_counts_strict_preference_only():
    l1 = Listing("L1", "a", *SUMMER, 800, 700)
    l2 = Listing("L2", "b", *SUMMER, 600, 500)
    m = Market([l1, l2], [Buyer("B1", *SUMMER, {"L1": 900, "L2": 800}),
                          Buyer("B2", *SUMMER, {"L1": 1000, "L2": 650})])
    # Posted rents: B1 in L2 gets 200, would get 100 from L1 -> no envy.
    # B2 in nothing gets 0, would get 200 from L1 and 50 from L2 -> envy.
    assert envy_count(m, {"B1": "L2", "B2": None}, {"L1": 800, "L2": 600}) == 1


def test_surplus_split_adds_up(random_markets):
    from clearsublet.dgs import run_dgs
    from clearsublet.fcfs import run_fcfs
    from clearsublet.metrics import surplus_split

    for m in random_markets[:100]:
        for assignment, prices in [(r.assignment, r.prices) for r in [run_dgs(m)]] + \
                [(f.assignment, f.prices) for f in [run_fcfs(m, [b.id for b in m.buyers])]]:
            assert sum(surplus_split(m, assignment, prices)) == total_surplus(m, assignment)
