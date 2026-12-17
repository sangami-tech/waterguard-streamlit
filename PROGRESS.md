# Water Guard progress

## MILESTONE: M6 — Cloud deployment and final verification

**STATUS: Completed** · 17 December 2026

### OBJECTIVE

Publish the tested source to a separate GitHub repository, use free Streamlit Community Cloud hosting and verify the live app.

### COMPLETED ACTIVITIES

The owner launched [Water Guard](https://waterguard-sangami.streamlit.app/) on free Streamlit Community Cloud. Fresh anonymous sessions verified HTTPS, the server health response, matching artwork, secure WebSocket communication, all four scenarios, four views, pause, reset, isolation and both CSV downloads. The owner supplied the browser screenshot. The hosted runtime reported Streamlit 1.68.0 and Python 3.12.16 on Linux.

Confirmed the patched image and dependencies, reproduced both synthetic datasets, ran the Windows and Linux tests, created the approved public repository and checked a clean export of the staged source. Verified local startup, static artwork and a WebSocket connection. Published [8e6e6ab](https://github.com/sangami-tech/waterguard-streamlit/commit/8e6e6ab37b484643066bb82751fe4eb9ca27b7a9) to main. Checked all 42 public paths and blob IDs without authentication. See [final verification](docs/FINAL_VERIFICATION.md).

### FILES CREATED

[Final verification](docs/FINAL_VERIFICATION.md) and [Git attributes](.gitattributes). Local Git metadata and an ignored verification copy under `.m5-check` are outside the published files.

### FILES MODIFIED

[Git exclusions](.gitignore), [Streamlit configuration](.streamlit/config.toml), [README](README.md), [progress](PROGRESS.md), [plan](docs/DEVELOPMENT_PLAN.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [deployment](docs/DEPLOYMENT.md) and [test report](docs/TEST_REPORT.md).

### IMPLEMENTATION DECISIONS

Use [the dedicated public repository](https://github.com/sangami-tech/waterguard-streamlit) on `main`. Keep runtime requirements and application logic unchanged. Explicitly bind the documented local command to loopback and leave hosted network configuration to the platform. No paid services or application secrets.

### COMMANDS EXECUTED

```powershell
git init --initial-branch=main
git remote add origin https://github.com/sangami-tech/waterguard-streamlit.git
git ls-remote origin
.\.m5-check\.venv\Scripts\python.exe -m pip check
.\.m5-check\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.m5-check\.venv\Scripts\python.exe evaluate.py
git checkout-index --all --prefix=.m5-check/m6-source/
git diff --cached --check
git push --set-upstream origin main
git ls-remote origin refs/heads/main
git ls-tree -r HEAD --format='%(objectname) %(path)'
git diff --check
```

Used explicit paths for staging. Also ran `python -m pytest -q -p no:cacheprovider` against the exported files in both patched environments. Linux used a read-only source mount, separate test libraries and disabled networking. A temporary container ran `python -m streamlit run app.py` on a host loopback port for HTTP, WebSocket and asset checks.

Hosted checks used PowerShell `Invoke-WebRequest` and a Python test client in the isolated verification environment. The public landing page and the Streamlit service use different paths. The service health endpoint under `/~/+/_stcore/health` returned `ok`. The client used the Streamlit protocol to request 37 consecutive updates, start a second independent session and retrieve the download URLs returned by the application. Compared both downloaded files by SHA-256 against independent Windows and Linux replays.

### TEST RESULTS

All four suite runs passed 105 tests each. The exported source passed in 9.71 seconds on Linux and 12.17 seconds on Windows. Both offline CSVs matched. HTTP, health, image hash and local WebSocket checks passed. The hosted replay included 37 readings and six events, with expected leakage, suspicious water loss and overuse evidence. Both downloads matched the independent replays after normalizing Windows line endings. See the [timings and checksums](docs/FINAL_VERIFICATION.md).

### ACCEPTANCE CRITERIA

18 Passed under the [documented conditions](docs/TEST_REPORT.md). AC15 passed using the public URL and live application responses. AC18 uses the measured local browser conditions. Hosted response timings are reported separately.

### KNOWN ISSUES AND BLOCKERS

The original environment inventory file remains unavailable. Actual runtime versions were checked directly. The local Docker review records 36 remaining Debian findings, including one high. Hosting uses a separate managed environment. Browser automation was unavailable, so hosted browser paint, visible update intervals and cold startup remain unmeasured. No load test was performed.

### REMAINING WORK

No implementation milestones remain. Review the public demo and the final report. Recheck dependencies and repeat the security scan on future builds.

### NEXT PROPOSED MILESTONE

None. M6 is the final approved milestone.

### USER APPROVAL REQUIRED

The owner approved the new repository, source push and free public deployment. Please review the completed M6 evidence. Further changes or publication require the owner's authorization.

## MILESTONE: M5 — Local Docker security follow-up

**STATUS: Completed** · 16–17 December 2026 · **M6: Awaiting Approval**

### OBJECTIVE

Investigate the 176 reported Scout findings, apply compatible fixes and verify local behavior without changing the approved architecture.

### COMPLETED ACTIVITIES

Compared installed Python and Debian versions, release metadata and Scout findings. Built a candidate and the final patched image. Checked both simulation and browser behavior. Reconfirmed the image IDs, runtime inventories, local health and all 105 tests after restarting Docker Desktop on 17 December. See the [security review](docs/SECURITY_REVIEW.md).

### FILES CREATED

[Security review](docs/SECURITY_REVIEW.md) and [Scout findings CSV](docs/SCOUT_FINDINGS.csv). The ignored `.m5-check/security` directory holds local verification data and test libraries. The final local tag is `waterguard:m5-patched`. The intermediate tag is `waterguard:m5-security`.

### FILES MODIFIED

[Dockerfile](Dockerfile), [requirements](requirements.txt), [README](README.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [local deployment](docs/DEPLOYMENT.md), [test report](docs/TEST_REPORT.md) and [progress](PROGRESS.md). Application code, tests, synthetic samples and model settings are unchanged.

### IMPLEMENTATION DECISIONS

Use the official Python 3.12 slim Trixie base and Debian security updates. Pair Streamlit 1.68.0 with Pillow 13.0.0. Use pip 26.3.1 during the build, then remove the installer and bootstrap copy. Keep the original image and Windows environment available. Use the [patched local dashboard](http://127.0.0.1:8505) for review. Port 8503 is the original and 8504 is the intermediate container.

### COMMANDS EXECUTED

The main PowerShell commands below were run from the project root. The first build refreshed the base and the final build reused the updated Debian layer. The pytest run mounted only the test support files and libraries read-only, with container networking disabled.

```powershell
$py='C:\WaterGuard\.m5-check\.venv\Scripts\python.exe'
& $py -m pip install --disable-pip-version-check --progress-bar off --only-binary=:all: --upgrade pip==26.3.1
& $py -m pip install --disable-pip-version-check --progress-bar off --only-binary=:all: -r requirements-dev.txt
& $py -m pip check
& $py -m pytest -q
docker build --pull --progress=plain -t waterguard:m5-security .
docker build --progress=plain -t waterguard:m5-patched .
docker run --detach --name waterguard-m5-patched --publish 127.0.0.1:8505:8501 waterguard:m5-patched
docker run --rm --user 0 waterguard:m5-patched sh -ec 'apt-get update --error-on=any -qq && apt-get -s upgrade | tail -5 && apt-cache policy perl-base tar openssl'
docker stop waterguard-m5-security

# Checks on 17 December
docker desktop start --timeout 120
docker image inspect waterguard:m5 waterguard:m5-patched --format '{{.Id}} {{.Os}}/{{.Architecture}}'
docker start waterguard-m5-patched
docker run --rm --network none `
    --mount "type=bind,source=C:\WaterGuard\tests,target=/app/tests,readonly" `
    --mount "type=bind,source=C:\WaterGuard\pytest.ini,target=/app/pytest.ini,readonly" `
    --mount "type=bind,source=C:\WaterGuard\data,target=/app/data,readonly" `
    --mount "type=bind,source=C:\WaterGuard\evaluate.py,target=/app/evaluate.py,readonly" `
    --mount "type=bind,source=C:\WaterGuard\demo.py,target=/app/demo.py,readonly" `
    --mount "type=bind,source=C:\WaterGuard\modules\preview.py,target=/app/modules/preview.py,readonly" `
    --mount "type=bind,source=C:\WaterGuard\requirements-dev.txt,target=/app/requirements-dev.txt,readonly" `
    --mount "type=bind,source=C:\WaterGuard\.m5-check\security\pytest-libs,target=/testlibs,readonly" `
    -e PYTHONPATH=/testlibs waterguard:m5-patched python -m pytest -q -p no:cacheprovider
docker inspect --format '{{.State.Status}} {{.State.Health.Status}} {{.RestartCount}} {{json .NetworkSettings.Ports}}' waterguard-m5-patched
(Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8505/_stcore/health' -TimeoutSec 5).Content
```

Also checked installed versions with Python package metadata and dpkg-query, compared release-specific PyPI records, verified application file hashes and exercised the detection pipeline and CSVs inside the container. The local Scout comparison used Docker Desktop's unfiltered view for both images.

### TEST RESULTS

- **Passed** — 105 tests on Windows and 105 in the final Linux image. All 105 passed again on 17 December. Zero failed or skipped. The container returned HTTP 200 and healthy status. All 13 application files matched their source hashes.
- **Passed** — All four views and the automatic sequence worked. A complete simulation cycle produced 37 readings and six events. See the [test report](docs/TEST_REPORT.md) for checks and limitations.
- **Not executed** — No new timing study, hosted demo, other browser engines or load tests. An optional secondary scanner database download could not complete due to disk space. No secondary scanner results are included.

### ACCEPTANCE CRITERIA

Scout fell from 176 to 36 unique findings, critical from five to zero and high from 50 to one. No original Python findings remained. All 36 open findings are listed in the [CSV](docs/SCOUT_FINDINGS.csv). Product acceptance remains **17 Passed and 1 Not Tested**. AC15 requires separate hosting approval.

### KNOWN ISSUES AND BLOCKERS

Scout offered no upgrade for the 36 remaining Debian findings at scan time. The affected Perl module for the high finding was absent. Recheck after distribution updates. Docker Desktop required startup on 17 December. The older containers were also observed running after startup. The original Windows `.venv` still contains the previous libraries. Use the patched Docker instance for review. No `ENVIRONMENT.md` or Git repository was present in this workspace. Version checks used the installed environments and published metadata.

### REMAINING WORK

Review the residual risk and rescan after relevant updates. The original M6 estimate remains two hours plus any setup or troubleshooting. No hosted URL has been tested.

### NEXT PROPOSED MILESTONE

M6 — Hosting and handoff. Awaiting Approval.

### USER APPROVAL REQUIRED

Please review the M5 security follow-up. M6, pushing and publishing remain subject to separate explicit approval.

## MILESTONE: M5 — Clean installation, performance and Docker

**STATUS: Completed** · 16 December 2026 · **M6: Awaiting Approval**

### OBJECTIVE

Verify a clean Windows installation, run all tests, measure visible dashboard updates and build and exercise a local Docker image.

### COMPLETED ACTIVITIES

- Created an independent project copy and Python 3.12 virtual environment. Compared SHA-256 hashes for 26 files used by the clean run. Ran all 105 tests in both environments.
- Started the installed Docker Desktop Linux engine, built the image and ran the [local container](http://127.0.0.1:8503). Verified its health, account, installed packages, 13 application files and a full automatic simulation cycle inside the container.
- Used the in-app browser to exercise all four scenarios, navigation, alerts, pause, reset, session independence and export availability. Measured successive visible updates and repeated observations that crossed a screen refresh. The [test report](docs/TEST_REPORT.md) includes the raw timings.

### FILES CREATED

[Dockerfile](Dockerfile) and [.dockerignore](.dockerignore). The ignored local folder `.m5-check` contains the isolated verification copy and environment. The local Docker image is `waterguard:m5` and the container is `waterguard-m5`.

### FILES MODIFIED

[Git exclusions](.gitignore), [README](README.md), [progress](PROGRESS.md), [architecture](docs/ARCHITECTURE.md), [plan](docs/DEVELOPMENT_PLAN.md), [decisions](docs/DECISIONS.md), [deployment notes](docs/DEPLOYMENT.md) and [test report](docs/TEST_REPORT.md). Application code, package requirements, tests and M2 CSVs are unchanged.

### IMPLEMENTATION DECISIONS

Keep the existing project on 8501. Run the temporary clean server on 8502 and bind Docker only to 127.0.0.1 port 8503. Package only the live runtime. Use a non-root account and an HTTP health check. Measure page startup separately from reading updates.

### COMMANDS EXECUTED

PowerShell checks included Git status, Docker context and engine status, local port ownership, file inventories and hashes. Copied the source, configuration, artwork, tests and synthetic datasets into the empty verification directory. The main commands follow.

```powershell
Set-Location C:\WaterGuard\.m5-check
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt --disable-pip-version-check --progress-bar off
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port=8502

Set-Location C:\WaterGuard
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
docker desktop status
docker desktop start --timeout 120
docker info --format '{{.ServerVersion}} {{.OSType}} {{.Architecture}}'
docker build --progress=plain -t waterguard:m5 .
docker run --detach --name waterguard-m5 --publish 127.0.0.1:8503:8501 waterguard:m5
docker port waterguard-m5
docker exec waterguard-m5 python -m pip check
docker inspect --format '{{.State.Status}} {{.State.Health.Status}} {{.RestartCount}}' waterguard-m5
Invoke-WebRequest -Uri 'http://127.0.0.1:8503/_stcore/health' -UseBasicParsing
```

Also ran in-container Python checks for the automatic cycle, CSV content, duplicate suppression, pause and file hashes. Restarted the temporary server for the cold check, then stopped only that server. Left the original dashboard and Docker container running for review.

### TEST RESULTS

- **Passed** — All 105 tests in the existing environment (35.05 s) and all 105 in the clean copy (47.44 s). Dependency checks passed. Docker was healthy with zero restarts. The four complete browser timing runs had 40 intervals below five seconds, with a maximum of 3.400 s.
- **Failed** — 0 automated tests. Docker initially reported a stopped engine. Starting it resolved the issue.
- **Skipped** — 0 automated tests.
- **Not executed** — Hosted access, other browser engines and load tests. The full pytest suite ran on Windows. The runtime image was verified separately through browser and in-container checks.

### ACCEPTANCE CRITERIA

AC14, AC16 and AC18 passed under the documented conditions. **17 Passed and 1 Not Tested**. AC15 requires a verified hosted URL.

### KNOWN ISSUES AND BLOCKERS

Opening a cold page took about 11 seconds to show System ready. For a demonstration, open the app in advance. Two supplemental runs had observation limitations during live rendering. The longest matched interval in the incomplete Docker run was 4.689 s. History showed no missing intervals. Pause for a settled view. No M5 blocker remains. The project folder is outside a Git repository.

### REMAINING WORK

Only M6 remains in the plan, estimated at two hours before any account setup or troubleshooting. Hosting availability and the destination repository remain unverified.

### NEXT PROPOSED MILESTONE

**M6 — Hosting and handoff**, subject to approval.

### USER APPROVAL REQUIRED

Stop for M5 review. M6 has not started. No repository was created, no push was made and nothing was published or deployed externally.

---

## MILESTONE: M4 — Live integration, alerts and history

**STATUS: Completed** · 16 December 2026 · **M5: Awaiting Approval**

### OBJECTIVE

Connect new simulated readings, validation, AI inference and alert rules to the approved dashboard. Keep histories separate per session and make both available as CSV.

### COMPLETED ACTIVITIES

- Replaced playback in the running app with a timed simulation. Integrated all four manual choices and a repeating automatic sequence. The M3 recording helper remains available for the earlier fixture tests.
- Connected current model scores, simultaneous warnings, daily flat totals, historical evidence and downloads to the four views. Added an empty state, safe retry and a correction for repeated time labels on the first reading.
- Exercised the controls, multiple browser sessions and downloads locally. Verified the downloaded files against a repeat of the same eight automatic steps.

### FILES CREATED

[Session storage and integration](modules/storage.py) and [session tests](tests/test_storage.py). The browser also saved two synthetic examples in the local Downloads folder, `waterguard-readings.csv` and `waterguard-alerts.csv`.

### FILES MODIFIED

[Entry point](app.py), [settings](config.py), [automatic sequence](modules/simulator.py), [dashboard views](modules/dashboard.py), [styles](modules/dashboard.css), [dashboard tests](tests/test_dashboard.py), [README](README.md), [progress](PROGRESS.md), [architecture](docs/ARCHITECTURE.md), [plan](docs/DEVELOPMENT_PLAN.md), [decisions](docs/DECISIONS.md) and [test report](docs/TEST_REPORT.md). The M2 CSVs and dependency files are unchanged.

### IMPLEMENTATION DECISIONS

Use one seeded run per Streamlit session with the read-only cached model. A two-second timer requests a two-minute simulated interval. Pause holds the last valid result. Switching scenarios preserves totals and streaks. Reset stops and clears the run while retaining the selected controls. The 37-step automatic cycle includes normal intervals between loss scenarios. Keep up to 500 readings and 100 event starts. [Decisions and rationale](docs/DECISIONS.md)

### COMMANDS EXECUTED

Inspected the project, checked Git status and ran the following from `C:\WaterGuard` in the existing virtual environment.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_storage.py -q
.\.venv\Scripts\python.exe -m pytest tests/test_dashboard.py -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --server.runOnSave=true
Get-NetTCPConnection -LocalPort 8501 -State Listen
Invoke-WebRequest -Uri 'http://127.0.0.1:8501/_stcore/health' -UseBasicParsing
.\.venv\Scripts\python.exe -m pytest -q
Get-FileHash -Path data\*\*.csv
```

Restarted the previous local preview process on the same loopback address. Also ran direct Python scenario and byte comparison checks, Streamlit AppTest, browser checks and PowerShell documentation checks.

### TEST RESULTS

- **Passed** — 11 storage tests and 10 dashboard tests in targeted runs. The final full suite passed all 105 cases in 10.00 seconds. The server returned `ok`. Both downloaded CSVs matched the repeated run byte for byte.
- **Failed** — 0 final tests. The browser timed out on the first alerts download. Retrying it separately succeeded.
- **Skipped** — 0.
- **Not executed** — Clean installation, formal display timing, other browser engines, Docker and cloud checks.

### ACCEPTANCE CRITERIA

AC10–AC12 passed. Live checks also confirmed AC09, AC13 and AC17. The [acceptance register](docs/TEST_REPORT.md) now has 14 Passed and four Not Tested (AC14, AC15, AC16 and AC18).

### KNOWN ISSUES AND BLOCKERS

No remaining M4 blocker. History is temporary. Download both CSVs before ending or resetting the session. Synthetic warnings cannot establish real-world accuracy or the cause of unexplained loss. The project folder has no Git repository. Docker connectivity was unavailable in M0 and has not been rechecked.

### REMAINING WORK

The plan allocates six hours to M5–M6. Actual availability and setup time remain unconfirmed.

### NEXT PROPOSED MILESTONE

**M5 — Testing and Docker packaging** (four planned hours). Verify a clean local setup, measure visible updates and test local container execution after approval.

### USER APPROVAL REQUIRED

Stop for M4 review. M5 requires explicit approval. No Docker, Git publishing or deployment work was started in M4.

---

## MILESTONE: M3 — Streamlit dashboard

**STATUS: Completed** · 16 December 2026 · **M4: Awaiting Approval**

### OBJECTIVE

Build the four Water Guard views using the existing dashboard design and demonstrate them locally with recorded synthetic data.

### COMPLETED ACTIVITIES

- Installed the approved Streamlit and Plotly packages in the project environment. Created Overview, Flat Monitoring, Alerts and History with shared navigation, playback controls and a simulated-data notice.
- Implemented summary cards, interactive flow and flat charts, health explanations, pressure, per-flat progress, event details and history tables. Preserved the M1 and M2 code and data.
- Checked the running dashboard in the browser and corrected icon rendering, selector clipping and narrow-width control wrapping. Added nine dashboard tests.

### FILES CREATED

- [Entry point](app.py), [dashboard views](modules/dashboard.py), [styles](modules/dashboard.css) and [recorded preview](modules/preview.py).
- [Local Streamlit settings](.streamlit/config.toml), [unchanged reference copy](static/dashboard-reference.png) for the header and [dashboard tests](tests/test_dashboard.py).

### FILES MODIFIED

[Runtime requirements](requirements.txt), [README](README.md), [progress](PROGRESS.md), [architecture](docs/ARCHITECTURE.md), [plan](docs/DEVELOPMENT_PLAN.md), [decisions](docs/DECISIONS.md) and [test report](docs/TEST_REPORT.md). Only the local virtual environment received the dashboard packages.

### IMPLEMENTATION DECISIONS

Use the recorded sixth M2 run to keep presentation work separate from live integration. Include 30-minute peaks behind current flat readings. The browser can play, pause and reset recorded clips. The original dashboard image remains unchanged. CSS uses its water artwork in the header. The dashboard is available locally on [127.0.0.1:8501](http://127.0.0.1:8501) while the server is running.

### COMMANDS EXECUTED

Reviewed the project and reference image, checked Git status, then ran the following commands from the workspace.

```powershell
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true
.\.venv\Scripts\python.exe -m pytest tests/test_dashboard.py -q
.\.venv\Scripts\python.exe -m pytest -q
Get-NetTCPConnection -LocalPort 8501 -State Listen
Invoke-WebRequest -Uri 'http://127.0.0.1:8501/_stcore/health' -UseBasicParsing
Get-FileHash -Path data\*\*.csv
```

Restarted the local preview with automatic reload during visual corrections. Also ran Streamlit AppTest checks and browser interactions. See [verification evidence](docs/TEST_REPORT.md).

### TEST RESULTS

- **Passed** — 93 tests in 6.52 seconds including nine new dashboard cases. The local health check returned `ok`. Browser checks covered all four pages and scenario choices.
- **Failed** — 0 final tests. Initial rendering issues were corrected and rechecked.
- **Skipped** — 0.
- **Not executed** — Live pipeline integration, bounded session storage, CSV downloads, full performance benchmarking, Docker and hosting checks.

### ACCEPTANCE CRITERIA

AC09 and AC17 passed for the recorded preview. Together with the earlier results, 11 criteria have supporting evidence and seven remain Not Tested. Replay controls cannot establish live AC10–AC12.

### KNOWN ISSUES AND BLOCKERS

The preview requires the existing M2 evaluation CSV and uses its recorded times and alerts. No M3 blocker remains. The workspace is still outside a Git repository. Docker connectivity and hosting require later verification.

### REMAINING WORK

M4–M6 have nine hours remaining in the original estimate. Actual availability is unknown.

### NEXT PROPOSED MILESTONE

**M4 — Integration** (about three hours). Connect live simulation, processing and inference to the dashboard, with per-session controls, bounded histories and CSV download.

### USER APPROVAL REQUIRED

Stop for M3 review. M4 has not started and requires explicit approval.

---

## MILESTONE: M2 — AI model and hybrid detection

**STATUS: Completed** · 16 December 2026 · Approved by the developer before M3

### OBJECTIVE

Train and evaluate a normal-use Isolation Forest, combine its output with independent evidence rules and verify explainable alerts on unseen synthetic readings.

### COMPLETED ACTIVITIES

- Installed the approved dependencies in the local virtual environment. Trained 100 trees on 5,040 normal batches and verified that repeated model requests reuse the same fitted object.
- Generated 1,152 separate test batches. Compared the forest, rules and hybrid detector on the same observations. Recomputed the results independently from the exported CSV.
- Tested all four scenarios, missing model support, strict thresholds, midnight rollover, concurrent warnings, duplicate prevention and recovery. Recorded the [full evaluation and limitations](docs/TEST_REPORT.md).

### FILES CREATED

- [Runtime dependencies](requirements.txt), [model](modules/model.py), [detector](modules/detector.py) and [evaluation command](evaluate.py).
- [Training CSV](data/training/normal.csv) and [test CSV with scores, predictions and alert examples](data/testing/evaluation.csv).
- [Model tests](tests/test_model.py) and [detector tests](tests/test_detector.py).

### FILES MODIFIED

[Configuration](config.py), [package description](modules/__init__.py), [development dependencies](requirements-dev.txt), [README](README.md), [progress](PROGRESS.md), [architecture](docs/ARCHITECTURE.md), [development plan](docs/DEVELOPMENT_PLAN.md), [decisions](docs/DECISIONS.md) and [test report](docs/TEST_REPORT.md). The approved local environment also gained the M2 packages.

### IMPLEMENTATION DECISIONS

Use separate seeds and dates for training and testing. Select only supply, recorded flow, signed imbalance and pressure. A persistent gap uses current pressure for classification. Each flat has an independent daily limit. A model-only outlier gets an advisory. Continuing conditions update their evidence and produce only one new event. Cache the model within the process and regenerate it from normal data on a fresh start.

### COMMANDS EXECUTED

Checked the folder, prior guidance and code with PowerShell and `git status --short --branch`. The main setup and verification commands were as follows.

```powershell
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest tests/test_model.py -q
.\.venv\Scripts\python.exe evaluate.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe demo.py
```

Additional inline Python checks verified cache reuse, the seeded normal sequence, CSV balances, separate dates, alert timing, event counts, confusion matrices and metric arithmetic.

### TEST RESULTS

- **Passed** — `84 passed in 6.85s` on the final run, including 56 prior tests. Dependency check reported `No broken requirements found.` Both console commands ran successfully.
- **Failed** — 0 tests. On the synthetic evaluation, the hybrid flagged 354 of 384 abnormal intervals and 10 of 768 normal ones. The 30 misses occurred during the first two readings of loss events. All 16 persistent loss events received the correct specific warning on the third reading.
- **Skipped** — 0.
- **Not executed** — Streamlit, browser, session storage, Docker and deployment checks belong to later milestones.

### ACCEPTANCE CRITERIA

AC02–AC05, AC07 and AC08 passed at the module level in M2. AC01, AC06 and AC13 remain verified. The other nine criteria are Not Tested. AC02 covers 15 normal demo readings without alerts. The broader evaluation includes false positives.

### KNOWN ISSUES AND BLOCKERS

No known blocker remains for M2. A general anomaly can be a false alarm. The forest alone missed 92 of 96 unexplained-loss intervals. Both datasets are simulated and share the same generator. These results cannot establish real-world accuracy or identify theft. Git initialization, Docker connectivity and hosting remain unresolved outside M2.

### REMAINING WORK

M3 through M6 have an estimated 13 hours remaining in the original plan. Actual time available is unknown.

### NEXT PROPOSED MILESTONE

**M3 — Streamlit dashboard** (about 4 hours). No M3 development has begun.

### USER APPROVAL REQUIRED

Stop for M2 review. Starting M3 and installing additional dashboard dependencies require explicit developer approval.

---

## MILESTONE: M1 — Virtual IoT simulation and data processing

**STATUS: Completed** · 16 December 2026 · Approved by the developer before M2

### OBJECTIVE

Generate and validate synchronized synthetic readings for five flats, calculate water balance and demonstrate cumulative daily consumption using the approved settings.

### COMPLETED ACTIVITIES

- Created an isolated Python environment and verified pytest. Implemented the simulator, processing functions, console demo and automated tests.
- Demonstrated four scenarios and verified signed imbalance, volume, daily rollover and recovery from invalid input. Compared results against independent sums for 14,400 additional batches.

### FILES CREATED

- [Configuration](config.py), [console demo](demo.py), [package](modules/__init__.py), [simulator](modules/simulator.py) and [processor](modules/processing.py).
- [Simulator tests](tests/test_simulator.py), [processing tests](tests/test_processing.py), [pytest settings](pytest.ini), [development requirements](requirements-dev.txt) and [.gitignore](.gitignore). The generated local `.venv` and caches are ignored.

### FILES MODIFIED

[README](README.md), [progress](PROGRESS.md), [architecture](docs/ARCHITECTURE.md), [development plan](docs/DEVELOPMENT_PLAN.md), [decisions](docs/DECISIONS.md) and [test report](docs/TEST_REPORT.md).

### IMPLEMENTATION DECISIONS

Use one timestamp for all seven sensors. Keep the scenario label out of the readings. Start the demo at 07:00 with seed 42 and make A103 the high-use flat. Simulate short bursts of ordinary use and a sustained draw for overuse. Use two simulated minutes per batch and preserve the previous totals on rejection. See [simulation assumptions](docs/DECISIONS.md).

### COMMANDS EXECUTED

Inspected the workspace and project documents with PowerShell and checked `git status --short --branch`. The main environment and verification commands were as follows.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check pytest
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest --version
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\pytest.exe -q
.\.venv\Scripts\python.exe demo.py
```

The requirements check found pytest already installed. An additional inline Python verification checked five seeds for each full-day scenario. [Results and sample readings](docs/TEST_REPORT.md)

### TEST RESULTS

- **Passed** — 56 tests with both launch methods, dependency check, four-scenario demo and additional multi-seed checks. A103 reached 501.34 L after 14 two-minute batches.
- **Failed** — 0 in the final runs. Resolved the standalone pytest import errors and extreme integer overflow discovered during review.
- **Skipped** — 0.
- **Not executed** — Alert rules, model training, dashboard, session integration, Docker and deployment belong to later milestones.

### ACCEPTANCE CRITERIA

AC01, AC06 and AC13 passed at the module level. The other 15 criteria are Not Tested for the full application.

### KNOWN ISSUES AND BLOCKERS

No known blocker remains for the M1 console demo. The workspace has no Git repository. The original ENVIRONMENT.md remains unavailable and the developer approved the verified inventory instead. The new environment contains the testing dependencies only. Docker connectivity and hosting remain later checks.

### REMAINING WORK

M2 through M6 have an estimated 17 hours remaining in the original plan. The actual time available is unknown.

### NEXT PROPOSED MILESTONE

**M2 — AI and hybrid detection** (about 4 hours). No M2 implementation has begun.

### USER APPROVAL REQUIRED

Stop for the developer's M1 review. M2 and any additional dependency installation require explicit approval.

---

## MILESTONE: M0 — Workspace inspection and initialization

**STATUS: Completed** · 16 December 2026 · Approved by the developer before M1

### OBJECTIVE

Understand the existing work, verify the local development tools, check the feasibility of free hosting and prepare the documentation for incremental development.

### COMPLETED ACTIVITIES

- Inspected the selected workspace, two related Git folders, the earlier GitHub repository and available project references. Reviewed the older simulator, detector, application and test examples for reuse.
- Checked Python interpreters, runtime imports, package consistency, pytest, Git, VS Code, Docker CLI and engine connectivity.
- Recorded project boundaries, design, milestone checks, acceptance criteria, hosting requirements and unresolved settings. No code was implemented.

### FILES CREATED

| File | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Persistent scope, development, testing, documentation and approval rules |
| [README.md](README.md) | Project introduction and local environment checks |
| [PROGRESS.md](PROGRESS.md) | Milestone handoff |
| [docs/PROJECT_SCOPE.md](docs/PROJECT_SCOPE.md) | Functional and quality requirements |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Data flow, units, module boundaries and dashboard behavior |
| [docs/DEVELOPMENT_PLAN.md](docs/DEVELOPMENT_PLAN.md) | File layout, estimates and milestone reviews |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Sources, assumptions and open questions |
| [docs/TEST_REPORT.md](docs/TEST_REPORT.md) | Environment results and acceptance register |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Hosting feasibility, permissions and verification plan |

### FILES MODIFIED

No pre-existing files were modified. No Git repository, branch, remote, commit, installation, deployment or public link was created.

### IMPLEMENTATION DECISIONS

Use the selected `C:\WaterGuard` folder for documentation pending confirmation of the implementation location. Preserve the older FastAPI project. Keep the planned modular Streamlit architecture and separate Docker checks. Defer dependency selection and executable configuration until the environment and assumptions are confirmed.

### COMMANDS EXECUTED

The following summarizes the commands and inspections. [Test report](docs/TEST_REPORT.md) records the actual results.

- Workspace and tools — `Get-Location`, `Get-ChildItem -Force`, targeted file searches, `Get-Content`, `Test-Path`, `Get-Command`, `code --version`.
- Git — `git --version`, `git status`, `git remote -v`, configuration presence checks, and location-specific `git -C` status, log, remote and tracked-file checks. Read-only GitHub lookups checked the previous repository and documentation.
- Python — `py -0p`, `python --version`, `python -m pip --version`, `python -m pip check`, `python -m pytest --version`, `python -m streamlit --version`, interpreter-specific package metadata and import checks.
- Docker — `docker --version`, `docker context show`, `docker info --format 'Server={{.ServerVersion}} OS={{.OSType}} Architecture={{.Architecture}}'`.
- Reference review — read Word document content, dashboard image and ZIP listing. Checked Streamlit's official hosting documentation.
- Documentation verification — ran PowerShell assertions with `Compare-Object`, `Get-Content`, `Test-Path` and `Measure-Object` to check files, links, register IDs, effort totals and report sections.

### TEST RESULTS

- **Passed** — Python 3.12 runtime imports and pip consistency checks. Git, VS Code, Streamlit and Docker CLI versions were readable. The documentation checks verified 9 Markdown files, 35 local links, 11 functional requirements, 8 quality requirements, 18 acceptance entries, milestone estimates and handoff sections.
- **Failed** — Git status and remote lookup in this folder, pytest lookup in default Python, and Docker Linux engine connectivity. These are readiness checks.
- **Skipped** — No tests were reported as skipped by a test runner.
- **Not executed** — Project pytest suite, scenario demonstrations, model evaluation, browser and performance tests, Docker build and run, and cloud deployment. The new project has no runnable code yet.

### ACCEPTANCE CRITERIA

AC01–AC18 are all **Not Tested**. The planning documents and tool checks alone cannot establish application behavior.

### KNOWN ISSUES AND BLOCKERS

The intended Git checkout and original ENVIRONMENT.md remain unresolved. No matching Streamlit sample was found. The inspected default Python lacks pytest. The separate older project has its own pytest installation. The Docker Linux engine needs rechecking before M5. The hosting account and destination remain unverified.

### REMAINING WORK

M1–M6 total approximately 19 planned hours. Actual available hours are unconfirmed. See the [development plan](docs/DEVELOPMENT_PLAN.md) for estimates and review points.

### NEXT PROPOSED MILESTONE

**M1 — Virtual IoT simulation and data processing** (about 2 hours). Demonstrate four scenarios, validation, water balance, daily volumes and automated tests. No model, dashboard, packaging or deployment during M1.

### USER APPROVAL REQUIRED

Review M0, confirm the folder, remaining time and [demonstration settings](docs/DECISIONS.md), and provide the environment record or authorize use of the observed inventory. Approve M1 explicitly before implementation. If no prepared environment is available, authorize the proposed local virtual environment and pytest installation separately.
