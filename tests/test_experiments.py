import random

from analysis.experiments import evaluate
from tests.conftest import random_market


def _market(seed: int, min_buyers: int = 2):
    rng = random.Random(seed)
    while True:
        m = random_market(rng)
        if len(m.buyers) >= min_buyers and len(m.listings) >= 2:
            return m


def test_all_demanded_ablation_can_overprice(random_markets):
    # The coarse textbook choice must over-price somewhere, or the minimal-set rule's advantage means nothing.
    from clearsublet.dgs import run_dgs
    from clearsublet.vcg import vcg_prices

    assert any(run_dgs(m, rule="all-demanded").prices != vcg_prices(m) for m in random_markets)


def test_evaluate_row():
    row = evaluate(_market(0), n_orders=50)
    assert row["dgs_envy"] == 0
    assert row["dgs_surplus"] >= row["fcfs_p95"] >= row["fcfs_p5"]
    assert 0 <= row["gap_pct"] <= 100


def test_e2_pilot_tables():
    from analysis.experiments import e2_pilot

    m = _market(4)
    out = e2_pilot(m, [b.id for b in m.buyers], n_orders=50)
    s = out["summary"].iloc[0]
    assert s.dgs_surplus >= s.fcfs_submission_order_surplus
    assert len(out["orders"]) == 50 and len(out["listings"]) == len(m.listings)
    listings = out["listings"]
    assert "floor" not in listings.columns and "dgs_price" not in listings.columns  # floors are private
    # An uncontested price equals the floor, so its lift over posted rent must not be reported.
    assert listings.loc[~listings.contested, "price_lift_over_posted"].isna().all()
    assert list(out["gains"].respondent_id) == [b.id for b in m.buyers]
