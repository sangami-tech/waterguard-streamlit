# Verification and acceptance report

## Timing enhancement milestone 6 preflight

**18 December 2026, Awaiting Approval.** Verified an isolated source copy in the already tested Windows Python 3.12.10 environment. GitHub read-only repository and commit queries returned the public repository `sangami-tech/waterguard-streamlit`, default branch `main` and SHA `763dd4ea7940a63411fb9f8ac944f3a7b5f1ae04`. This matched `git rev-parse HEAD`. The candidate includes local changes beyond that baseline.

### Candidate checks

The local helper `.m5-check/m6-timing-review/verify.py` used `git ls-files` plus the six reviewed additions listed in [deployment readiness](DEPLOYMENT_READINESS.md#candidate-contents). It checked file scope, Python syntax, Streamlit configuration, relative Markdown references and common credential and personal-path patterns. This limited pattern check cannot guarantee that every possible secret would be detected.

The following commands ran against the isolated copy using the existing test environment. The current project root was the starting directory.

```powershell
$python = (Resolve-Path '.\.m5-check\.venv\Scripts\python.exe').Path
Set-Location -LiteralPath '.\.m5-check\m6-timing-review\candidate'
& $python -B -m pytest -q -p no:cacheprovider --tb=short
& $python -B evaluate.py
```

| Check | Actual result |
| --- | --- |
| Source inventory | 48 files including 21 Python files and 14 Markdown files. All 324 relative references resolved. The limited pattern check found no matches. All six direct pins matched the environment. The imported timing module came from the isolated folder. |
| Full suite | **151 passed in 34.65 s**, with no failures or skips. This repeats the M5 suite. |
| Offline comparison | Reproduced 5,040 training rows and 1,152 evaluation rows. Hybrid TN 758, FP 10, FN 30 and TP 354 matched M5. |
| Docker parity | Using the M5 inspection and hash commands from the isolated folder matched all 14 runtime files with `waterguard-timing-m5` on port 8509. The container was healthy, UID 10001, Python 3.12.16. HTTP 200 and health `ok`. |

Only documentation was finalized after the isolated run. The packaging check compares the remaining files to the tested copy and verifies every archive member against the current working file. The [M5 browser results](#timing-enhancement-milestone-5-review) and the owner's Docker review remain the current browser evidence. M6 did not install packages, rebuild or rescan the image, retest the hosted application, push to GitHub or change the cloud site.

## Timing enhancement milestone 5 review

**18 December 2026, Completed and approved.** The owner manually verified the M5 Docker application after reviewing these results. M5 tested the local working source, including uncommitted timing changes. All readings are synthetic. The original release records below describe earlier builds.

### Full suite and regression checks

From the project root on Windows, with the existing Python 3.12.10 environment.

```powershell
.\.m5-check\.venv\Scripts\python.exe -B -m pip check
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short
.\.m5-check\.venv\Scripts\python.exe -B -m pytest --collect-only -q -p no:cacheprovider
.\.m5-check\.venv\Scripts\python.exe -B evaluate.py
git diff --check
```

**151 passed in 54.27 s** with no failures, skips or deselections. The collection count by file was 19 dashboard, 19 detector, 25 live intervals, 9 model, 48 processing, 15 simulator, 11 storage and 5 timing. The count covers the entire suite once. The package check reported no broken requirements. Git found no whitespace errors.

The offline benchmark reproduced 5,040 normal training rows and 1,152 evaluation rows. PowerShell `Get-FileHash` before and after confirmed unchanged SHA-256 values for `data/training/normal.csv` and `data/testing/evaluation.csv`. The hybrid result matched the saved baseline with 354 true positives, 758 true negatives, 10 false positives and 30 false negatives. Precision was 0.9725, recall 0.9219 and F1 0.9465. These describe the seeded synthetic benchmark only. No model, rule or simulator changes were needed.

### Docker compatibility

```powershell
docker version
docker build --progress=plain -t waterguard:timing-m5 .
docker image inspect waterguard:timing-m5 --format '{{.Id}} {{.Config.User}} {{.Os}}/{{.Architecture}}'
docker run --detach --name waterguard-timing-m5 --publish 127.0.0.1:8509:8501 waterguard:timing-m5
docker inspect --format '{{.State.Health.Status}} {{.RestartCount}} {{.NetworkSettings.Ports}}' waterguard-timing-m5
docker port waterguard-timing-m5
docker exec waterguard-timing-m5 id -u
docker exec waterguard-timing-m5 python --version
(Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:8509/_stcore/health).Content
(Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:8509/).StatusCode
```

Docker 29.10.1 built `sha256:9c87392c184db9b9264b00d53bc2cf547c62b250269c33de179ea183cf69b47a` for Linux amd64. The Dockerfile used Python 3.12 slim Trixie. Docker reused the OS and dependency layers and copied the current app. A comparison using `docker exec waterguard-timing-m5 sha256sum` and host `Get-FileHash` matched all 14 paths allowed by `.dockerignore`. Inside the running image, Python 3.12.16 reported all six pinned versions through `importlib.metadata` including Streamlit 1.68.0, Pillow 13.0.0 and scikit-learn 1.9.1.

The review container ran as user waterguard, UID 10001, with a healthy status and zero restarts. The only host binding was [127.0.0.1:8509](http://127.0.0.1:8509/). The health endpoint returned `ok` and the landing page returned HTTP 200. Existing previews remained in place. The browser checks below exercised the app inside Docker. Pytest ran on Windows.

### End-to-end browser results

The desktop browser controller could not initialize. The fallback used bundled Playwright with isolated headless Microsoft Edge 159.0.4402.55. I visually reviewed rendered screenshots from the browser runs, including all four pages and the empty History after Reset. Browser clicks were automated. The owner's separate M4 manual approval covers the earlier hands-on review.

| Session and selection | Readings | Events | Observed result |
| --- | ---: | ---: | --- |
| Docker, Real-Time, Manual | 14 | 1 | Leakage first triggered at 13:27:09 IST. At 13:27:25 updated evidence showed 11 consecutive high gaps. The trend left a break over an 8.953058 s pause. |
| Docker, Accelerated, Automatic | 35 | 4 | Normal usage, leakage, suspected theft and overuse ran in order with normal intervals between events. A103 reached 517.98 L at 14:36:54 simulated IST. |
| Windows source on 8508, Real-Time, Automatic | 16 | 2 | Leakage then suspicious water loss. A 5.325192 s pause added no volume. |
| Docker, Accelerated, Manual | 14 | 2 | After pausing and resuming, each interval was still two simulated minutes. A103 reached 505.42 L. |
| Docker, Real-Time, Automatic | 16 | 5 | The expected loss warnings and model advisories appeared. The measured pause gap was 5.049767 s. |

In the accelerated Automatic run, the third consecutive high gap at normal pressure was 5.50 L/min at 2.83 bar. The rule raised **Suspicious water loss** and left the cause unknown even with a typical model score of 0.0303. A separate score of −0.0578 produced a General anomaly advisory. These observations confirm the separate decisions. A fresh Manual normal run showed zero flow with no alerts. Reset cleared both histories, disabled both downloads and unlocked Timing Mode. Selecting the other clock then produced a new Manual warning without stale rows.

The browser saved **five pairs of CSVs** via the actual download buttons. An independent Python check parsed all 95 readings and 14 events. It recalculated elapsed time, supply, recorded flow, signed gap, per-flat daily and cumulative volumes, total litres, score sign, active counts and first-event order. It compared timestamps, IST offsets, virtual source, mode and scenario. All checks passed. The live runs stayed within one day. Midnight splits, alert order, retention boundaries and peak expiry were covered with controlled clocks in pytest.

### Refresh and startup

For each row below the browser sampled the displayed clock on animation frames for 13 successive readings on Overview at 1280 × 960. All 39 displayed timestamps matched the exported interval ends to the second. The table measures 12 elapsed browser intervals per run, excluding the wait for the first reading. The initial exploratory browser runs used coarser polling and are excluded from these measurements.

| Run | Mean | Minimum | Maximum |
| --- | ---: | ---: | ---: |
| Windows Real-Time, Automatic | 1.977 s | 1.567 s | 2.281 s |
| Docker Accelerated, Manual | 2.001 s | 1.950 s | 2.049 s |
| Docker Real-Time, Automatic | 1.993 s | 1.264 s | 2.699 s |

All 36 measured intervals met the five-second display target. These are local clock updates. Browser scheduling, machine load and rendering can affect the timing.

Two separate fresh containers tested startup after HTTP health became ready. Each ran with `docker run --detach --rm --publish 127.0.0.1::8501 waterguard:timing-m5` and was stopped by its own returned ID after the check. The first trial overlapped other local checks. The second ran separately.

| Trial | Navigation to System ready | Start to first numeric card | Start to both charts visible |
| --- | ---: | ---: | ---: |
| 1 | 3.962 s | 3.258 s | 6.515 s |
| 2 | 3.754 s | 3.710 s | 6.020 s |

The first number met the target in both trials. **Both charts took more than five seconds on first load.** Allow time for the initial charts before demonstrating the app. No claim is made about other browsers, mobile devices, sustained concurrent load or cloud speed. This review did not perform a fresh vulnerability scan, a cache-free build or a public deployment.

### Local test evidence

The ignored `.m5-check/m5-dashboard-review/` folder contains the browser scripts, timestamps, screenshots, CSVs and their independent check. The runs used the bundled Node.js runtime with Playwright, and bundled Python for CSV parsing. From that folder the test entry points were `node layout.cjs`, `node accelerated.cjs`, `node realtime.cjs`, `node cadence.cjs`, `node startup.cjs <temporary-loopback-url>` and `python -B check_csv.py real auto native demo container`. The interactive review container remains on 8509. No new dependency was installed.

## Timing enhancement milestone 4 review

**18 December 2026, Completed and approved.** The owner manually verified the four pages, both clocks, graph updates, alerts, history and CSV downloads. The checks below used synthetic data, controlled clocks and the existing Windows Python environment.

### Commands and results

From the project root in PowerShell, the first command reproduced two problems. The second selected the M4 integration tests after correction.

```powershell
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_live_intervals.py::test_midnight_alert_order_in_history_and_csv tests/test_dashboard.py::test_real_trend_leaves_a_break_for_a_pause --tb=short
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_dashboard.py tests/test_detector.py tests/test_storage.py tests/test_live_intervals.py --tb=short
```

| Selection | Result |
| --- | --- |
| Midnight event order in two modes and one real-time pause, before fixes | 3 failed in 12.40 s |
| Same checks after fixes | 3 passed in 12.44 s |
| Four selected test files with all M4 changes | **74 passed in 58.07 s, zero failures** |

The 74 include the three regression cases and the six CSV and peak checks deferred at M3. The runs overlap and their counts should not be added together.

### Evidence from the selected tests

- **Clocks and pages.** Streamlit AppTest exercised Overview, Flat Monitoring, Alerts and History in both timing modes with Manual and Automatic selection. A separate 37-reading run for each combination used the existing Isolation Forest. The controlled two-second updates covered 74 real seconds or 74 simulated minutes. The automatic demo crossed the overuse threshold while the short real-time run stayed below it.
- **Midnight.** A fixed meter and a neutral model result isolated event ordering. The same interval produced A103 overuse at 00:00 for the previous day (502.5 L) and suspected leakage at 00:01. Both clocks now retain and export that order. A103 opened the new day with 4.5 L by 00:01. Only the leak warning stayed active.
- **Trend and peaks.** A four-minute real pause left a break in both Plotly traces with just two recorded intervals. A controlled 4.5 L/min peak remained after 900 two-second real readings or 15 accelerated readings and fell to 1.5 L/min on the next update. The rolling peak survived removal of its source row from the 500-reading history. A 35-minute real pause cleared the old peak on the first new reading.
- **History and downloads.** In each mode the test captured the UTF-8 bytes passed to both Streamlit download buttons after one Automatic normal reading and four Manual suspected theft readings. The screen showed the newest reading first. The CSV kept the original mode, scenario, exact clock times, +05:30 offset and source. Suspicious water loss appeared once with the third high gap while active evidence reached four. Reset disabled both downloads and cleared their payloads. A separate retention check verified 500 readings and 100 events.

### Local preview and limits

The following command ran as a hidden local preview. The health endpoint returned `ok` and the root returned HTTP 200.

```powershell
.\.m5-check\.venv\Scripts\python.exe -B -m streamlit run app.py --server.address=127.0.0.1 --server.port=8508 --server.headless=true --server.fileWatcherType=none
(Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:8508/_stcore/health).Content
(Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:8508/).StatusCode
```

AppTest checked controls, chart data and download payloads. Browser appearance, real download clicks, refresh timing, the full suite and Docker were outside this M4 run. No GitHub push or cloud change.

## Timing enhancement milestone 3 review

**18 December 2026, Completed and approved.** Tested the working source on Windows with the existing local Python environment. This is a targeted run for the sensor generator, time intervals, litres and simulation controls. The test data are synthetic.

### Reproduce the M3 checks

Run from the project root in PowerShell.

```powershell
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_live_intervals.py -k "many_two_second or meter_must_use"
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_simulator.py tests/test_processing.py tests/test_timing.py tests/test_live_intervals.py tests/test_storage.py tests/test_dashboard.py::test_m3_start_pause_resume_and_reset -k "not csv and not peak"
```

| Selection | Actual result |
| --- | --- |
| Five new volume and interval checks, before correction | 5 failed, 18 deselected in 5.03 s |
| Same five checks after correction | 5 passed, 18 deselected in 8.17 s |
| Broader M3 selection after correction | **98 passed, 6 deselected in 30.42 s**, zero failures |

The five focused checks are included in the 98. The six deselected CSV and peak tests ran in the M4 selection above. The counts refer only to the files and test selected above.

### What the checks established

- The 750th two-second reading at a fixed 20 L/min now produces exactly 500 L for A103 and no overuse event. The next reading produces 500.666666667 L and one overuse event. The test substitutes a controlled flow and a neutral AI verdict to isolate arithmetic and the existing threshold.
- For both timing modes, a mismatched first timestamp or duration pauses the session without recording readings, advancing the automatic sequence, retaining an alert or consuming the random stream. Other cases cover fresh sessions, deterministic examples, all 24 start hours, scenario draw ranges, finite sensor values and the original automatic sequence.
- At 6 L/min the two-second real interval adds 0.2 L and an accelerated interval adds 12 L. The checks include a delayed reading, a midnight split, a pause spanning midnight and a 60-second pause in a Streamlit AppTest session. Reset leaves the next session stopped and empty until Start.
- The example below regenerated the offline training records in memory. All **5,040** rows matched `data/training/normal.csv` after newline normalization. Four first readings from separate seed-42 runs also matched the [mentor guide](SIMULATOR_GUIDE.md). No dataset was overwritten.

```powershell
@'
from pathlib import Path
from modules.model import training_data
from modules.simulator import Scenario,generate_batch
from modules.processing import process_batch
from config import SIMULATION_START,SIMULATION_SEED
from random import Random
data=training_data()
assert data.to_csv(index=False,lineterminator="\n") == Path('data/training/normal.csv').read_text(encoding='utf-8')
print('Normal training rows identical after newline normalization',len(data))
for scenario in Scenario:
    a=Random(SIMULATION_SEED)
    first=process_batch(generate_batch(scenario,SIMULATION_START,a))
    print(scenario,first.reading.flat_lpm,first.reading.main_lpm,first.recorded_lpm,first.imbalance_lpm,first.reading.pressure_bar)
'@ | .\.m5-check\.venv\Scripts\python.exe -B -
```

### Local preview for the owner

Started the local source via PowerShell `Start-Process` with the following executable and arguments.

```powershell
.\.m5-check\.venv\Scripts\python.exe -B -m streamlit run app.py --server.address=127.0.0.1 --server.port=8507 --server.headless=true --server.fileWatcherType=none
```

Two local `Invoke-WebRequest` checks returned `ok` from `/_stcore/health` and HTTP 200 from `/`. The only listener on port 8507 was `127.0.0.1`. The earlier Docker container on 8506 predates the M3 fixes.

No manual browser check, full release test run, Docker rebuild or cloud verification was performed at this review. Existing M4 integration remains pending separate approval.

## Timing enhancement milestone 2 review

**18 December 2026 · Completed and approved.** Ran the following with the existing patched Windows environment from the project root.

```powershell
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_timing.py
```

**5 passed in 0.08 s.** The checks covered Asia/Kolkata, delayed updates and pause/resume in both modes, locking the selected timing mode and rejecting nonadvancing real time. These are clock tests. They do not establish visible browser refresh speed.

### Additional results obtained before separate approvals

These results describe the combined local working tree, not acceptance of later milestones. The runs overlap and should not be added together. Each pytest selection used the same command prefix as above.

| Test selection or command | Actual result |
| --- | --- |
| `tests/test_timing.py tests/test_live_intervals.py tests/test_storage.py tests/test_processing.py tests/test_detector.py tests/test_simulator.py tests/test_model.py` | 112 passed in 6.68 s |
| `tests/test_dashboard.py tests/test_storage.py -x` | 21 passed in 8.83 s |
| `tests/test_live_intervals.py tests/test_dashboard.py tests/test_storage.py` | 42 passed in 13.00 s |
| Full suite, no test path | 131 passed in 14.76 s |
| `docker desktop start --timeout 120` and `docker build --progress=plain -t waterguard:timing-local .` | Docker engine 29.10.1 started. Build succeeded using cached dependency layers. |
| `docker run --detach --name waterguard-timing-review --publish 127.0.0.1:8506:8501 waterguard:timing-local` | Local Linux container started with Python 3.12.16 and a working IST clock. The first HTTP probe ended prematurely during startup. A retry returned health `ok` and HTTP 200 for the landing page. |

The dashboard tests used Streamlit AppTest. Manual browser verification, hosted tests and deployment were not performed for this update.

## Timing enhancement milestone 1

**Completed · 18 December 2026**. Local review of the existing release at `763dd4e` before any application changes. These results establish the baseline only.

| Check | Observed result |
| --- | --- |
| `Get-Location`, `git status --short --branch`, `git log -1 --format="%h %s"`, `Test-Path ENVIRONMENT.md` | Project root on `main`, only the existing `output/` untracked. No environment inventory file. |
| Existing patched Python environment | Python 3.12.10, Streamlit 1.68.0 and pytest 9.2.0. The restricted shell could not launch the base Python executable. The same environment worked with local access. `ZoneInfo("Asia/Kolkata")` resolved successfully. |
| `.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider` | **105 passed in 35.18 seconds**. Zero failures or skips. |
| In-memory replay via `.\.m5-check\.venv\Scripts\python.exe -B -` | Two independent automatic sessions started at monotonic seconds 0 and 100. Each accepted 37 updates spaced two seconds apart. Both covered 07:00 to 08:14 on 1 January 2026 and produced six events. Readings and alerts were identical, including both CSV byte comparisons. |
| Timer and pause probe in the same replay | First update immediately counted two minutes. After a gap from second 72 to 90, one update counted two minutes and a repeated tick at 90 did nothing. After Pause and Start at 300, the next update at 302 counted two simulated minutes. These times were controlled inputs, not a browser speed measurement. |

The current program intentionally uses a fixed start, seed and duration. Some tests assert that behavior. Keep deterministic fixtures for the original demo and add separate live session tests for both clocks. In the proposed Real-Time Mode, 15 intervals of exactly two seconds would account for 30 seconds of use and 500 intervals would account for 16 minutes 40 seconds. A complete 30-minute real-time peak needs more than the retained export rows.

No tests of the proposed modes, manual browser verification, container rebuild or cloud deployment were performed in this review.

## M0 · 16 December 2026

**Scope of evidence.** This was a documentation and environment review on Windows. No application code or tests existed in the selected workspace. The table records tool checks separately from product acceptance. No new dependencies were installed. The first restricted shell could see Git and VS Code but could not resolve Python or Docker. The results below use the local user environment for those checks.

### Workspace and source checks

| Check | Observed result |
| --- | --- |
| `Get-Location` and `Get-ChildItem -Force` before changes | `C:\WaterGuard` had zero entries, including hidden entries. |
| `git status` and `git remote -v` in that folder | Both returned `fatal: not a git repository (or any of the parent directories): .git`. |
| Git inspection of `Downloads\waterguard\waterguard` under the user profile | `## main...origin/main` with no listed changes. Local HEAD `3115190` dated 2026-11-29. The remote points to [sangami-tech/Water_Guard](https://github.com/sangami-tech/Water_Guard). The first restricted Git check reported different ownership. Rechecking as the owner required no Git configuration change. |
| `git ls-files`, README and source review there | FastAPI, SQLite, two simulated zones, an HTML dashboard, tests, Dockerfile and Render configuration. These do not verify any acceptance criterion for the new application. |
| GitHub read-only check | The linked account has admin access to the earlier public repository. Its main README describes the older project. Requests for root ENVIRONMENT.md and AGENTS.md returned 404. |
| `OneDrive\Dokumen\ChatGPT\WaterGuard` under the user profile | Only a Git metadata directory was visible. Git reported `## No commits yet on master` and listed no remotes. |
| Source inventory | Read both Word documents, inspected the dashboard image and checked the earlier archive listing. No original ENVIRONMENT.md or matching Streamlit sample was located. |

### Tool checks

| Command or check | Actual finding |
| --- | --- |
| PowerShell and OS version checks | PowerShell 7.7.0, 64-bit Windows NT 10.0.26300.0 |
| `code --version` | VS Code 1.148.0 x64 |
| `git --version` and configuration presence | Git 2.55.0.windows.2. User name and email configured. |
| `py -0p` and interpreter queries | Python 3.11.9, 3.12.10 and 3.14.7. Bare `py` defaults to 3.14. |
| `python --version` and `sys.prefix != sys.base_prefix` | Python 3.12.10, virtual environment False. No local project environment was active. |
| `python -m pip --version` | pip 25.0.1 for Python 3.12 |
| `python -m pip check` | `No broken requirements found.` This checks already installed packages only. |
| `python -m streamlit --version` | `Streamlit, version 1.64.0` |
| Package metadata and direct import check | NumPy 2.5.3, pandas 3.0.5, Plotly 7.1.0, scikit-learn 1.9.1 and Streamlit 1.64.0 imported successfully. Importing IsolationForest also succeeded. No model was fitted or evaluated. |
| `python -m pytest --version` | `No module named pytest` in default Python 3.12. The separate older `Downloads\waterguard\.venv` reported pytest 8.3.4. |
| `docker --version` and `docker context show` | Docker CLI 29.10.1, build c48360f, context `desktop-linux`. Installed Docker Desktop version 4.102.0. |
| `docker info` with format filtering | Failed to connect to `dockerDesktopLinuxEngine`. Windows reported that the specified pipe could not be found. No build or run was attempted. |

These versions are observations only. No package pins were selected.

### M0 documentation checks

PowerShell assertions passed for the expected nine-file inventory, Markdown formatting checks and 35 local link references. The numbered tables contain FR01–FR11, NFR01–NFR08 and AC01–AC18 in order. The plan contains seven milestones with 20 hours total and 19 hours after M0. The progress report includes all requested sections. These checks verify documentation structure only.

## M1 · 16 December 2026

### Environment and tests

Used the approved inventory and a new local `.venv` with Python 3.12.10, pip 25.0.1 and pytest 9.2.0. The isolated interpreter needs access to its installed base Python. The restricted shell could not reach it, so verification ran in the local user environment.

| Command in PowerShell from C:\WaterGuard | Observed result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pip check` | `No broken requirements found.` |
| `.\.venv\Scripts\python.exe -m pytest -q` | `56 passed in 0.12s` |
| `.\.venv\Scripts\pytest.exe -q` | `56 passed in 0.07s` |
| `.\.venv\Scripts\python.exe demo.py` | Printed four simulated batches and the daily crossing shown below. |

Both test commands ran the same 56 cases. The first module invocation passed 54 cases. A separate check found two import errors with the standalone launcher and an unexpected `OverflowError` for an oversized integer. Adding the project root in `pytest.ini`, checking numeric range before conversion and adding two regression cases resolved these issues. No failures or skips remained.

### Reproducible console output

Seed 42, simulated 1 January 2026 at 07:00, two minutes per batch. All flow columns are L/min. Pressure is in bar. These are scenario inputs and resulting measurements. No detection model or alert rules ran.

| Scenario | A101 | A102 | A103 | A104 | A105 | Supply | Recorded | Gap | Pressure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal | 0.00 | 2.33 | 0.00 | 0.00 | 0.00 | 2.45 | 2.33 | 0.12 | 2.75 |
| Leakage | 0.00 | 2.33 | 0.00 | 0.00 | 0.00 | 9.90 | 2.33 | 7.57 | 1.25 |
| Suspected theft | 0.00 | 2.33 | 0.00 | 0.00 | 0.00 | 9.90 | 2.33 | 7.57 | 2.75 |
| Overuse | 0.00 | 2.33 | 19.57 | 0.00 | 0.00 | 21.78 | 21.90 | −0.12 | 2.95 |

A separate run from the same starting conditions reached **501.34 L for A103 at 07:28** after 14 overuse batches. The small negative gap in the first overuse batch falls within the simulated meter variation.

### Additional verification

- [Simulator tests](../tests/test_simulator.py) verified one shared interval, five named flat readings, supply, pressure, seeded reproducibility, four distinguishable conditions, a full normal day and a single high-use flat.
- [Processing tests](../tests/test_processing.py) verified the worked example of 30 L/min supply, 25 L/min recorded and 10 L unaccounted over two minutes. Tests covered zero flow, signed gaps, fractional time, midnight and year rollover, and invalid input rejection followed by a successful retry.
- A separate inline Python check ran 720 two-minute batches from midnight for each scenario at each seed 0, 1, 42, 123 and 2026. All **14,400 batches** met the scenario pressure and gap conditions. Independent sums agreed with the cumulative litres and each new day began at zero. Normal use ranged from 207.32 to 375.78 L per flat across these five days. A103 first exceeded 500 L at steps 14, 14, 14, 15 and 15 respectively in the overuse runs. These observations apply to synthetic inputs only.

## M2 · 16 December 2026

**Main finding.** The hybrid detector flagged 354 of 384 injected abnormal intervals. The rules alone flagged 260. Adding the forest caught 94 more abnormal intervals and flagged 10 normal intervals. All 10 false positives were general advisories. The results describe this simulator and test schedule only.

### Data and method

| Setting | Verified setup |
| --- | --- |
| Environment | Windows, Python 3.12.10, NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, pytest 9.2.0 in the local virtual environment |
| [Training data](../data/training/normal.csv) | 5,040 normal batches, 1–7 January 2026 on the simulated clock, seed 101 |
| Model | Isolation Forest, 100 trees, seed 303, contamination 0.01 |
| Ordered inputs | Main L/min, recorded L/min, signed imbalance L/min, pressure in bar |
| [Test data and predictions](../data/testing/evaluation.csv) | 1,152 unseen batches, 8–15 January on the simulated clock, seed 202 |
| Test design | Eight independent runs of 144 two-minute batches. Start hours were 00, 06, 12 and 18, twice each. Each run started with zero accumulated volume. |

Each run included 72 normal intervals, 12 leakage intervals, 12 normal intervals, 12 unexplained-loss intervals, 12 normal intervals and 24 overuse intervals. Totals and rule history carried across scenario changes within a run. The test labels were joined after prediction. No test labels, dates, scenario names or flat IDs entered the forest.

The evaluation treats every injected interval as positive from the onset, before the limit or persistence requirement is met. A positive prediction means any active alert for the rules or hybrid detector, or a prediction of −1 for the forest. This measures unusual-interval detection. It does not measure whether the detector named the correct cause. A continuing event can cover several intervals while creating only one new alert.

### Interval metrics

| Method | Precision | Recall | F1 | False-positive rate |
| --- | ---: | ---: | ---: | ---: |
| Isolation Forest | 95.78% | 59.11% | 73.11% | 1.30% |
| Independent rules | 100.00% | 67.71% | 80.75% | 0.00% |
| Hybrid | 97.25% | 92.19% | 94.65% | 1.30% |

Precision asks how many flagged intervals were abnormal. Recall asks how many abnormal intervals were flagged. F1 combines precision and recall using their harmonic mean. The false-positive rate is the share of normal intervals flagged.

### Confusion matrices

Each row below gives one matrix in the order TN, FP, FN, TP. The first two counts cover the 768 normal intervals. The last two cover the 384 injected abnormal intervals.

| Method | True negatives | False positives | False negatives | True positives |
| --- | ---: | ---: | ---: | ---: |
| Isolation Forest | 758 | 10 | 157 | 227 |
| Independent rules | 768 | 0 | 124 | 260 |
| Hybrid | 758 | 10 | 30 | 354 |

### Flagged intervals by scenario

| Injected scenario | Total | Forest | Rules | Hybrid |
| --- | ---: | ---: | ---: | ---: |
| Normal use | 768 | 10 | 0 | 10 |
| Leakage | 96 | 31 | 80 | 82 |
| Suspected theft simulation | 96 | 4 | 80 | 80 |
| Overuse | 192 | 192 | 100 | 192 |

- All 30 hybrid misses occurred in the first two intervals of loss events. The model alone missed 92 of 96 unexplained-loss intervals. An ordinary model prediction must never cancel a persistent imbalance.
- In all eight runs, the third consecutive positive gap above tolerance produced the appropriate specific loss alert. The measured gap covered six simulated minutes by then. The hybrid detector emitted eight suspected-leakage events and eight suspicious-loss events.
- A103 crossed 500 L between overuse steps 11 and 14, depending on its earlier usage. All eight runs emitted one specific overuse warning. The forest flagged the earlier high-flow intervals as unusual before the daily threshold was crossed.
- There were 20 new general anomaly events in addition to the 24 specific events. Changing evidence updated active alerts without duplicating continuing events.

### Example evidence from the first test run

| Simulated observation on 8 January | Alert | Evidence |
| --- | --- | --- |
| 02:30 | High · Suspected leakage | 7.79 L/min gap, third reading above tolerance, pressure 1.42 bar |
| 03:18 | Warning · Suspicious water loss | 6.17 L/min gap, third reading above tolerance, pressure 2.73 bar |
| 04:02 | Advisory · General anomaly | Decision score −0.0624, gap 0.10 L/min, pressure 3.18 bar |
| 04:28 | Warning · Overuse | A103 reached 504.42 L, exceeding the 500 L limit by 4.42 L |

### Verification and limitations

- After installing dependencies, the original 56 tests passed. The expanded suite reported `84 passed in 6.85s` on the final run with zero failures or skips. [Model tests](../tests/test_model.py) cover feature selection, reuse, predictions, repeatability, metric arithmetic and exports. [Detector tests](../tests/test_detector.py) cover independent rules, simultaneous alerts, boundary conditions, deduplication and end-to-end scenarios.
- Rerunning `evaluate.py` reproduced both CSVs. A separate Python standard-library check read the CSV rows, verified unique and disjoint times, reconstructed recorded flow and balance, and independently recomputed the three confusion matrices and metric values.
- Repeated patterns are possible because both splits use the same simulator, including idle readings. The test schedule deliberately includes frequent abnormalities and fixed scenario lengths. Real sensors, natural event frequencies, real-world effectiveness, dashboard performance and deployment remain untested.

## M3 · 16 December 2026

### Local results

| Check | Result |
| --- | --- |
| Installation | Streamlit 1.64.0 and Plotly 7.1.0 in the Python 3.12.10 virtual environment. `pip check` returned `No broken requirements found.` |
| Existing suite after installation | 84 passed in 3.44 seconds |
| `.\.venv\Scripts\python.exe -m pytest tests/test_dashboard.py -q` | 9 passed in 3.86 seconds |
| `.\.venv\Scripts\python.exe -m pytest -q` | 93 passed in 6.52 seconds, zero failed or skipped |
| Local service | The server listened on 127.0.0.1 port 8501. Its health endpoint returned `ok`. |
| Input integrity | SHA-256 checks for both M2 CSV files matched the values recorded at the end of M2. |

The [dashboard tests](../tests/test_dashboard.py) compared all four scenarios with the M2 recording, including card values, alert counts, pressure, the trend series and both bar series. They also checked navigation, the simulation notice, overuse totals, alert text, exclusion of future rows, playback controls and invalid measurement rejection.

### Browser review

Reviewed the local dashboard in the ChatGPT in-app browser on Windows at the default 1280 × 720 viewport, at the 1536 × 1024 reference size and at a narrow 390 × 844 viewport. The narrow check used a browser viewport override. No physical phone was tested.

| Observation | Evidence |
| --- | --- |
| Overview | At 07:18 the cards displayed 7.71 L/min supply, 7.60 L/min recorded, a 0.11 L/min gap and no active alerts. Pressure was 3.09 bar. |
| Loss scenarios | At 08:36 the 4.80 L/min gap with 1.21 bar pressure showed suspected leakage. At 09:20 pressure was 2.94 bar and the status requested investigation of suspicious loss. |
| Flat Monitoring and Alerts | Five flat rows were visible. The overuse example identified A103 and showed 612.04 L at the current time. The original warning recorded the earlier crossing at 500.44 L. |
| History | The latest row matched the displayed time. The sensor table included the five flows, pressure, supply, recorded flow, gap and detection status. |
| Controls | Automatic replay advanced from 07:18 to 07:22, held that time after Pause and returned to 07:18 on Reset. Manual scenario changes displayed the corresponding recorded conditions. |
| Visual corrections | The first browser review exposed filtered inline SVG icons and a clipped mode selector. CSS masks and scoped button styles resolved both. A narrow-screen recheck confirmed both selectors and all three controls fit in two rows. |

M3 used a fixed recording. It did not verify live simulator timing, ongoing inference, session isolation, history limits, session reset, downloads or real-world detection. Other browser engines, Docker and hosted access remain untested.

## M4 · 16 December 2026

### Local integration results

Used the existing Python 3.12.10 environment, Streamlit 1.64.0 and Plotly 7.1.0 on Windows. The dashboard ran on 127.0.0.1 port 8501. Its health endpoint returned `ok`.

| Command from the project root | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest tests/test_storage.py -q` | 11 passed in 3.83 seconds |
| `.\.venv\Scripts\python.exe -m pytest tests/test_dashboard.py -q` | 10 passed in 6.80 seconds including two retained M3 fixture checks |
| `.\.venv\Scripts\python.exe -m pytest -q` after the chart correction | **105 passed in 10.00 seconds**, zero failed or skipped |
| `Get-FileHash -Path data\*\*.csv` before and after M4 | Both SHA-256 hashes matched the original M2 files. |

The [session tests](../tests/test_storage.py) compared stored scores and predictions with a separate call to the fitted model. The automatic cycle reached suspected leakage on reading 8, suspicious water loss on reading 16 and A103 overuse on reading 35. Each continuing specific warning appeared once in history. From a fresh session, each manual loss case reached its specific warning on reading 3. Normal usage produced no alert in the first 15 seeded readings.

Repeated reruns at one deadline accepted one interval. A long delay produced no backlog. Independent runs had separate random streams and detectors. Injected invalid supply and a simulated model exception both paused the run with unchanged clock, readings, alert exports and previous detection. Retrying matched an uninterrupted seeded run. The [dashboard tests](../tests/test_dashboard.py) checked the visible error and retry, all four scenarios, both Plotly series and flat bars, selectors, navigation, controls and CSV availability.

The retention test used alternating synthetic model verdicts specifically to create enough events to evict old rows. After 510 simulated steps, readings and CSV output were capped at 500 rows and event history and its export at 100 rows. Cumulative volumes included evicted intervals. Daily use returned to zero at midnight.

### Browser and download checks

Checked the integrated app in the ChatGPT in-app browser on Windows at 1280 × 720. Times in the table are simulated.

| Check | Observed result |
| --- | --- |
| Start and isolation | Automatic mode began with 2.45 L/min supplied and 2.33 L/min recorded at 07:02. A second tab stayed ready at 07:00 while the first advanced. |
| Pause, evidence and history | At 07:16 the gap was 7.96 L/min, pressure 1.58 bar and streak three. The rule raised suspected leakage even with a typical model verdict. Pause held eight readings and two events through navigation and downloading. The first event was a model advisory at 07:12. |
| CSV | Both History buttons saved files. The first attempt to download alerts immediately after readings timed out. A separate retry succeeded. Both files matched the bytes produced by repeating eight automatic steps in a fresh session. The readings file had 1,997 bytes and the alerts file 669 bytes. |
| Reset | The clock returned to 07:00. Both counts were zero and downloads disabled. Automated checks also confirmed cleared detection, automatic index, seed and totals on restart. |
| Manual unexplained loss | At 07:06 the gap was 4.62 L/min and pressure 3.27 bar. The rule requested investigation of suspicious water loss despite a positive model score of 0.0127. |
| Flat and alert evidence | A103 first exceeded 500 L at 07:28 with 501.34 L. At 07:30 the flat table and current warning showed 533.80 L. The event still showed the first crossing. |
| Resume and switch | Changing from overuse to leakage and resuming added three readings on History. At 07:36 Overview counted two active warnings, suspected leakage and ongoing overuse. |
| First reading chart | Initially several ticks repeated the same minute. After correction the browser showed just the observed 07:02 tick, also checked by an automated assertion. |

These results describe synthetic data and the existing local environment. Clean installation, measured timing, other browsers, container execution and hosting remain unverified in M4.

## M5 · 16 December 2026

### Clean local installation and automated tests

Windows 11 Home Single Language 10.0.26300, 64-bit, 12 logical processors, about 15.7 GiB RAM. Tested the existing project and an isolated copy under `C:\WaterGuard\.m5-check`. SHA-256 comparisons matched all 26 code, test, configuration, asset and data files used for the clean run. The original M2 CSV hashes also matched after verification.

The fresh copy contained no virtual environment or bytecode caches. `py -3.12 -m venv .venv` created Python 3.12.10 with only pip installed. User and system packages were disabled. Installing `requirements-dev.txt` used cached wheels where available. Both Windows environments passed `python -m pip check`.

| Full test command | Environment | Result |
| --- | --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | Existing project | 105 passed in 35.05 s |
| `.\.venv\Scripts\python.exe -m pytest -q` | Clean project copy | 105 passed in 47.44 s |

Neither run had failures or skips. These are two runs of the same 105 tests. The clean server ran on 127.0.0.1 port 8502. Its root returned HTTP 200, the header image returned 1,503,869 bytes and the health response was `ok`.

### Browser refresh measurements

Used the ChatGPT in-app browser at 1280 × 720 on the same Windows machine. Manual mode, Normal usage, default seed, two-second refresh and two simulated minutes per batch. Each complete trial covered 07:02–07:22. No fixed sleeps were used. All times include browser automation and observation overhead.

1. Measured service readiness separately by polling the local health endpoint after launching. It responded after 3.717 s initially and 1.667 s after restart for the Windows process. Docker responded 1.611 s after the run command.
2. Measured page opening to the visible **System ready** label on servers with no previous browser session in that process. Windows after restart took **11.575 s**, Docker **10.844 s**. A second Docker tab took 3.066 s. Open the page early for a demonstration.
3. Used the browser controller's millisecond clock immediately before pressing Start and after detecting each rendered reading. Initial runs checked the new footer time and four visible numeric cards. The repeat checks required the displayed clock and the four card values to agree in one observation with the saved seeded sequence. Each interval is the difference between successive observations. This measures what the browser showed, including rendering and observation delays. The five-second criterion applies to reading updates.

| Trial | Start to first reading | Follow-up intervals | Mean | Slowest |
| --- | ---: | ---: | ---: | ---: |
| Windows with the model cached | 0.756 s | 10 | 2.011 s | 2.219 s |
| Docker first Start | 0.737 s | 10 | 1.989 s | 2.665 s |
| Windows after server restart, matched clock and cards | 1.192 s | 10 | 1.951 s | 3.400 s |
| Docker after Reset, matched clock and cards | 0.480 s | 10 | 1.994 s | 2.166 s |

**AC18 passed under these local demo conditions.** All 40 intervals in the four complete checks stayed below five seconds. No assertion is made about other machines, load levels, initial page load or hosting.

Two additional trials had observation limitations. On the first Windows run the 07:02 footer was still displayed when the cards had advanced to the 07:04 values. The 11 history rows were correct. On another Docker run, nine intervals were matched, including one at 4.689 s. The next browser observation had advanced to 07:28, so the time for 07:22 could not be established. History contained 07:22, 07:24 and 07:26. Those stored rows establish continuity only. Both checks were repeated. Pause to inspect one settled reading.

#### Raw browser measurements in milliseconds

| Trial | Start to first observation | Subsequent observation intervals, in order |
| --- | ---: | --- |
| Windows first observation | 3568 | 363, 3465, 1618, 2078, 1929, 2040, 1897, 2131, 1961, 2022 |
| Windows cached | 756 | 2030, 1969, 2031, 2041, 2060, 2219, 1726, 1918, 2126, 1988 |
| Docker first Start | 737 | 2665, 1321, 1869, 2095, 1924, 2030, 1924, 2014, 2055, 1988 |
| Windows after restart | 1192 | 2357, 3400, 395, 1513, 1855, 1916, 1968, 1967, 2135, 2000 |
| Docker interrupted observation | 409 | 4689, 1363, 2114, 1908, 2146, 1828, 1950, 2031, 2003 |
| Docker after Reset | 480 | 1920, 1969, 2045, 1962, 2166, 1902, 1913, 2007, 2158, 1897 |

### Local Docker verification

The initial Docker Desktop status reported a stopped engine. After `docker desktop start --timeout 120`, the local desktop-linux engine reported 29.10.1 on Linux x86_64. The [Dockerfile](../Dockerfile) built successfully. The base was `python:3.12-slim-bookworm` at `sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64`. The tested local image `waterguard:m5` had ID `sha256:c8733eaf43161ca563672638c14eac01112e3baeb869372ac38f145e6921c082`.

| Check | Observed result |
| --- | --- |
| Container | `waterguard-m5`, Linux amd64, running healthy, zero restarts and zero consecutive health failures. Only 127.0.0.1 port 8503 mapped to container port 8501. |
| Runtime | UID 10001, Python 3.12.16. NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, Streamlit 1.64.0 and Plotly 7.1.0 matched Windows. `pip check` passed during build and in the container. Pip's build-time root warning did not apply to the running app. |
| File integrity | All 13 files in `/app` matched the allowed source files by SHA-256. No evaluation data, preview helper, tests, virtual environment or secrets file was included. |
| Service | HTTP 200 at the root, `ok` at the health endpoint and 1,503,869 bytes for the header image. The browser rendered both charts and all four views. |
| In-container Python check | A full automatic cycle produced 37 readings, six event records and the expected three specific warnings by 08:14. Repeated ticks at the same time were rejected. Pause held. Both CSV outputs parsed successfully. |

### Manual dashboard checks

- In the clean installation, the first normal reading was 2.45 L/min supplied, 2.33 L/min recorded and zero active alerts. After Reset, both manual loss scenarios had a 4.62 L/min gap on the third reading. Pressure of 1.77 bar supported suspected leakage. At 3.27 bar the app requested investigation of unexplained loss. In Overuse, A103 crossed the 500 L daily limit at 501.34 L at 07:28. History showed 14 readings, two events and enabled exports.
- In the Docker browser, Automatic mode showed normal use, suspected leakage at 07:16 (7.96 L/min gap, 1.58 bar), suspicious water loss at 07:32 (4.61 L/min gap, 3.16 bar) and A103 overuse at 08:10 (533.54 L). At 08:12 Pause held 36 readings and six events. Flat Monitoring and Alerts showed 566.28 L current use and the original 533.54 L crossing. A second Docker session started empty at 07:00 without changing the first session.
- M5 checked enabled browser export controls and parsed the in-container CSVs. Browser download byte comparisons were performed in M4. Other browser engines, external hosting and concurrent load benchmarks were outside these checks.

## M5 security follow-up · 16–17 December 2026

The original M5 timings and package checks above apply to the Bookworm build. The [security review](SECURITY_REVIEW.md) records the two image IDs, [Scout findings](SCOUT_FINDINGS.csv) and package changes. The security follow-up kept the original acceptance scope.

| Check | Result |
| --- | --- |
| Windows, isolated Python 3.12.10 with updated requirements | Dependency check passed. All 105 tests passed in 51.87 s. |
| Final Linux image, Python 3.12.16 | Build-time dependency check passed. All 105 tests passed in 11.51 s on 16 December and 21.00 s on 17 December. Network disabled for both test runs. |
| Automatic simulation and CSV parsing | 37 readings and six events. Three general advisories, suspected leakage, suspicious water loss and overuse for A103. Paused and duplicate ticks produced no new reading. |
| Patched browser session | Checked all four views, live scenario changes, alert evidence, pause, daily totals and both export controls. A103 crossed 500 L at 533.54 L and the paused overview showed 609.12 L at 08:24. |
| Docker Scout | 176 to 36 findings, zero critical and one high remaining. No new IDs. The Fixable filter returned no results. |
| Restart check on 17 December | Same patched image, healthy on 127.0.0.1 port 8505. All 13 application hashes, 40 Python distribution versions and 61 Debian source package versions matched the scan inventory. |

No new performance benchmark, browser file-byte comparison, load test or hosted verification was performed in this follow-up. See M4 for browser download comparisons and the original M5 section for local timing observations.

## M6 · 17 December 2026

The patched Windows verification environment passed `pip check` and 105 tests in 37.96 s. The patched image passed 105 tests in 29.26 s. All 13 original runtime files, 40 Python distributions and 61 Debian source versions matched the security snapshot before editing the shared listener setting.

After moving the local address flag into the native command, a clean export of the staged source passed all 105 tests on Linux in 9.71 s and Windows in 12.17 s. A temporary server using that export returned health `ok` after 1.798 s, HTTP 200 and the exact 1,503,869-byte reference PNG. Its Streamlit WebSocket opened. This measured local server readiness, separate from browser rendering and hosted performance. The temporary server was stopped.

The offline evaluation reproduced both existing synthetic CSVs. The hybrid result had 354 true positives, 758 true negatives, 10 false positives and 30 false negatives. See the [M6 report](FINAL_VERIFICATION.md) for deployment checks.

The hosted replay covered normal usage, leakage, suspicious water loss and A103 overuse. The initial landing page returned the hosting shell. A separate service check verified health, PNG content, live Streamlit responses and both CSVs from a fresh anonymous connection. Another session started empty and reset without altering the first. The final replay had 37 readings and six events. Linux CSV bytes matched exactly. Windows matched after CRLF conversion.

## Acceptance register

All 18 criteria have evidence under the stated conditions. For AC02 the standard demo (seed 42, 07:00–07:30) produced no alerts in 15 normal readings. The wider M2 benchmark still produced 10 general advisories on normal intervals.

| ID | Expected evidence | Status |
| --- | --- | --- |
| AC01 | One main meter and five valid flat readings per synchronized batch | Passed |
| AC02 | Standard normal inputs generate no abnormality alert | Passed |
| AC03 | Persistent loss with low pressure generates suspected leakage | Passed |
| AC04 | Persistent unexplained loss prompts investigation | Passed |
| AC05 | Overuse identifies the flat and exceeded daily limit | Passed |
| AC06 | Known flow balances and interval volume calculations match expected values | Passed |
| AC07 | Alerts include meaningful evidence and explanations | Passed |
| AC08 | Fitted Isolation Forest performs inference on unseen readings | Passed |
| AC09 | Dashboard charts correspond to generated readings | Passed |
| AC10 | Recent readings and alerts remain accessible within the history limits | Passed |
| AC11 | Pause stops automatic updates | Passed |
| AC12 | Reset clears intended state and counters | Passed |
| AC13 | Invalid batches are handled without corrupting state | Passed |
| AC14 | Docker container starts and serves the application | Passed |
| AC15 | [Hosted app](https://waterguard-sangami.streamlit.app/) is accessible without owner sign-in | Passed |
| AC16 | README steps reproduce a working local run | Passed |
| AC17 | All application views identify simulated data | Passed |
| AC18 | Readings appear within five seconds in measured demo conditions | Passed |

### Interpreting hosted evidence

AC15 is based on anonymous HTTPS access, a working secure WebSocket session with Water Guard content and the owner's screenshot of the deployed dashboard. AC18 retains the local browser measurement. The [hosted checks](FINAL_VERIFICATION.md) distinguish response timings from browser rendering.
