"""Plain-language explanations of DGS prices for the Results page.

Floors are private, so explanations talk about posted rent and competition,
never about the sublessor's minimum.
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
        diff = abs(price - l.posted_rent)
        vs_posted = ("at posted rent" if diff == 0
                     else f"${diff} {'above' if price > l.posted_rent else 'below'} posted rent")
        n = len(competitors(market, result, l.id))
        if l.id not in winners:
            out[l.id] = "Nobody valued this unit highly enough at a rent its sublessor would accept."
        elif rose and n >= 2:
            out[l.id] = (f"{n} people wanted this unit, so its price rose until only one still did. "
                         f"It ends {vs_posted}.")
        elif rose:
            out[l.id] = (f"Competition for similar units pushed this price up. It ends {vs_posted}.")
        else:
            out[l.id] = (f"Only one person wanted this unit at its starting price, so there was no "
                         f"bidding up. It ends {vs_posted}.")
    return out
