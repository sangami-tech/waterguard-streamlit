"""Recreate Water Guard's synthetic M2 benchmark and compare three detectors."""

from datetime import timedelta
from pathlib import Path
from random import Random

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from config import SIMULATION_START, TEST_SEED, TRAINING_DAYS
from modules.detector import Alert, detect
from modules.model import fit_forest, readings_frame, score_batches, training_data
from modules.processing import process_batch
from modules.simulator import Scenario, generate_batch

# Each independent run includes normal periods between the two loss events.
SCHEDULE = (
    (Scenario.NORMAL, 72),
    (Scenario.LEAKAGE, 12),
    (Scenario.NORMAL, 12),
    (Scenario.SUSPECTED_THEFT, 12),
    (Scenario.NORMAL, 12),
    (Scenario.OVERUSE, 24),
)
METHODS = ("forest", "rules", "hybrid")


def format_alert(alert: Alert) -> str:
    """Keep alert time, severity and evidence together in the CSV and console."""
    return f"{alert.timestamp} [{alert.severity}] {alert.kind} - {alert.explanation}"


def evaluate(forest: IsolationForest) -> pd.DataFrame:
    """Run eight fresh sequences, tracking persistence across scenario changes."""
    rng = Random(TEST_SEED)
    runs = []
    for run, hour in enumerate((0, 6, 12, 18) * 2):
        start = SIMULATION_START.replace(hour=hour) + timedelta(days=TRAINING_DAYS + run)
        previous = None
        batches = []
        labels = []
        for scenario, steps in SCHEDULE:
            for _ in range(steps):
                reading = generate_batch(scenario, start, rng)
                previous = process_batch(reading, previous)
                batches.append(previous)
                labels.append(scenario.value)
                start = previous.end_time

        predictions = score_batches(forest, batches)
        rules = hybrid = None
        outcomes = []
        for batch, prediction in zip(batches, predictions, strict=True):
            rules = detect(batch, rules)
            hybrid = detect(batch, hybrid, prediction)
            outcome = {
                "decision_score": prediction.score,
                "forest": prediction.is_anomaly,
                "rules": bool(rules.active),
                "hybrid": bool(hybrid.active),
                "rules_status": rules.status,
                "hybrid_status": hybrid.status,
                "new_alerts": " / ".join(format_alert(alert) for alert in hybrid.new_alerts),
            }
            outcomes.append(outcome)

        # Join the scenario metadata only after all predictions and rules have run.
        frame = readings_frame(batches)
        frame["run"] = run + 1
        frame["scenario"] = labels
        frame["expected_anomaly"] = frame["scenario"] != Scenario.NORMAL.value
        runs.append(pd.concat([frame, pd.DataFrame(outcomes)], axis=1))
    return pd.concat(runs, ignore_index=True)


def metrics(results: pd.DataFrame) -> pd.DataFrame:
    """Compare interval-level alarms with injected anomalies, including onset."""
    truth = results["expected_anomaly"].to_numpy(dtype=bool)
    rows = []
    for method in METHODS:
        predicted = results[method].to_numpy(dtype=bool)
        tn, fp, fn, tp = confusion_matrix(truth, predicted, labels=[False, True]).ravel()
        precision, recall, f1, _ = precision_recall_fscore_support(
            truth, predicted, average="binary", zero_division=0
        )
        row = {
            "method": method,
            "TN": tn, "FP": fp, "FN": fn, "TP": tp,
            "precision": precision,
            "recall": recall,
            "F1": f1,
            "false_positive_rate": fp / (fp + tn) if fp + tn else np.nan,
        }
        rows.append(row)
    return pd.DataFrame(rows).set_index("method")


def save_csv(frame: pd.DataFrame, path: Path) -> None:
    """Keep an existing CSV intact if its contents differ from this run."""
    content = frame.to_csv(index=False, lineterminator="\n")
    if path.exists():
        if path.read_text(encoding="utf-8") != content:
            raise FileExistsError(f"Existing CSV differs. Preserve or rename it first: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="") as output:
        output.write(content)


def main() -> None:
    """Print synthetic metrics and sample explanations, then export both splits."""
    normal = training_data()
    results = evaluate(fit_forest(normal))
    print(f"Synthetic data only | {len(normal)} normal training rows | {len(results)} test rows")
    print(metrics(results).round(4).to_string())
    print("\nFlagged intervals per scenario")
    counts = results.groupby("scenario")[list(METHODS)].sum()
    counts.insert(0, "total", results.groupby("scenario").size())
    print(counts.to_string())
    print("\nFirst alert of each kind")
    events = results[results["new_alerts"] != ""].drop_duplicates("hybrid_status")
    for message in events["new_alerts"]:
        print(message)

    data = Path(__file__).resolve().parent / "data"
    save_csv(normal, data / "training" / "normal.csv")
    save_csv(results, data / "testing" / "evaluation.csv")
    print("\nVerified data/training/normal.csv and data/testing/evaluation.csv")


if __name__ == "__main__":
    main()
