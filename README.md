# Water Guard

**Live demo** · <https://waterguard-sangami.streamlit.app/>

Water Guard simulates water use in one residential building with five virtual flats. It compares the main supply with the sum of the five meters and tracks each flat's daily litres.

Each session generates its own synthetic readings. The app validates every interval, runs a trained Isolation Forest, applies independent detection rules and shows the evidence behind each warning. An unexplained loss cannot establish theft.

Both timing modes were verified on Streamlit Community Cloud on 18 December 2026. See the [project handover](docs/HANDOVER.md) for a walkthrough. The [local Docker preview](http://127.0.0.1:8509/) is available when the review container is running.

For a short demonstration, choose **Accelerated Demo Mode → Automatic → Start**. In **Real-Time Mode**, the default, the clock follows active elapsed time in India. Both modes use virtual sensors. The first reading arrives after a scheduled refresh. Idle flats can show zero. Save your CSVs before Reset or closing the tab.

The full suite passed 151 tests. In local browser runs, clock changes averaged about two seconds apart. On first use in fresh containers both charts took 6.02–6.52 seconds after Start. See [test results](docs/TEST_REPORT.md) for the conditions and [deployment instructions](docs/DEPLOYMENT.md) for the existing site.

## Run Water Guard in PowerShell

Use Python 3.12. Save any existing session exports and stop the old Streamlit process with Ctrl+C before updating that environment. Run the setup below once for a fresh copy or after dependency changes. The development requirements include the runtime libraries and pytest.

```powershell
Set-Location C:\WaterGuard
if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --upgrade pip==26.3.1
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

To start the local dashboard, run the following command from the project root. Keep the address flag so the listener stays on this computer. Leave the terminal open and visit [Water Guard on this computer](http://127.0.0.1:8501).

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

If port 8501 is busy, add `--server.port=8502` to the Streamlit command and open [the alternate local port](http://127.0.0.1:8502).

## Run Water Guard in Docker

The tested Windows host uses Docker Desktop in Linux mode. Check for the local preview before building. Open [port 8509](http://127.0.0.1:8509/) if it is running. If it exists but is stopped, use `docker start waterguard-timing-m5`.

```powershell
docker ps -a --filter name=waterguard-timing-m5
```

For a first build in a fresh checkout, use a free port and unused container name. The image builds its own Python environment.

```powershell
Set-Location C:\WaterGuard
docker info --format '{{.OSType}}'
docker build -t waterguard:timing-m5 .
docker run --detach --name waterguard-timing-m5 --publish 127.0.0.1:8509:8501 waterguard:timing-m5
docker inspect --format '{{.State.Health.Status}}' waterguard-timing-m5
```

Wait for `healthy`, then start a simulation. Save needed downloads before `docker stop waterguard-timing-m5`. Restarting reuses the original image. Use a new name, tag and port to test a different build alongside it. See [Docker configuration](docs/DEPLOYMENT.md#local-docker-configuration).

## Review the local timing enhancement

Use the current local source or the timing image on port 8509. Earlier containers and screenshots can show a fixed starting clock.

1. Select **Real-Time Mode** (default) for elapsed IST time or **Accelerated Demo Mode** for two simulated minutes per update. Choose **Automatic** and press **Start**. Both start at the current Indian time and request readings about every two seconds. All sensors are virtual.
2. On **Overview**, hover over the supply and recorded flow lines. The pale bars show each flat's peak over the last 30 minutes on the selected clock. The line chart uses retained readings in that window and leaves a break across real-time pauses.
3. After eight Automatic readings, **Pause** to inspect the first suspected leakage warning. Look for three consecutive gaps above 2 L/min and pressure below 2 bar. **Start** resumes. Automatic mode cycles through all four scenarios.
4. For an independent example, save any CSVs, press **Reset**, select **Manual**, choose a scenario and press **Start**. Leakage and Suspected theft produce specific warnings on the third reading. Suspicious water loss leaves the cause unknown. For overuse, run 16 accelerated updates on the same date to exceed 500 L for A103. Live readings vary. A general advisory can appear earlier.
5. Open **Flat Monitoring** for daily litres and the 500 L limit. **Alerts** shows both current evidence and the original evidence for each event. **History** shows retained readings and events, newest first.

Switching scenarios affects the next reading. The clock, evidence streak and usage totals continue. Daily litres reset at midnight on the selected clock. **Reset** stops the run, clears its history and totals, restarts the automatic sequence and unlocks Timing Mode. The selected page and controls remain. A new run uses fresh random draws.

### Save your session

**Pause** for matching snapshots, then open **History**. Each download becomes available when it has data. Both files include the timing mode, time zone, IST offset and virtual data source. In the readings file, `timestamp` starts an interval and `observed` ends it. In the alerts file, `timestamp` records the first event time.

| Download | Contents in chronological order |
| --- | --- |
| **Download readings CSV** | Up to 500 intervals with start and end times, elapsed minutes, meter flows, pressure, per-flat daily and cumulative litres, totals, model score, prediction, status, alert count, simulation mode and scenario. |
| **Download alerts CSV** | Up to 100 new events with timestamp, type, severity, flat and day if applicable, numerical evidence in JSON and explanation. A continuing event keeps one entry. |

The app keeps the two histories separately in memory. Older entries drop out without reducing consumption totals. **Download before resetting, reloading or closing the tab.** Ending a session or restarting the server can erase its history. A new tab starts independently. The dashboard does not read or overwrite the offline evaluation files.

## Read the M2 evaluation

Run the evaluation or the full test suite from the project folder.

```powershell
.\.venv\Scripts\python.exe evaluate.py
.\.venv\Scripts\python.exe -m pytest -q
```

`evaluate.py` trains on seven simulated days of normal use, then compares the model, the rules and the combination on eight new runs. It prints metrics, scenario counts and example alerts, then checks the [training CSV](data/training/normal.csv) and [evaluation CSV](data/testing/evaluation.csv). Missing CSVs are created. A different file at either path is preserved and the command reports the conflict.

| Signal | Interpretation |
| --- | --- |
| Suspected leakage | The gap exceeded 2 L/min for three consecutive valid readings and current pressure is below 2 bar. |
| Suspicious water loss | The same gap persisted without low pressure. Investigate the cause. |
| Overuse | A flat exceeded 500 L in a day on the selected clock. |
| General anomaly | The forest found an unusual reading without a specific rule explanation. |

The hybrid detector flagged **354 of 384** injected abnormal intervals and **10 of 768** normal intervals. The rules alone flagged 260 abnormal intervals and zero normal ones. A high draw can look unusual before a flat reaches the daily limit. The forest can flag it early, but only the daily total triggers an overuse warning. These results apply to this synthetic test. See the [comparison and limitations](docs/TEST_REPORT.md).

## Run the M1 sensor example

```powershell
.\.venv\Scripts\python.exe demo.py
```

Each row starts at the same simulated time with the same random seed. This makes the four scenarios easy to compare. The scenario names describe how the demo generated the readings. They are never evidence of theft.

| Scenario | What to look for |
| --- | --- |
| Normal | Supply and recorded flow almost match. A quiet flat can show zero. |
| Leakage | A positive gap with low pressure. |
| Suspected theft | A positive gap with ordinary pressure. Its cause remains unexplained. |
| Overuse | A103 draws water continuously. The demo repeats this scenario until the daily limit is exceeded or 100 batches have run. |

Each step represents two simulated minutes. With the default seed, A103 reaches **501.34 L in 14 steps**. This takes 28 minutes on the simulated clock. The console runs immediately.

The gap is main flow minus the sum of the five flat flows. For example, a supply of 30 L/min and recorded usage of 25 L/min leave a 5 L/min gap. In two minutes, that amounts to 10 L. Small negative gaps can occur because the simulator includes meter variation.

See [settings](config.py), [simulation](modules/simulator.py), [calculations](modules/processing.py), [model](modules/model.py) and [detector](modules/detector.py). All data are synthetic. The sensor demo retains no session history.

## Project guide

| To understand | Read |
| --- | --- |
| Requirements and exclusions | [Project scope](docs/PROJECT_SCOPE.md) |
| Module responsibilities, units and alert logic | [Architecture](docs/ARCHITECTURE.md) |
| File layout, estimates and milestone checks | [Development plan](docs/DEVELOPMENT_PLAN.md) |
| Approved settings and synthetic ranges | [Decision log](docs/DECISIONS.md) |
| Environment evidence and acceptance results | [Test report](docs/TEST_REPORT.md) |
| Free hosting steps and Docker checks | [Deployment notes](docs/DEPLOYMENT.md) |
| Algorithms, evaluation and demo | [Handover](docs/HANDOVER.md) and [sensor guide](docs/SIMULATOR_GUIDE.md) |
| Timing update | [Released source](https://github.com/sangami-tech/waterguard-streamlit/commit/0c4b51dba3158a81828db0c9a9380276268cec83) and [preparation record](docs/DEPLOYMENT_READINESS.md) |
| Earlier hosted release | [17 December verification](docs/FINAL_VERIFICATION.md) and [image security review](docs/SECURITY_REVIEW.md) |
| Instructions for future Codex sessions | [Engineering instructions](AGENTS.md) |
