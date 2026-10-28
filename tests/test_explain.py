from datetime import date

from clearsublet.dgs import run_dgs
from clearsublet.explain import competitors, explain_prices
from clearsublet.market import Buyer, Listing, Market

SUMMER = (date(2027, 5, 15), date(2027, 8, 15))


def test_contested_and_uncontested_listings():
    hot = Listing("L1", "a", *SUMMER, 800, 700)
    quiet = Listing("L2", "b", *SUMMER, 600, 500)
    unwanted = Listing("L3", "c", *SUMMER, 900, 850)
    m = Market([hot, quiet, unwanted], [
        Buyer("B1", *SUMMER, {"L1": 1000, "L2": 550, "L3": 0}),
        Buyer("B2", *SUMMER, {"L1": 950, "L2": 520, "L3": 0}),
    ])
    r = run_dgs(m)
    assert competitors(m, r, "L1") == {"B1", "B2"}
    why = explain_prices(m, r)
    assert why["L1"].startswith("2 people wanted this unit")
    assert "no bidding up" in why["L2"]
    assert why["L3"].startswith("Nobody")


def test_explanations_never_mention_floor_values(random_markets):
    for m in random_markets[:100]:
        why = explain_prices(m, run_dgs(m))
        for l in m.listings:
            if l.floor != l.posted_rent:
                assert f"${l.floor}" not in why[l.id]
