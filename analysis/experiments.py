"""Experiments for the report. Each returns a DataFrame; run_all.py saves CSVs and figures.

E1  correctness: surplus / VCG-price / envy match rates over random instances
E2  pilot: DGS vs FCFS distribution on real listings + responses
E3  network structure: FCFS gap % vs buyer-to-listing ratio and overlap density (synthetic)
E4  sensitivity: gap % under floor fractions 0.80 / 0.85 / 0.90 / 1.00
"""

from __future__ import annotations

import pandas as pd

FLOOR_FRACTIONS = [0.80, 0.85, 0.90, 1.00]


def e1_correctness(n_instances: int = 500, seed: int = 0) -> pd.DataFrame:
    raise NotImplementedError("M4: E1")


def e2_pilot() -> pd.DataFrame:
    raise NotImplementedError("M4: E2 (needs real listings and responses)")


def e3_network_structure(seed: int = 0) -> pd.DataFrame:
    raise NotImplementedError("M4: E3")


def e4_floor_sensitivity(seed: int = 0) -> pd.DataFrame:
    raise NotImplementedError("M4: E4")
