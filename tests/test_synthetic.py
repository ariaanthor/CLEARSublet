import numpy as np
import pytest

from clearsublet.market import Market
from data.synthetic import edge_density, generate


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
