import json
import random
from datetime import date, timedelta
from pathlib import Path

import pytest

from clearsublet.market import Buyer, Listing, Market

FIXTURES = Path(__file__).parent / "fixtures"
N_RANDOM_INSTANCES = 500


def load_fixture(name: str) -> tuple[Market, dict]:
    raw = json.loads((FIXTURES / name).read_text())
    listings = [Listing(l["id"], l["name"], date.fromisoformat(l["start"]), date.fromisoformat(l["end"]),
                        l["posted_rent"], l["floor"]) for l in raw["listings"]]
    buyers = [Buyer(b["id"], date.fromisoformat(b["start"]), date.fromisoformat(b["end"]), b["values"])
              for b in raw["buyers"]]
    return Market(listings, buyers), raw["expected"]


def random_market(rng: random.Random) -> Market:
    """Small random instance with varying size, date density, and floors."""
    base = date(2027, 5, 1)

    def window() -> tuple[date, date]:
        start = base + timedelta(days=rng.randint(0, 60))
        return start, start + timedelta(days=rng.randint(20, 100))

    listings = []
    for j in range(rng.randint(1, 7)):
        rent = rng.randrange(500, 1300, 25)
        s, e = window()
        listings.append(Listing(f"L{j}", f"L{j}", s, e, rent, round(rent * rng.choice([0.8, 0.85, 0.9, 1.0]))))
    buyers = []
    for i in range(rng.randint(1, 9)):
        s, e = window()
        values = {l.id: max(0, int(l.posted_rent * rng.lognormvariate(0, 0.25))) for l in listings}
        buyers.append(Buyer(f"B{i}", s, e, values))
    return Market(listings, buyers)


@pytest.fixture
def ek_ch10():
    return load_fixture("ek_ch10.json")


@pytest.fixture
def random_markets():
    rng = random.Random(470)
    return [random_market(rng) for _ in range(N_RANDOM_INSTANCES)]
