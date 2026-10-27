"""Regenerate every result into results/.  Run from the repo root:  python -m analysis.run_all"""

from analysis import experiments
from clearsublet import config

EXPERIMENTS = {
    "e1_correctness": experiments.e1_correctness,
    "e2_pilot": experiments.e2_pilot,
    "e3_network_structure_synthetic": experiments.e3_network_structure,
    "e4_floor_sensitivity_synthetic": experiments.e4_floor_sensitivity,
}


def main() -> None:
    config.RESULTS_DIR.mkdir(exist_ok=True)
    for name, fn in EXPERIMENTS.items():
        try:
            df = fn()
        except NotImplementedError as e:
            print(f"[skip] {name}: {e}")
            continue
        df.to_csv(config.RESULTS_DIR / f"{name}.csv", index=False)
        print(f"[ok]   {name}: {len(df)} rows")


if __name__ == "__main__":
    main()
