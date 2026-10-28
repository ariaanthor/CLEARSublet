"""Plain-language explanations of DGS prices for the Results page.

Floors are private. A price that never rose equals the floor, so its explanation
gives no dollar amount; only prices that rose are compared with posted rent.
"""

from __future__ import annotations

from clearsublet.dgs import DGSResult
from clearsublet.market import Market


def competitors(market: Market, result: DGSResult, listing_id: str) -> set[str]:
    """Real buyers who wanted this listing in a round where its price rose."""
    who = set()
    for r in result.rounds:
        if listing_id in r.neighborhood:
            who |= {b for b, l in r.preferred_edges
                    if l == listing_id and b in r.constricted_set and b in market.buyer_by_id}
    return who


def explain_prices(market: Market, result: DGSResult) -> dict[str, str]:
    """Listing id -> one sentence on why it ended up at its price."""
    winners = {l: b for b, l in result.assignment.items() if l is not None}
    out = {}
    for l in market.listings:
        price, rose = result.prices[l.id], result.prices[l.id] > l.floor
        diff = abs(price - l.posted_rent)  # only shown when the price rose, so it never reveals the floor
        vs_posted = ("at posted rent" if diff == 0
                     else f"${diff} {'above' if price > l.posted_rent else 'below'} posted rent")
        n = len(competitors(market, result, l.id))
        if l.id not in winners:
            out[l.id] = ("Not rented: everyone whose dates fit either got a unit they liked more or "
                         "valued this one below the lowest rent its sublessor would accept.")
        elif rose and n >= 2:
            out[l.id] = (f"{n} people wanted this unit, so its price rose until only one still did. "
                         f"It ends {vs_posted}.")
        elif rose:
            out[l.id] = f"Competition for similar units pushed this price up. It ends {vs_posted}."
        else:
            out[l.id] = ("Its price never rose: there were enough similar units for everyone who "
                         "wanted one, so it rents at its starting price.")
    return out
