from clearsublet.dgs import run_dgs
from clearsublet.metrics import envy_count, total_surplus
from clearsublet.vcg import optimal_surplus, vcg_prices


def test_ek_ch10_example(ek_ch10):
    market, expected = ek_ch10
    result = run_dgs(market)
    assert result.assignment == expected["assignment"]
    assert result.prices == expected["min_clearing_prices"]
    assert total_surplus(market, result.assignment) == expected["surplus"]


def test_dgs_surplus_is_optimal(random_markets):
    for m in random_markets:
        assert total_surplus(m, run_dgs(m).assignment) == optimal_surplus(m)[0]


def test_dgs_prices_equal_vcg(random_markets):
    # The proposal's truthfulness argument depends on this. If it fails, stop and flag it.
    for m in random_markets:
        assert run_dgs(m).prices == vcg_prices(m)


def test_dgs_is_envy_free(random_markets):
    for m in random_markets:
        r = run_dgs(m)
        assert envy_count(m, r.assignment, r.prices) == 0


def test_rounds_are_logged(ek_ch10):
    market, _ = ek_ch10
    rounds = run_dgs(market).rounds
    assert rounds and rounds[-1].constricted_set == []
    assert any(r.constricted_set for r in rounds[:-1])


def test_accelerated_steps_match_unit_steps(random_markets):
    for m in random_markets[:100]:
        fast, slow = run_dgs(m), run_dgs(m, accelerate=False)
        assert fast.prices == slow.prices
        assert total_surplus(m, fast.assignment) == total_surplus(m, slow.assignment)


def test_value_equal_to_floor_is_unassigned():
    # Zero net value is the same as staying out; DGS and the optimum must agree on who is housed.
    from datetime import date

    from clearsublet.market import Buyer, Listing, Market

    summer = (date(2027, 5, 15), date(2027, 8, 15))
    m = Market([Listing("L1", "a", *summer, 800, 680)], [Buyer("B1", *summer, {"L1": 680})])
    assert run_dgs(m).assignment == optimal_surplus(m)[1] == {"B1": None}
