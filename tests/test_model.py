"""Check training isolation, feature order, inference and the synthetic benchmark."""

from random import Random

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest

from config import SIMULATION_SEED, SIMULATION_START, TEST_SEED, TRAINING_SEED
from evaluate import METHODS, evaluate, metrics, save_csv
from modules.model import (
    FEATURES,
    fit_forest,
    get_model,
    readings_frame,
    score_batches,
    training_data,
)
from modules.processing import process_batch
from modules.simulator import Scenario, generate_batch


@pytest.fixture(scope="module")
def training():
    return training_data()


@pytest.fixture(scope="module")
def benchmark():
    return evaluate(get_model())


def test_only_normal_training_with_separate_times_and_seeds(training, benchmark):
    assert TRAINING_SEED != TEST_SEED
    assert training.timestamp.max() < benchmark.timestamp.min()
    assert training.timestamp.is_unique and benchmark.timestamp.is_unique
    assert "scenario" not in training
    assert training.imbalance_lpm.abs().max() <= 0.15
    assert training.pressure_bar.between(2.7, 3.3).all()
    assert set(benchmark.scenario) == {scenario.value for scenario in Scenario}
    assert (benchmark.expected_anomaly == (benchmark.scenario != "normal")).all()


def test_cached_fitted_forest_uses_only_four_ordered_inputs():
    model = get_model()
    assert model is get_model()
    assert isinstance(model, IsolationForest)
    assert len(model.estimators_) == 100
    assert tuple(model.feature_names_in_) == FEATURES == (
        "main_lpm", "recorded_lpm", "imbalance_lpm", "pressure_bar"
    )


def test_column_order_and_unrelated_metadata_cannot_change_fit(training):
    shuffled = training.loc[:, training.columns[::-1]].copy()
    shuffled["scenario"] = "untrusted metadata"
    shuffled["expected_anomaly"] = True
    alternate = fit_forest(shuffled)
    assert tuple(alternate.feature_names_in_) == FEATURES
    sample = training.loc[:99, list(FEATURES)]
    np.testing.assert_array_equal(
        alternate.decision_function(sample), get_model().decision_function(sample)
    )


def test_single_and_batch_inference_match_sklearn():
    batches = [
        process_batch(generate_batch(scenario, SIMULATION_START, Random(SIMULATION_SEED)))
        for scenario in Scenario
    ]
    model = get_model()
    outputs = score_batches(model, batches)
    inputs = readings_frame(batches).loc[:, list(FEATURES)]
    assert outputs[0] == score_batches(model, [batches[0]])[0]
    assert not outputs[0].is_anomaly
    assert outputs[-1].is_anomaly
    assert score_batches(model, []) == []
    np.testing.assert_allclose(
        [output.score for output in outputs], model.decision_function(inputs)
    )
    assert [output.prediction for output in outputs] == model.predict(inputs).tolist()
    assert all(output.is_anomaly == (output.score < 0) for output in outputs)


def test_reproducible_benchmark_includes_real_predictions(training, benchmark):
    repeated = evaluate(fit_forest(training))
    pd.testing.assert_frame_equal(benchmark, repeated, check_exact=True)
    assert set(benchmark.forest) == {True, False}
    assert (benchmark.forest == (benchmark.decision_score < 0)).all()
    assert (benchmark.hybrid == (benchmark.rules | benchmark.forest)).all()
    assert (benchmark.rules & ~benchmark.forest).any()
    assert (benchmark.forest & ~benchmark.rules).any()


def test_each_run_alerts_once_per_specific_condition(benchmark):
    for _, run in benchmark.groupby("run"):
        for kind in ("Suspected leakage", "Suspicious water loss", "Overuse"):
            active = run[run.hybrid_status == kind]
            assert len(active) > 1
            assert (active.new_alerts != "").sum() == 1


def test_exported_events_include_end_time_kind_and_severity(benchmark):
    events = benchmark[benchmark.new_alerts != ""]
    for event in events.itertuples():
        end = event.timestamp + pd.Timedelta(minutes=event.elapsed_minutes)
        assert event.new_alerts.startswith(str(end))
        assert event.hybrid_status in event.new_alerts
        assert any(level in event.new_alerts for level in ("[High]", "[Warning]", "[Advisory]"))


def test_metrics_on_known_predictions():
    frame = pd.DataFrame({
        "expected_anomaly": [False, False, False, True, True],
        **{method: [False, False, True, True, False] for method in METHODS},
    })
    for row in metrics(frame).itertuples():
        assert (row.TN, row.FP, row.FN, row.TP) == (2, 1, 1, 1)
        assert row.precision == row.recall == row.F1 == 0.5
        assert row.false_positive_rate == pytest.approx(1 / 3)


def test_csv_export_is_repeatable_and_protects_existing_files(benchmark, tmp_path):
    target = tmp_path / "testing" / "sample.csv"
    sample = benchmark.head(8)
    save_csv(sample, target)
    save_csv(sample, target)
    with pytest.raises(FileExistsError):
        save_csv(benchmark.tail(8), target)
    loaded = pd.read_csv(target, parse_dates=["timestamp"], keep_default_na=False)
    pd.testing.assert_frame_equal(loaded, sample)
