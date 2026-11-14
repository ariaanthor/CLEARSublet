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
    assert why["L1"].startswith("2 people wanted this place")
    assert why["L2"].startswith("Its price never went up")
    assert why["L3"].startswith("Not rented")


def test_unrented_unit_someone_valued_is_not_called_unwanted():
    # B1 values L1 above its floor but prefers L2.
    m = Market([Listing("L1", "a", *SUMMER, 800, 680), Listing("L2", "b", *SUMMER, 800, 680)],
               [Buyer("B1", *SUMMER, {"L1": 900, "L2": 1000})])
    why = explain_prices(m, run_dgs(m))
    assert "liked more" in why["L1"] and not why["L1"].startswith("Nobody")


def test_tied_demand_is_not_called_single_demand():
    # Two people want both places equally: enough places, so no price rises, but not "only one person".
    m = Market([Listing("L1", "a", *SUMMER, 800, 680), Listing("L2", "b", *SUMMER, 800, 680)],
               [Buyer("B1", *SUMMER, {"L1": 900, "L2": 900}), Buyer("B2", *SUMMER, {"L1": 900, "L2": 900})])
    why = explain_prices(m, run_dgs(m))
    assert all("only one" not in w.lower() and "enough similar places" in w for w in why.values())


def test_explanations_never_reveal_floors(random_markets):
    for m in random_markets[:200]:
        r = run_dgs(m)
        why = explain_prices(m, r)
        for l in m.listings:
            assert f"${l.floor}" not in why[l.id]
            if r.prices[l.id] == l.floor:  # posted rent minus a gap would give the floor away
                assert "$" not in why[l.id]


def test_reason_kind_matches_the_sentence():
    from clearsublet.explain import reason_kind

    hot, quiet, unwanted = (Listing("L1", "a", *SUMMER, 800, 700), Listing("L2", "b", *SUMMER, 600, 500),
                            Listing("L3", "c", *SUMMER, 900, 850))
    m = Market([hot, quiet, unwanted], [
        Buyer("B1", *SUMMER, {"L1": 1000, "L2": 550, "L3": 0}),
        Buyer("B2", *SUMMER, {"L1": 950, "L2": 520, "L3": 0}),
    ])
    r = run_dgs(m)
    assert [reason_kind(m, r, i) for i in ("L1", "L2", "L3")] == ["contested", "flat", "unrented"]
