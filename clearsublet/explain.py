"""Plain-language explanations of DGS prices for the Results page.

Floors are private. A price that never rose equals the floor, so its explanation
gives no dollar amount; only prices that rose are compared with the listed (posted) rent.
The wording is for a grade 6-8 reader (D-22); tests/test_readability.py scores it.
"""

from __future__ import annotations

from clearsublet.dgs import DGSResult
from clearsublet.market import Market

UNRENTED = ("Not rented. Everyone whose dates fit got a place they liked more, "
            "or would not pay the lowest rent for this one.")
CONTESTED = "{n} people wanted this place, so its price went up until only one still did. It ends {vs}."
ROSE = "People wanted places like this one, so its price went up. It ends {vs}."
FLAT = ("Its price never went up. There were enough similar places for everyone who wanted one, "
        "so it rents at its starting price.")


def competitors(market: Market, result: DGSResult, listing_id: str) -> set[str]:
    """Real buyers who wanted this listing in a round where its price rose."""
    who = set()
    for r in result.rounds:
        if listing_id in r.neighborhood:
            who |= {b for b, l in r.preferred_edges
                    if l == listing_id and b in r.constricted_set and b in market.buyer_by_id}
    return who


def reason_kind(market: Market, result: DGSResult, listing_id: str) -> str:
    """Which kind of explanation a listing gets: 'unrented', 'contested', 'rose' or 'flat'."""
    l = market.listing_by_id[listing_id]
    if listing_id not in {x for x in result.assignment.values() if x is not None}:
        return "unrented"
    if result.prices[listing_id] > l.floor:
        return "contested" if len(competitors(market, result, listing_id)) >= 2 else "rose"
    return "flat"


def explain_prices(market: Market, result: DGSResult) -> dict[str, str]:
    """Listing id -> one plain sentence (or two) on why it ended up at its price."""
    out = {}
    for l in market.listings:
        price = result.prices[l.id]
        diff = abs(price - l.posted_rent)  # only shown when the price rose, so it never reveals the floor
        vs_posted = ("at the listed rent" if diff == 0
                     else f"${diff} {'above' if price > l.posted_rent else 'below'} the listed rent")
        kind = reason_kind(market, result, l.id)
        out[l.id] = {
            "unrented": UNRENTED,
            "contested": CONTESTED.format(n=len(competitors(market, result, l.id)), vs=vs_posted),
            "rose": ROSE.format(vs=vs_posted),
            "flat": FLAT,
        }[kind]
    return out
