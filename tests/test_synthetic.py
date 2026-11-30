import numpy as np
import pytest

from clearsublet.market import Market
from data.synthetic import edge_density, generate, value_for_new_listing


def test_same_seed_same_market():
    assert generate(6, 1.5, 0.6, seed=3) == generate(6, 1.5, 0.6, seed=3)


def test_sizes_and_floors():
    listings, buyers = generate(8, 1.5, 0.6, floor_fraction=0.9, seed=1)
    assert len(listings) == 8 and len(buyers) == 12
    assert all(l.floor == round(0.9 * l.posted_rent) for l in listings)


@pytest.mark.parametrize("target", [0.3, 0.6, 0.9])
def test_overlap_density_hits_target_on_average(target):
    densities = [edge_density(Market(*generate(8, 1.5, target, seed=s))) for s in range(200)]
    assert np.mean(densities) == pytest.approx(target, abs=0.03)


def test_incompatible_listings_are_valued_at_zero():
    m = Market(*generate(8, 2.0, 0.4, seed=2))
    for b in m.buyers:
        for l in m.listings:
            if not m.compatible(b, l):
                assert b.values[l.id] == 0


def test_value_for_a_listing_added_later_follows_the_synthetic_model():
    from dataclasses import replace
    from datetime import date

    from clearsublet.market import Buyer, Listing

    summer = (date(2027, 5, 15), date(2027, 8, 15))
    known = [Listing("L1", "a", *summer, 800, 600), Listing("L2", "b", *summer, 1000, 750)]
    keen = Buyer("S1", *summer, {"L1": 960, "L2": 1200})  # values 1.2 x posted rent: willingness 1.2
    new = Listing("L3", "c", *summer, 900, 675)
    v = value_for_new_listing(keen, new, known)
    assert v == value_for_new_listing(keen, new, known)  # reproducible
    assert 0.5 * 1.2 * 900 < v < 2.0 * 1.2 * 900  # willingness times a taste factor around 1
    # Same buyer and listing ids, double the posted rent: double the value (rounding aside).
    assert abs(value_for_new_listing(keen, replace(new, posted_rent=1800), known) - 2 * v) <= 1
    autumn = Listing("L4", "d", date(2027, 9, 1), date(2027, 12, 1), 900, 675)
    assert value_for_new_listing(keen, autumn, known) == 0  # dates don't overlap: valued at 0


def test_example_buyers_follow_the_value_model_and_are_reproducible():
    from datetime import date

    from clearsublet.market import Listing
    from data.synthetic import example_buyers

    summer = Listing("L1", "summer", date(2027, 5, 15), date(2027, 7, 31), 800, 600)
    winter = Listing("L2", "winter", date(2027, 12, 1), date(2028, 1, 31), 800, 600)
    a = example_buyers([summer, winter], 30)
    assert [b.id for b in a] == [f"X{i}" for i in range(1, 31)]
    assert all(b.values["L2"] == 0 for b in a)  # dates never fit
    assert all(b.values["L1"] > 0 for b in a)  # every window starts within 30 days, so it fits
    assert [b.values for b in a] == [b.values for b in example_buyers([summer, winter], 30)]
