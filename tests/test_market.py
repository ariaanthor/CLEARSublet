from datetime import date

from clearsublet.market import DUMMY_PREFIX, Buyer, Listing, Market, default_floor, load_listings, overlap_days


def test_overlap_days():
    assert overlap_days(date(2027, 5, 1), date(2027, 6, 1), date(2027, 5, 15), date(2027, 7, 1)) == 17
    assert overlap_days(date(2027, 5, 1), date(2027, 5, 10), date(2027, 6, 1), date(2027, 7, 1)) == 0


def test_edges_respect_min_overlap():
    l = Listing("L1", "x", date(2027, 5, 1), date(2027, 8, 1), 800, 700)
    short = Buyer("B1", date(2027, 7, 10), date(2027, 8, 30), {"L1": 900})  # 22 days
    long = Buyer("B2", date(2027, 6, 1), date(2027, 8, 30), {"L1": 900})  # 61 days
    m = Market([l], [short, long], min_overlap_days=30)
    assert m.edges() == [("B2", "L1")]
    assert m.net_value(long, l) == 200
    assert m.net_value(short, l) is None


def test_default_floor():
    assert default_floor(800) == 680
    assert default_floor(1000, 0.9) == 900


def test_padded_matrix_adds_dummies():
    l = Listing("L1", "x", date(2027, 5, 1), date(2027, 8, 1), 800, 700)
    buyers = [Buyer(f"B{i}", date(2027, 5, 1), date(2027, 8, 1), {"L1": 650 + 100 * i}) for i in range(3)]
    m, b_ids, l_ids = Market([l], buyers).padded_net_matrix()
    assert m.shape == (3, 3)
    assert sum(i.startswith(DUMMY_PREFIX) for i in l_ids) == 2
    assert m[:, 0].tolist() == [0, 50, 150]  # B0's net value is negative, clipped to 0


def test_load_listings_fills_blank_floor(tmp_path):
    p = tmp_path / "listings.csv"
    p.write_text("id,name,start,end,posted_rent,floor\n"
                 "L1,A,2027-05-15,2027-08-15,800,\n"
                 "L2,B,2027-06-01,2027-08-01,1000,900\n")
    a, b = load_listings(p)
    assert a.floor == 680
    assert b.floor == 900


def test_listing_problems():
    from clearsublet.market import listing_problems

    ok = Listing("L1", "x", date(2027, 5, 1), date(2027, 8, 1), 800, 680)
    assert listing_problems(ok) == []
    assert listing_problems(Listing("L1", "x", date(2027, 8, 1), date(2027, 5, 1), 800, 680))
    assert listing_problems(Listing("L1", "x", date(2027, 5, 1), date(2027, 8, 1), 800, 900))  # floor > posted
    assert listing_problems(Listing("L1", "x", date(2027, 5, 1), date(2027, 8, 1), 800, 0))  # $0 floor


def test_load_listings_rejects_bad_rows(tmp_path):
    import pytest

    p = tmp_path / "listings.csv"
    p.write_text("id,name,start,end,posted_rent,floor\n"
                 "L1,A,2027-05-15,2027-08-15,800,900\n"
                 "L1,B,2027-06-01,2027-08-01,1000,900\n")
    with pytest.raises(ValueError, match="L1: the floor.*L1: duplicate id"):
        load_listings(p)
