"""Figures for the report. Every figure has a matching CSV of its numbers in results/."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from clearsublet.dgs import RoundLog


def surplus_histogram(fcfs_surplus: pd.Series, dgs_surplus: float, out: Path, title: str) -> None:
    """FCFS surplus distribution with the DGS value marked (E2)."""
    raise NotImplementedError("M4: surplus histogram")


def gap_sweep(df: pd.DataFrame, x: str, out: Path, title: str) -> None:
    """FCFS gap % against a swept network parameter (E3, E4)."""
    raise NotImplementedError("M4: gap sweep plot")


def constricted_set_figure(log: RoundLog, out: Path, title: str) -> None:
    """Preferred-seller graph at one DGS round with the constricted set highlighted."""
    raise NotImplementedError("M4: constricted-set figure")
