"""Screenshots of the three app screens for Figure 1, on a synthetic demo batch.

Run from the repo root:  python report/screenshots.py
Needs `pip install playwright` and Microsoft Edge (Playwright drives the installed Edge,
so no browser download is needed). The demo batch lives in a temporary database, so the
real batch in data/responses/ is never touched. Writes report/figures/screen_*.png.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report" / "figures"
VIEWPORT = {"width": 760, "height": 1000}
CLIP = {"x": 0, "y": 100, "width": 760, "height": 900}  # skip Streamlit's empty header band


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def participant_values(listings) -> dict:
    """What the demo participant types: keen on two units, not interested in one, lukewarm on the rest."""
    plan = {}
    for k, l in enumerate(listings):
        plan[l.id] = None if k == 1 else round(l.posted_rent * (1.25 if k in (0, 2) else 0.9) / 25) * 25
    return plan


def demo_batch():
    """A synthetic batch whose outcome shows every kind of price explanation."""
    from datetime import date

    from clearsublet import config
    from clearsublet.dgs import run_dgs
    from clearsublet.market import Buyer, Market
    from data.synthetic import generate

    for seed in range(1000):
        # A small batch with one fewer subletter than listings, so some unit can go unrented.
        listings, buyers = generate(7, 6 / 7, 0.8, seed=seed)
        you = Buyer("you", config.SUMMER_START, config.SUMMER_END, {})
        fits = [Market(listings, []).compatible(you, l) for l in listings]
        if fits.count(False) != 1 or fits.index(False) > 2 or not fits[1]:
            continue  # one greyed-out card near the top shows the date-overlap rule
        values = {l.id: (v or 0) if ok else 0
                  for (l, ok), v in zip(zip(listings, fits), participant_values(listings).values())}
        you = Buyer("you", config.SUMMER_START, config.SUMMER_END, values)
        m = Market(listings, buyers + [you])
        r = run_dgs(m)
        rented = {l for l in r.assignment.values() if l}
        kinds = [("rented" if l.id in rented else "unrented") + ("+" if r.prices[l.id] > l.floor else "")
                 for l in listings]
        if r.assignment["you"] and {"rented+", "rented", "unrented"} <= set(kinds) and kinds.count("rented+") >= 2:
            return listings, buyers
    raise RuntimeError("no demo seed found")


def main() -> None:
    from playwright.sync_api import sync_playwright

    db = Path(tempfile.mkdtemp()) / "demo.db"
    os.environ["CLEARSUBLET_DB"] = str(db)
    sys.path[:0] = [str(ROOT), str(ROOT / "app")]
    import storage

    listings, buyers = demo_batch()
    for l in listings:
        storage.save_listing(l)
    for b in buyers:
        storage.save_response(b, None)
    storage.set_results_open(True)

    from clearsublet import config
    from clearsublet.market import Buyer, Market

    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(ROOT / "app" / "streamlit_app.py"),
         "--server.port", str(port), "--server.headless", "true", "--client.toolbarMode", "minimal",
         "--browser.gatherUsageStats", "false"],
        cwd=ROOT, env=os.environ.copy(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge")
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=2)
            for _ in range(60):
                try:
                    page.goto(f"http://localhost:{port}")
                    break
                except Exception:
                    time.sleep(0.5)
            page.get_by_role("button", name="I'm leaving my place").wait_for()

            # 1. Someone leaving their place, filling in the listing form (not sent).
            page.get_by_role("button", name="I'm leaving my place").click()
            page.get_by_role("heading", name="Tell us about your place").wait_for()
            page.get_by_label("Describe your place in a few words", exact=True).fill(
                f"Synthetic unit {len(listings) + 1}")
            page.get_by_label("Listed rent, in dollars a month", exact=True).fill("850")
            page.mouse.click(8, 400)  # click empty margin to commit the value
            page.wait_for_timeout(800)
            page.screenshot(path=OUT / "screen_list.png", clip=CLIP)

            # 2. The demo participant saying what they'd pay, one place per screen. A new page load is a
            # new session, so this is a new participant.
            page.goto(f"http://localhost:{port}")
            page.get_by_role("button", name="I want to rent a place").click()
            page.get_by_text("When do you need a place?").wait_for()
            next_button = page.get_by_role("button", name="Next", exact=True)
            next_button.click()
            plan = participant_values(listings)
            you = Buyer("you", config.SUMMER_START, config.SUMMER_END, {})
            fitting = [l for l in listings if Market(listings, []).compatible(you, l)]
            shot = False
            for l in fitting:
                page.get_by_role("heading", name=f"Place {l.id[1:]}:").wait_for()
                if plan[l.id] is None:
                    page.get_by_role("button", name="I don't want this place").click()
                    page.wait_for_timeout(1200)
                    continue
                box = page.get_by_label("Most you'd pay each month, in dollars", exact=True)
                box.fill(str(plan[l.id]))
                box.press("Enter")
                page.wait_for_timeout(1000)
                if not shot:  # the first place they answer with an amount
                    shot = True
                    page.mouse.wheel(0, -5000)
                    page.wait_for_timeout(500)
                    page.screenshot(path=OUT / "screen_value.png", clip=CLIP)
                next_button.click()
                page.wait_for_timeout(1200)

            # 3. Their results: what they got, why, the GroupMe comparison, and the first question.
            page.get_by_role("button", name="Send my answers").click()
            page.get_by_role("heading", name="A few questions").wait_for()
            page.wait_for_timeout(1500)
            page.set_viewport_size({"width": VIEWPORT["width"], "height": 2400})
            page.wait_for_timeout(1000)
            bottom = page.get_by_text("2. If you had typed").bounding_box()
            page.screenshot(path=OUT / "screen_results.png",
                            clip={**CLIP, "height": bottom["y"] - 8 - CLIP["y"]})
            browser.close()
    finally:
        server.terminate()
    print(f"wrote {OUT / 'screen_list.png'}, screen_value.png, screen_results.png")


if __name__ == "__main__":
    main()
