"""Train an Isolation Forest on simulated normal use and score validated readings."""

from dataclasses import dataclass
from functools import lru_cache
from random import Random

import pandas as pd
from sklearn.ensemble import IsolationForest

from config import (
    FLAT_IDS,
    FOREST_CONTAMINATION,
    FOREST_SEED,
    SIMULATED_MINUTES,
    SIMULATION_START,
    TRAINING_DAYS,
    TRAINING_SEED,
)
from modules.processing import ProcessedBatch, process_batch
from modules.simulator import Scenario, generate_batch

FEATURES = ("main_lpm", "recorded_lpm", "imbalance_lpm", "pressure_bar")


@dataclass(frozen=True)
class AnomalyResult:
    """A negative decision score indicates an outlier (prediction -1)."""

    score: float
    prediction: int

    @property
    def is_anomaly(self) -> bool:
        return self.prediction == -1


def readings_frame(batches: list[ProcessedBatch]) -> pd.DataFrame:
    """Build a table for CSV export. Only FEATURES enter the forest."""
    return pd.DataFrame.from_records(
        {
            "timestamp": batch.reading.timestamp,
            "elapsed_minutes": batch.reading.elapsed_minutes,
            "main_lpm": batch.reading.main_lpm,
            **{f"{flat}_lpm": batch.reading.flat_lpm[flat] for flat in FLAT_IDS},
            "recorded_lpm": batch.recorded_lpm,
            "imbalance_lpm": batch.imbalance_lpm,
            "pressure_bar": batch.reading.pressure_bar,
        }
        for batch in batches
    )


def training_data() -> pd.DataFrame:
    """Produce complete simulated days using only the normal generator."""
    rng = Random(TRAINING_SEED)
    timestamp = SIMULATION_START.replace(hour=0, minute=0)
    previous = None
    batches = []
    for _ in range(TRAINING_DAYS * 1440 // SIMULATED_MINUTES):
        reading = generate_batch(Scenario.NORMAL, timestamp, rng)
        previous = process_batch(reading, previous)
        batches.append(previous)
        timestamp = previous.end_time
    return readings_frame(batches)


def fit_forest(normal_data: pd.DataFrame) -> IsolationForest:
    """Fit a reproducible model using the same four ordered columns as inference."""
    forest = IsolationForest(
        n_estimators=100,
        contamination=FOREST_CONTAMINATION,
        random_state=FOREST_SEED,
    )
    return forest.fit(normal_data.loc[:, list(FEATURES)])


@lru_cache(maxsize=1)
def get_model() -> IsolationForest:
    """Reuse the fitted normal baseline for the lifetime of this Python process."""
    return fit_forest(training_data())


def score_batches(
    forest: IsolationForest, batches: list[ProcessedBatch]
) -> list[AnomalyResult]:
    """Score one or many processed intervals without refitting or passing labels."""
    if not batches:
        return []
    features = readings_frame(batches).loc[:, list(FEATURES)]
    scores = forest.decision_function(features)
    predictions = forest.predict(features)
    return [
        AnomalyResult(float(score), int(prediction))
        for score, prediction in zip(scores, predictions, strict=True)
    ]
