"""Read-only dashboard preview of a recorded M2 run. No live simulation."""

from pathlib import Path

import numpy as np
import pandas as pd

from config import FLAT_IDS

RECORDING = Path(__file__).resolve().parents[1] / "data" / "testing" / "evaluation.csv"
SCENARIOS = {
    "Normal usage": "normal",
    "Leakage": "leakage",
    "Suspected theft": "suspected_theft",
    "Overuse": "overuse",
}
# Each bookmark opens on an example with useful measurements already visible.
BOOKMARKS = {"normal": 38, "leakage": 77, "suspected_theft": 99, "overuse": 134}


def load_recording(path: Path = RECORDING) -> pd.DataFrame:
    """Select the sixth M2 test run and prepare display times and per-flat litres."""
    data = pd.read_csv(path, parse_dates=["timestamp"], keep_default_na=False)
    run = data.loc[data["run"] == 6].reset_index(drop=True)
    numeric = [
        "elapsed_minutes", "main_lpm", "recorded_lpm", "pressure_bar",
        *(f"{flat}_lpm" for flat in FLAT_IDS),
    ]
    required = numeric + [
        "timestamp", "imbalance_lpm", "scenario", "decision_score",
        "hybrid", "hybrid_status", "new_alerts",
    ]
    run = run[required].copy()
    if not pd.api.types.is_datetime64_any_dtype(run.timestamp) or run.timestamp.isna().any():
        raise ValueError("Invalid recorded timestamps.")
    numbers = numeric + ["imbalance_lpm", "decision_score"]
    run[numbers] = run[numbers].apply(pd.to_numeric)
    if (not np.isfinite(run[numbers]).all().all() or (run[numeric] < 0).any().any()
            or (run.elapsed_minutes == 0).any()):
        raise ValueError("Invalid recorded measurements.")
    if not run.scenario.isin(BOOKMARKS).all() or run.hybrid.dtype != bool:
        raise ValueError("Invalid recorded scenario or alert flag.")
    for scenario, index in BOOKMARKS.items():
        if index >= len(run) or run.at[index, "scenario"] != scenario:
            raise ValueError("The recording does not match the dashboard bookmarks.")
    run["observed"] = run.timestamp + pd.to_timedelta(run.elapsed_minutes, unit="min")
    for flat in FLAT_IDS:
        run[f"{flat}_l"] = (run[f"{flat}_lpm"] * run.elapsed_minutes).cumsum().round(2)
    return run


def preview_range(run: pd.DataFrame, mode: str, scenario: str) -> tuple[int, int]:
    """Manual playback stops at the next scenario. Automatic plays to the end."""
    if mode == "Automatic":
        return BOOKMARKS["normal"], len(run) - 1
    name = SCENARIOS[scenario]
    first = BOOKMARKS[name]
    for index in range(first + 1, len(run)):
        if run.at[index, "scenario"] != name:
            return first, index - 1
    return first, len(run) - 1
