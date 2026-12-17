# Water Guard

Water Guard simulates water use in one residential building with five virtual flats. It compares the main supply with the sum of the five meters and tracks each flat's daily litres.

Each session generates its own synthetic readings. The app validates every interval, runs a trained Isolation Forest, applies independent detection rules and shows the evidence behind each warning. An unexplained loss cannot establish theft.

**[Open the live Water Guard demo](https://waterguard-sangami.streamlit.app/)** · Free Streamlit Community Cloud hosting · Synthetic data only

Choose **Automatic** and click **Start** once. A zero reading can occur when all five virtual flats are idle. Watch the simulated clock and trend line for the next update. **Pause** before reviewing **History** or saving your CSVs. A sleeping app may take longer to open.

See the [deployment guide](docs/DEPLOYMENT.md), [final verification](docs/FINAL_VERIFICATION.md), [security review](docs/SECURITY_REVIEW.md) and [test results](docs/TEST_REPORT.md).

Use `waterguard:m5-patched` for new runs. The original `waterguard:m5` on port 8503 and pre-update Windows environments still use the old libraries. Save any session CSVs before stopping them. Updating files on disk does not upgrade a running server.

For a demo, open the dashboard ahead of time. In the original local timing study, the first page took about 11 seconds to show **System ready**. Once started, readings typically refreshed about every two seconds. Hosted timings need a separate check.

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

Use Docker Desktop with its Linux engine running. In PowerShell, open the project folder. The first build downloads the Python base image and runtime packages. You can skip the Windows virtual environment for the container.

If the patched container already exists, check it with `docker ps -a --filter name=waterguard-m5-patched`. Run `docker start waterguard-m5-patched` if it is stopped. For a first build and launch, run these commands.

```powershell
Set-Location C:\WaterGuard
docker info --format '{{.OSType}}'
docker build --pull --no-cache -t waterguard:m5-patched .
docker run --detach --name waterguard-m5-patched --publish 127.0.0.1:8505:8501 waterguard:m5-patched
docker ps --filter name=waterguard-m5-patched
```

When the container is healthy, open [Water Guard in Docker](http://127.0.0.1:8505). Press **Start** to check the readings. The host binding limits access to this computer. A rebuilt image needs a new container. Restarting an existing container keeps its original image.

Save any CSVs you need and run `docker stop waterguard-m5-patched` to stop this container. See [local verification and troubleshooting](docs/DEPLOYMENT.md) for health checks and logs.

## Review the dashboard

1. Select **Automatic** and press **Start**. The first run begins at 07:00 on 1 January 2026 in simulated time. A new reading represents two simulated minutes. The dashboard requests an update every two seconds while running.
2. On **Overview**, hover over the supply and recorded flow lines. The solid bars show the five current flows. The pale bars show peaks over the latest 30 simulated minutes, or the available part of that window.
3. At 07:16, **Pause** to inspect the first suspected leakage warning. Look for a 7.96 L/min gap, 1.58 bar pressure and three consecutive gaps above tolerance. **Start** resumes. Automatic mode cycles through all four scenarios.
4. For an independent example, press **Reset**, select **Manual**, choose a scenario and press **Start**. With the default seed, Leakage and Suspected theft produce specific warnings on the third reading. Overuse takes 14 readings to reach 501.34 L for A103. A general advisory can appear earlier. The suspected theft simulation demonstrates unexplained loss. Its cause remains unknown.
5. Open **Flat Monitoring** for daily litres and the 500 L limit. **Alerts** shows both current evidence and the original evidence for each event. **History** shows retained readings and events, newest first.

Switching scenarios affects the next reading. The clock, evidence streak and usage totals continue. Daily totals reset at simulated midnight. **Reset** stops the run, clears its history and totals and restores the original clock, seed and automatic sequence. It keeps the selected page and controls.

### Save your session

**Pause** for matching snapshots, then open **History**. Each download becomes available when it has data.

| Download | Contents in chronological order |
| --- | --- |
| **Download readings CSV** | Up to 500 intervals with start and end times, meter flows, pressure, per-flat daily and cumulative litres, totals, model score, prediction, status, alert count and simulated scenario. |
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
| Overuse | A specific flat exceeded 500 L in a simulated day. |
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
| M6 results and open checks | [Final verification](docs/FINAL_VERIFICATION.md) |
| Instructions for future Codex sessions | [Engineering instructions](AGENTS.md) |
