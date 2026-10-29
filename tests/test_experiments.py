from analysis.experiments import e1_correctness, evaluate
from clearsublet.dgs import run_dgs
from clearsublet.market import Market
from clearsublet.vcg import vcg_prices
from data.synthetic import generate


def test_e1_minimal_rule_is_exact():
    row = e1_correctness(n_instances=30).set_index("rule").loc["minimal"]
    assert row.surplus_optimal_rate == row.vcg_price_match_rate == row.envy_free_rate == 1.0


def test_all_demanded_ablation_can_overprice():
    # The coarse textbook choice must over-price somewhere, or E1's contrast means nothing.
    markets = [Market(*generate(6, 2.0, 0.8, seed=s)) for s in range(60)]
    assert any(run_dgs(m, rule="all-demanded").prices != vcg_prices(m) for m in markets)


def test_evaluate_row():
    row = evaluate(Market(*generate(8, 1.5, 0.6, seed=0)), n_orders=50)
    assert row["dgs_envy"] == 0
    assert row["dgs_surplus"] >= row["fcfs_p95"] >= row["fcfs_p5"]
    assert 0 <= row["gap_pct"] <= 100


def test_e2_pilot_tables():
    from analysis.experiments import e2_pilot

    m = Market(*generate(6, 1.5, 0.7, seed=4))
    out = e2_pilot(m, [b.id for b in m.buyers], n_orders=50)
    s = out["summary"].iloc[0]
    assert s.dgs_surplus >= s.fcfs_submission_order_surplus
    assert len(out["orders"]) == 50 and len(out["listings"]) == 6
    listings = out["listings"]
    assert "floor" not in listings.columns and "dgs_price" not in listings.columns  # floors are private
    # An uncontested price equals the floor, so its lift over posted rent must not be reported.
    assert listings.loc[~listings.contested, "price_lift_over_posted"].isna().all()
    assert list(out["gains"].respondent_id) == [b.id for b in m.buyers]


def test_e2_synthetic_rows():
    from analysis.experiments import e2_synthetic

    df = e2_synthetic(reps=3, n_orders=20)
    assert len(df) == 3 and (df.dgs_envy == 0).all()
    assert (df.dgs_sublessor_surplus + df.dgs_subletter_surplus == df.dgs_surplus).all()
    assert (df.contested_above_posted <= df.contested_listings).all()
