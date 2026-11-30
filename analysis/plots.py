"""Figures for the report. Every figure has a matching CSV of its numbers in results/.

Sized for one column of a two-column ACM paper (3.4 in wide) and saved at 300 dpi.
Colors: blue = ClearSublet / DGS, orange = FCFS or the constricted set; text stays neutral ink.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from clearsublet.dgs import RoundLog  # noqa: E402
from clearsublet.market import DUMMY_PREFIX  # noqa: E402

BLUE = "#2a78d6"
ORANGE = "#eb6834"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#a3a29c"
GRID = "#e4e3df"
SURFACE = "#ffffff"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.titlesize": 8.5,
    "axes.labelcolor": INK_2,
    "axes.edgecolor": MUTED,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": INK_2,
    "ytick.color": INK_2,
    "text.color": INK,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def _style_axes(ax) -> None:
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def gap_sweep(summary: pd.DataFrame, x: str, out: Path, title: str, xlabel: str,
              ymax: float | None = None) -> None:
    """Mean FCFS gap % (with 95% CI band) against one swept parameter (E3, E4).

    Pass the same `ymax` to panels that are compared side by side.
    """
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    _style_axes(ax)
    mean, ci = summary["gap_pct_mean"], summary["gap_pct_ci95"]
    ax.fill_between(summary[x], mean - ci, mean + ci, color=BLUE, alpha=0.15, linewidth=0)
    ax.plot(summary[x], mean, color=BLUE, linewidth=1.5, marker="o", markersize=4,
            markeredgecolor=SURFACE, markeredgewidth=0.8)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Surplus FCFS loses vs. DGS (%)")
    ax.set_ylim(0, ymax)
    ax.set_title(title, loc="left")
    fig.savefig(out)
    plt.close(fig)


def surplus_histogram(fcfs_surplus: pd.Series, dgs_surplus: float, out: Path, title: str,
                      submission_surplus: float | None = None) -> None:
    """FCFS surplus distribution with the DGS value (and optionally the submission-order FCFS value) marked (E2)."""
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    _style_axes(ax)
    ax.hist(fcfs_surplus, bins=30, color=ORANGE, edgecolor=SURFACE, linewidth=0.5, label="FCFS (random orders)")
    if submission_surplus is not None:
        ax.axvline(submission_surplus, color=INK_2, linewidth=1.2, linestyle="--", label="FCFS (arrival order)")
    ax.axvline(dgs_surplus, color=BLUE, linewidth=2, label="ClearSublet (DGS)")
    ax.set_xlabel("Total surplus net of floors ($/month)")
    ax.set_ylabel("Arrival orders")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3 if submission_surplus else 2,
              handlelength=1.6, columnspacing=1.0)
    ax.set_title(title, loc="left")
    fig.savefig(out)
    plt.close(fig)


def fairness_vs_gain(rows: pd.DataFrame, out: Path, title: str) -> None:
    """Round 2: outcome and procedural fairness (1-5) against each person's ClearSublet - GroupMe gain.

    Two markers per person, nudged apart vertically so equal ratings don't hide each other.
    """
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    _style_axes(ax)
    ax.axvline(0, color=MUTED, linewidth=0.8)
    for col, label, color, marker, dy in [("fair_outcome", "The price I got was fair", BLUE, "o", -0.08),
                                         ("fair_procedure", "The way prices are set is fair", ORANGE, "s", 0.08)]:
        ax.scatter(rows.gain_difference, rows[col] + dy, s=18, color=color, marker=marker, label=label,
                   edgecolor=SURFACE, linewidth=0.5)
    ax.set_yticks(range(1, 6), ["1 disagree", "2", "3", "4", "5 agree"])
    ax.set_ylim(0.5, 5.5)
    ax.set_xlabel("Own gain, ClearSublet minus GroupMe ($/month)")
    ax.set_ylabel("Rating")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, handlelength=1.2)
    ax.set_title(title, loc="left")
    fig.savefig(out)
    plt.close(fig)


def constricted_set_figure(log: RoundLog, out: Path, title: str) -> None:
    """Preferred-seller graph at one DGS round with the constricted set highlighted.

    Buyers on the left, listings on the right. Grey edges are preferred-seller edges,
    blue edges a maximum matching, orange marks the constricted buyers and their
    neighborhood (the listings whose prices rise). Listing labels show the net price p'.
    """
    buyers = list(dict.fromkeys(b for b, _ in log.preferred_edges))
    listings = list(log.prices)
    T, S = set(log.constricted_set), set(log.neighborhood)
    rows = max(len(buyers), len(listings))
    y_b = {b: rows - 1 - k * (rows - 1) / max(len(buyers) - 1, 1) for k, b in enumerate(buyers)}
    y_l = {l: rows - 1 - k * (rows - 1) / max(len(listings) - 1, 1) for k, l in enumerate(listings)}

    fig, ax = plt.subplots(figsize=(3.4, 0.42 * rows + 0.9))
    matched = set(log.matching.items())
    for b, l in log.preferred_edges:
        if (b, l) in matched:
            style = dict(color=BLUE, linewidth=1.8, zorder=2)
        elif b in T:
            style = dict(color=ORANGE, linewidth=1, zorder=1)
        else:
            style = dict(color=MUTED, linewidth=0.8, zorder=1)
        ax.plot([0, 1], [y_b[b], y_l[l]], **style)

    def node(x, y, label, highlighted, dummy, ha):
        face = ORANGE if highlighted else SURFACE
        edge = ORANGE if highlighted else (MUTED if dummy else INK_2)
        ax.scatter([x], [y], s=70, color=face, edgecolors=edge, linewidths=1.2, zorder=3,
                   linestyle="--" if dummy else "-")
        ax.text(x + (-0.07 if ha == "right" else 0.07), y, label, ha=ha, va="center",
                color=INK_2 if dummy else INK)

    for b in buyers:
        dummy = b.startswith(DUMMY_PREFIX)
        node(0, y_b[b], "(no one)" if dummy else b, b in T, dummy, "right")
    for l in listings:
        dummy = l.startswith(DUMMY_PREFIX)
        price = f"+${log.prices[l]}" if log.prices[l] else "$0"
        node(1, y_l[l], f"(no unit)  {price}" if dummy else f"{l}  {price}", l in S, dummy, "left")

    ax.text(-0.07, rows - 0.35, "Subletters", ha="right", color=INK_2, fontweight="bold")
    ax.text(1.07, rows - 0.35, "Listings, price over floor", ha="left", color=INK_2, fontweight="bold")
    ax.legend(handles=[
        Line2D([], [], color=MUTED, linewidth=0.8, label="Preferred seller"),
        Line2D([], [], color=BLUE, linewidth=1.8, label="Maximum matching"),
        Line2D([], [], color=ORANGE, marker="o", linewidth=1, markersize=5, label="Constricted set"),
    ], loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, frameon=False, handlelength=1.6,
        columnspacing=1.0)
    ax.set_xlim(-0.75, 1.95)
    ax.set_ylim(-0.6, rows - 0.1)
    ax.axis("off")
    ax.set_title(title, loc="left")
    fig.savefig(out)
    plt.close(fig)
