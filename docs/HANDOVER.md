# Water Guard project handover

**Timing enhancement · 18 December 2026** | [Readiness](DEPLOYMENT_READINESS.md) · [Run locally](../README.md) · [Existing site update](DEPLOYMENT.md)

Water Guard is a free educational simulator for one building and flats A101–A105. It answers three questions. How much water entered, how much the five meters recorded, and which readings warrant a closer look? All sensors and test scenarios are synthetic. The app cannot establish theft, locate a physical leak or control equipment.

## Operate the demo

Use [the reviewed Docker build](http://127.0.0.1:8509/) on the test computer, or follow the [setup instructions](../README.md). Allow the charts to load before presenting. A fresh run starts from the current date and time in India and uses new random draws.

| Timing Mode | Manual | Automatic |
| --- | --- | --- |
| Real-Time Mode, default | Select a scenario. At 6 L/min, two active seconds add 0.20 L. | Same elapsed-time calculation. The 37 readings take about 74 seconds at the intended refresh rate. |
| Accelerated Demo Mode | Select a scenario. At 6 L/min, each accepted reading adds 12 L. | The same 37 readings cover 74 simulated minutes. Use this for a short overuse demonstration. |

1. Select **Accelerated Demo Mode**, choose **Automatic**, then **Start**. Scenario selection disables. Look at the current scenario, simulated IST and virtual data label. Count accepted readings under **History → Sensor readings**.
2. On **Overview**, compare the solid supply and dashed consumption lines. For readings 1–5, normal use can include all-zero flow. The pale bars show rolling peaks. The solid bars show current rates.
3. At readings 6–10, the loss has low pressure. The third large gap at reading 8 triggers **Suspected leakage**. On **Alerts**, compare the latest evidence with the original event.
4. Normal readings 11–13 clear the streak. Readings 14–18 simulate suspected theft. Reading 16 triggers **Suspicious water loss** under ordinary pressure. Explain that the system cannot identify a cause or person.
5. Normal readings 19–21 precede overuse at 22–37. Open **Flat Monitoring**. If all 16 overuse intervals fall on one date, A103 adds at least 512 L and exceeds its 500 L daily limit. The exact crossing varies. In real time these 16 intervals alone usually add only 8.53–10.67 L.
6. **Pause**, open **History** and save both CSVs. **Start** resumes with the same history. **Reset** clears the session. To compare clocks, reset, select **Real-Time Mode → Manual → Leakage**, start and watch three or more valid readings. A short pause leaves a break in the real-time trend.

The cycle repeats after 37 automatic readings. In Manual, the scenario choice applies to the next accepted interval. The automatic index waits while Manual is active. Mode changes preserve totals and the gap streak. The clock selector locks during a run and after the first reading until Reset.

## Algorithm inventory

The application uses one learned model plus deterministic calculations and rules. The table covers the runtime, storage and offline evaluation. For implementation boundaries see [architecture](ARCHITECTURE.md).

| Operation | Method and purpose | Implementation |
| --- | --- | --- |
| Scheduling | A monotonic deadline gates a two-second Streamlit fragment. Accept at most one interval per due tick. Ignore early reruns and skip missed deadlines instead of replaying a backlog. | [Clock](../modules/timing.py), [controller](../app.py) |
| Time integration | Anchor at Start in Asia/Kolkata. Real elapsed minutes equal the difference between active wall timestamps in seconds divided by 60. Demo advances exactly 2 minutes per accepted interval. Real resume takes a new anchor. Demo resume uses the last observed time. | [Clock](../modules/timing.py) |
| Scenario sequence | Manual selection or a 37-position cycle advanced modulo 37 after an accepted automatic reading. | [Generator](../modules/simulator.py), [session](../modules/storage.py) |
| Random sampling | One unseeded Python Random instance per live session. Per-flat Bernoulli activity trials and conditional uniform draws for flow, meter variation, extra flow and pressure. The generator state is restored if processing fails. | [Sensor guide](SIMULATOR_GUIDE.md) |
| Batch validation | Require the requested timestamp and duration, exactly five named flat flows, supply and pressure. Check finite nonnegative values and positive, advancing duration. Reject unexpected gaps, duplicate or overlapping intervals. A real resume permits a forward gap. | [Processing](../modules/processing.py) |
| Flow balance | Sum five flows for recorded flow R. Signed imbalance G = supply S − R. Round R and G to nine decimal places. Small negative differences from meter variation are valid. | [Processing](../modules/processing.py) |
| Volume accumulation | Multiply each flow by active minutes. Split at each clock midnight. Track daily and session totals separately with per-meter rounding remainders. A day closing above its limit retains its event even after the new day begins. | [Processing](../modules/processing.py) |
| Rolling maximum | A decreasing double-ended queue per flat drops candidates at least 30 clock minutes old, then removes values no greater than the new one from the back. The front is the peak. The line chart uses retained interval ends in the same window. | [Session](../modules/storage.py), [charts](../modules/dashboard.py) |
| Anomaly detection | An Isolation Forest of 100 randomized trees isolates unusual points with fewer splits. Fit on normal synthetic intervals, cache once per process, use contamination 0.01 and forest seed 303. A negative decision score yields −1, otherwise +1. The score is not a probability. | [Model](../modules/model.py) |
| Rule classification | Count consecutive positive gaps strictly above 2 L/min, reset on any other valid gap and classify on pressure from the third onward. Independently check each flat for daily use strictly above 500 L. | [Detector](../modules/detector.py) |
| Hybrid decision | Preserve specific loss and overuse alerts together. A model outlier adds a General anomaly advisory only if there is no specific rule explanation. A typical score cannot suppress a rule. | [Detector](../modules/detector.py) |
| Event transitions | Compare condition keys by kind, flat and usage date with the previous active set. Save the first evidence once, refresh active evidence and allow recurrence after clearing. Sort same-batch events stably by timestamp. | [Detector](../modules/detector.py) |
| History and export | Independent bounded queues retain 500 readings and 100 events. Reverse display order for History. Serialize chronological UTF-8 CSV snapshots, with JSON alert evidence. Each browser session owns its mutable state. | [Storage](../modules/storage.py), [dashboard](../modules/dashboard.py) |
| Offline comparison | Use separate deterministic training and evaluation runs, then compare per-interval predictions with injected labels using confusion matrices and precision, recall, F1 and false-positive rate. | [Evaluation](../evaluate.py) |

### Virtual sensor inputs

For A101 through A105, draw `rng.random()` in [0, 1) at the interval start. If the draw is below the probability for that hour, use `round(rng.uniform(1.5, 4.5), 2)` L/min. Otherwise use zero. Each flat has a fresh trial on every interval.

| Start hour in India | Probability per flat |
| --- | ---: |
| 06:00–09:00 and 18:00–21:00 | 16% |
| 09:00–18:00 and 21:00–23:00 | 5.5% |
| 23:00–06:00 | 1% |

Each range excludes its end. After the ordinary draws, replace A103 for overuse. Sum the final five flows. Add the drawn difference to the sum and round supply and pressure to two decimals. U(a, b) denotes `rng.uniform(a, b)`.

| Generated scenario | Extra or substituted flow in L/min | Pressure in bar | Rule outcome |
| --- | --- | --- | --- |
| Normal usage | Add U(−0.15, 0.15) when active, otherwise zero | U(2.7, 3.3) | No loss rule expected |
| Leakage | Add U(4, 8) | U(1.2, 1.8) | High · Suspected leakage when the gap persists and pressure < 2 |
| Suspected theft | Add U(4, 8) | U(2.7, 3.3) | Warning · Suspicious water loss when the gap persists and pressure ≥ 2 |
| Overuse | A103 uses U(16, 20), rounded to two decimals. Add U(−0.15, 0.15) meter variation. | U(2.7, 3.3) | Warning · Overuse after exceeding 500 L in a day |

See the [worked examples](SIMULATOR_GUIDE.md) for the exact draw order, reproducible seed-42 examples, volume rounding and midnight arithmetic. Flat totals, labels, clock values and scenario selections never enter the model.

## Model evaluation and interpretation

The ordered inputs are `main_lpm`, `recorded_lpm`, `imbalance_lpm` and `pressure_bar`. The application generates its baseline in memory. It does not train on visitors or require a saved model file.

- **Training** uses seed 101 and seven complete normal days, 5,040 two-minute intervals in [normal.csv](../data/training/normal.csv).
- **Testing** uses seed 202 and eight independent 144-interval runs starting at 00:00, 06:00, 12:00 and 18:00 twice across successive days. Each run has 72 normal, 12 leakage, 12 normal, 12 suspected theft, 12 normal and 24 overuse intervals. The [evaluation CSV](../data/testing/evaluation.csv) contains 768 normal and 384 injected abnormal intervals.
- **Scoring** joins labels after prediction. A positive label means any injected abnormal scenario, including its onset. An active warning or advisory counts as a positive hybrid result. This measures interval detection, not correct diagnosis of a specific cause.

| Method | TN | FP | FN | TP | Precision | Recall | F1 | False-positive rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Isolation Forest | 758 | 10 | 157 | 227 | 95.78% | 59.11% | 73.11% | 1.30% |
| Rules | 768 | 0 | 124 | 260 | 100.00% | 67.71% | 80.75% | 0.00% |
| Hybrid | 758 | 10 | 30 | 354 | 97.25% | 92.19% | 94.65% | 1.30% |

TP and TN are correctly flagged anomalies and correctly unflagged normal intervals. FP counts false alarms and FN counts misses. Precision = TP / (TP + FP). Recall = TP / (TP + FN). F1 = 2TP / (2TP + FP + FN). False-positive rate = FP / (FP + TN).

The hybrid flagged 82 of 96 leakage intervals, 80 of 96 simulated suspected theft intervals and 192 of 192 overuse intervals. High flow can trigger an advisory before the daily threshold is crossed. The three-reading rule also delays specific warnings. These results cannot establish field accuracy.

## Handover checks and limitations

- Run the [local setup and tests](../README.md) and compare [M5 evidence](TEST_REPORT.md#timing-enhancement-milestone-5-review). The approved build passed 151 tests. The trial with 35 accelerated readings gave A103 517.98 L. Exact live readings vary.
- Downloads are separate snapshots. Pause first. Readings use `timestamp` for interval start, `observed` for end and `elapsed_minutes` for integration. Use `simulation_mode` and `simulated_scenario` to reproduce the selection. Both files identify timing mode, Asia/Kolkata, the +05:30 offset and virtual source. An alert timestamp is the first observation of that event.
- History is temporary. At exactly two-second real intervals, 500 readings cover 16 minutes 40 seconds. At two simulated minutes they cover 16 hours 40 minutes. The peak window can outlast the retained trend and CSV. Paused time adds no litres. Real-time peaks age out on the next accepted reading.
- A long running delay represents one constant-flow interval. Draw probabilities apply per interval, so the number of trials per hour differs between clocks. Only physical measurements could validate the assumed flows, pressure and thresholds.
- The 500 L limit is per flat and per clock date. The gap rule counts readings, not elapsed minutes. A brief clock reversal or invalid batch can pause the run. Check the clock, then retry with Start. Save available CSVs before Reset, reconnect or server maintenance.
- All mutable histories live in memory. No durable database, external API, credentials, physical hardware or paid service is required. Review [deployment and recovery](DEPLOYMENT.md) before updating the existing website.
