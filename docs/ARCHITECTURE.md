# Water Guard architecture

**Timing enhancement, local implementation.** The [dashboard](../app.py) runs the simulator, processing, model and rules in one local Streamlit process. The [sensor demo](../demo.py) and [offline evaluation](../evaluate.py) remain separate entry points. There is no separate API, message broker or database.

## Local runtime options

The [native command](../README.md) explicitly binds to 127.0.0.1 port 8501. Keep the address flag for a local-only listener. The [Docker image](../Dockerfile) runs the same entry point as user 10001 under Python 3.12 on Linux. It uses the image's internal port 8501 and a [loopback-only mapping](DEPLOYMENT.md) on the host. Only the runtime files are included. A built-in HTTP probe checks Streamlit health. Live browser tests check the data path. Both options share the same simulation assumptions and temporary session behavior.

The current [local Docker build](DEPLOYMENT.md#local-docker-configuration) uses Python 3.12 on Debian 13 slim and maps the application to `127.0.0.1:8509`. The build checks dependencies before removing pip and ensurepip. It includes the session clock. The [earlier security review](SECURITY_REVIEW.md) applies to a different image on port 8505.

## Community Cloud runtime

The existing website is the target for an approved update. See [release status](DEPLOYMENT_READINESS.md) before comparing the hosted version to the latest local source.

Community Cloud runs [app.py](../app.py) directly from GitHub using Python 3.12 and the root [requirements](../requirements.txt). The shared settings enable static artwork and set the theme. The host manages network binding and the HTTPS endpoint. The browser receives live Streamlit updates over a WebSocket. There is no separate data service or persistent storage. A fresh session or a restart can discard earlier history.

The local Docker security scan applies only to the identified image. Community Cloud provides its own OS and package tooling. Check the hosted build and browser behavior separately.

## Live sessions in the local timing enhancement

- [app.py](../app.py) stores navigation, controls and one `SimulationSession` in Streamlit Session State. Start enables a timed fragment. Pause clears its deadline. Reset replaces only this session's run and leaves navigation and selectors in place.
- [timing.py](../modules/timing.py) schedules one reading per deadline with a monotonic timer. Start and resume wait one refresh interval. Real-Time Mode uses elapsed IST time, excluding pauses. Accelerated Demo Mode advances two simulated minutes per accepted reading. Missed refreshes do not generate a backlog. Timing Mode locks during a run and while readings remain.
- Each session owns a fresh random stream, automatic position and last detection. The latest processed batch carries current totals forward. On a rejected step, the session restores the random stream and pauses before accepting new readings or advancing the clock. Offline examples, training and reproducible tests can supply fixed seeds.
- [storage.py](../modules/storage.py) stores the processed batch, model result, status, active count, simulation mode and scenario after validation and detection. Two queues keep the latest 500 readings and 100 new events independently. Events retain the initial evidence in timestamp order. The fitted forest is reused read-only across sessions.
- Each flat keeps peak candidates separately from history. On acceptance, remove observations at least 30 clock minutes old and candidates that the new flow matches or exceeds. The oldest remaining candidate is the peak. The trend uses retained readings within the same window, with gaps across real-time pauses.
- [dashboard.py](../modules/dashboard.py) presents all four views using the [reference styling](../modules/dashboard.css). History displays interval ends and new events latest first. CSV snapshots use chronological order and include the selected clock, IST offset and virtual source. Downloads trigger no rerun. A session ending can discard both histories. The [recording helper](../modules/preview.py) remains an offline fixture.

## Using the M1 modules offline

1. Call `generate_batch(scenario, timestamp, rng)` with a seeded Python `Random` instance. The returned `SensorBatch` has one interval for all sensors. This prevents different timestamps within one batch. The scenario label stays with the caller.
2. Call `process_batch(batch, previous)`, starting with `previous=None`. For the next batch use the returned `end_time` as its start and pass the previous result. Unless a forward gap follows an explicit real-time resume, a duplicate, overlap, gap or invalid reading raises `ValueError` before any previous totals change.
3. Read `recorded_lpm` and `imbalance_lpm` for flows. For litres, use `interval` for the latest step, `cumulative` for the entire run and `today` for the day at the end of the step. Each exposes `supply_l`, `flat_l`, `recorded_l` and `imbalance_l`.
4. A step ending exactly at midnight starts the new day at zero. The prior day's closing total remains available in that result's `daily` mapping. Each result includes only dates touched by its interval. A run can advance using just its last result.

## Using the M2 modules

1. Call `get_model()` in [model.py](../modules/model.py) to obtain the cached forest. Its initial fit uses seven days of validated normal batches. Repeated calls reuse the fitted object in that process. Treat the object as read-only. The offline evaluation fits its own forest to the exact training rows it exports.
2. Pass the result of M1 processing to `score_batches(forest, [batch])`. The returned list contains one decision score and prediction per input. Negative scores give an outlier prediction of −1. Other scores give +1. The score is not a probability.
3. Call `detect(batch, previous_detection, prediction)` in [detector.py](../modules/detector.py). Start each independent run with `previous_detection=None`. Omit the prediction to exercise the same rules alone. A duplicate or unexpected time gap raises an error before advancing the streak. Real-time resume explicitly permits a forward gap and keeps the previous valid streak.
4. Keep the last processing and detection results separately per session. Use `active` for current conditions and `new_alerts` for one entry per newly observed event. Continuing alerts refresh their evidence. A change in type, a new overuse day or recurrence after resolution starts a new event. The detector stores no growing history.

## Application flow

1. The administrator selects a mode or scenario and uses Start, Pause or Reset. The dashboard shows that all readings are simulated.
2. The simulator produces one batch with its start time, elapsed minutes on the selected clock, main supply, five flat flows in L/min and pressure in bar.
3. Processing validates the whole batch before using it. Reject missing, negative or non-finite sensor values, incorrect flat IDs, nonpositive intervals and mismatched times. A rejected batch must leave totals and history unchanged.
4. Processing derives the recorded flow, signed imbalance and daily volumes. Detection receives numerical readings, computed values and valid history. Scenario names stay outside detection.
5. The model returns an anomaly score and prediction. Rules independently evaluate the readings. An alert records when it happened, type, severity, affected flat if known, evidence with units and a plain-language explanation.
6. Session State retains recent valid readings, totals, controls, active alerts and bounded alert history. Update a continuing alert without duplicating its history entry each refresh. A resolved condition can trigger a new event if it returns.
7. The interface renders the latest state. A redraw or unrelated widget interaction must never count the same interval twice. A session ending or restarting can erase its history.

## Module boundaries

| File | Responsibility |
| --- | --- |
| `app.py` | Page setup, session initialization, simulation controls, orchestration and error messages. |
| `config.py` | Flat IDs, units, timing, limits, tolerances, history bounds and seeds. |
| `modules/simulator.py` | Generate controlled random readings in automatic or manual mode. Keep scenario labels for generation, display, export and evaluation only. |
| `modules/timing.py` | Schedule deadlines and provide the interval on the selected IST clock. |
| `modules/processing.py` | Validate and calculate flow, imbalance and volumes by day on that clock. |
| `modules/model.py` | Train on normal synthetic data, reuse the fitted model, predict and evaluate on separate data. |
| `modules/detector.py` | Apply independent rules and explain model-only anomalies. |
| `modules/storage.py` | Manage session data, alert transitions, bounded histories and CSV exports. |
| `modules/dashboard.py` | Present navigation, cards, Plotly charts, tables, system health and explanations. |

## Units and daily boundaries

- Recorded flow equals the sum of the five flat flow rates.
- Imbalance equals main flow minus recorded flow. Keep the sign. Only a positive gap above tolerance counts toward a loss warning.
- Volume in litres equals flow in L/min multiplied by elapsed minutes on the selected clock. A two-second refresh may represent two seconds of actual elapsed time or two simulated minutes.
- Split intervals at midnight on that clock. For a constant 4 L/min from 23:59 to 00:01, allocate 4 L to each day. Keep daily totals independent of whether older rows have left the history window.
- For the prompt's example, 4 + 5 + 6 + 3 + 7 = 25 L/min. At 30 L/min supply the gap is 5 L/min, or 10 L over two minutes. This is a worked example, not a test run.

## Evidence for detection

| Evidence | Intended result |
| --- | --- |
| No significant abnormality | Normal usage |
| Persistent positive gap above tolerance with reduced pressure | Suspected leakage |
| Persistent positive gap above tolerance without clear leakage evidence | Suspicious water loss, investigate |
| A flat exceeds its daily litre limit | Overuse for that flat, even if the model predicts normal |
| Model flags an unusual pattern with no clear cause | General anomaly |

The model selects exactly `main_lpm`, `recorded_lpm`, `imbalance_lpm`, `pressure_bar` in that order for fitting and inference. Scenario labels and expected outcomes are joined to the evaluation rows only after scoring and rule evaluation. The flat IDs and daily totals are used for per-flat rules. They never enter the forest.

## Dashboard reference

Follow the supplied dashboard image. Use a navy header, blue navigation and four labeled cards for supply, recorded flow, unaccounted flow and active alerts in blue, teal, orange and purple. Show a supply-versus-recorded trend, five flat bars, pressure and an explanation. Use text or symbols alongside green, amber or red status colors. Include automatic and manual controls. Flat Monitoring shows flow, daily litres, limit and status. Alerts and History show current and recent evidence with CSV export. Keep the simulation notice visible on all four views.
