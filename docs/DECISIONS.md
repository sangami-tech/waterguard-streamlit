# Decision log

## Timing enhancement M5 and M6 · 18 December 2026

- Retain the M5-tested application and dependency pins. The owner verified the Docker dashboard manually and approved M5. Use the [handover](HANDOVER.md) for the current algorithms and the [test report](TEST_REPORT.md) for results.
- Prepare a source-only release snapshot from reviewed paths including the new clock, tests and guides. Keep local review artifacts under ignored `output/`. The archive is a transfer copy and creates no Git history.
- Keep the existing Streamlit site and repository. A push to the deployed branch may update the site immediately. [Publication](DEPLOYMENT.md) needs explicit approval for both actions. The GitHub baseline, original cloud checks and older image scans remain dated evidence only.

## Timing enhancement M4 · 18 December 2026

- Label readings with the simulation mode and scenario that generated them. A new selector choice applies to the next reading. Use the last accepted measurement for all four views. Keep scenario labels outside the model and detection rules.
- Use the selected clock for the 30-minute peak. Exclude a reading exactly 30 minutes old. Keep peak candidates separately so the 500-row export limit cannot shorten the peak window. Leave a break in the real-time trend across a pause.
- Preserve the original three-reading rule, 2 L/min tolerance, 2 bar pressure boundary and 500 L daily limit. Keep first-event evidence in timestamp order, including an overuse event at midnight that precedes a later loss in the same interval. Active alerts still show current evidence.
- Show recent history first on screen. Export oldest first, with the clock, IST offset and virtual data source. Use Pause for a consistent pair of snapshots. No change to the model, training data or hosting.

## Timing enhancement M3 · 18 December 2026

- Keep the simulator’s per-interval probability model, draw order and numeric ranges. Each live session owns one fresh `Random()` stream. Retain fixed seeds for repeatable examples, tests, normal training, evaluation and model fitting. See the [simulator guide](SIMULATOR_GUIDE.md).
- Validate a generated batch against the selected start and duration even on the first update or after a pause. A rejected batch leaves the prior measurements and random stream intact.
- Carry each meter’s rounding remainder into the next addition. This keeps a steady 20 L/min over 25 minutes at exactly 500 L. Keep the strict greater-than limit, nine-decimal totals, separate daily and session totals, and IST midnight allocation.
- These decisions concern the local M3 review. The previously released version and the outstanding later milestones have separate approval states.

## Original release decisions

The entries below describe the original release. Live timing, random generation and local ports have since changed. The fixed clock and seeds still apply to offline examples.

## M0 · 16 December 2026

### Sources inspected

- The supplied Master Engineering Prompt sets the scope, approval rules and acceptance criteria.
- `WATERGUARD Scope Details.docx` in Downloads describes the internship requirements, limits and technologies.
- `WATER GUARD ARCHITECTURE.docx` in Downloads describes the single Streamlit application and layer sequence.
- `Water Guard Monitoring Dashboard.png` in Downloads shows the intended navigation, controls, cards, charts and health panel.
- The older Downloads checkout contains a README, FastAPI endpoints, a simulator, detector, SQLite storage, tests and deployment files. These belong to a different implementation.
- **Missing source** — ENVIRONMENT.md was not found in the workspace, the related project locations checked, the old archive or the root of the older GitHub main branch. Do not infer its contents. A separate Streamlit sample for this project was also unavailable. See [observed tool versions](TEST_REPORT.md).

### Decisions for this initialization

| Decision | Reason |
| --- | --- |
| Write only planning documents in the selected local workspace, `C:\WaterGuard`. Leave Git history and configuration untouched. | This folder was empty. The two other WaterGuard folders have different Git states. Creating a new remote or merging them could mix separate projects. |
| Preserve the earlier project separately. | Its seeded random variation, balance calculation and persistence tests are useful ideas. Its two zones of six meters, hourly volumes, percentage rules, statistical overuse test, API and SQLite do not match the five-flat Streamlit design. |
| Keep validation, calculations and detection independent of the dashboard. | Their behavior can be tested without a browser. A simulation label must never stand in for measured evidence. |
| Defer dependency pins and installations. | Python 3.12 has the runtime imports, while pytest was found in a different project. The original environment record is missing. |
| Assess Community Cloud for hosting and test Docker separately. | These are distinct requirements. A working local container cannot prove the public URL works. |

## M1 · 16 December 2026

The developer approved M0, M1 only, the selected `C:\WaterGuard` folder, the M0 inventory in place of the missing ENVIRONMENT.md, and the proposed settings. The approved isolated `.venv` uses Python 3.12.10 and pytest 9.2.0. The simulator and processor use the standard library. Pytest is pinned in `requirements-dev.txt`. Git, the older project and global Python packages were left unchanged.

### Approved settings

These configurable values in [config.py](../config.py) are demonstration assumptions. M2 uses the persistence threshold. Refresh timing and history retention are reserved for later milestones.

| Setting | Approved value | Basis |
| --- | --- | --- |
| Flat IDs | A101, A102, A103, A104, A105 | Prompt and dashboard |
| Daily limit | 500 L per flat, overuse when strictly exceeded | Prompt |
| Screen refresh | 2 seconds | Prompt |
| Simulated duration | 2 minutes per valid batch | M0 proposal using the worked example |
| Imbalance tolerance | 2 L/min, count positive gaps above this | Prompt |
| Low pressure | Below 2 bar | Prompt |
| Persistence | 3 consecutive valid readings | Prompt |
| Recent readings | 500 batches per session | Prompt |

### M1 simulation choices

- Use seed 42 and a fixed simulated start of 1 January 2026 at 07:00. A fresh random generator with the same seed reproduces the same sequence. Reuse the generator between consecutive batches.
- Each flat can draw 1.5–4.5 L/min or be idle. The probability of drawing water per batch is 16% from 06:00–09:00 and 18:00–21:00, 5.5% during the rest of 09:00–23:00, and 1% overnight. Intermittent use keeps the normal demonstration from assuming taps are always running.
- Normal and overuse supply can vary by ±0.15 L/min when any flat is active. At zero recorded flow the normal main meter also reads zero. Pressure is 2.7–3.3 bar.
- Both loss scenarios add 4–8 L/min. Leakage uses 1.2–1.8 bar. The suspected theft simulation uses ordinary pressure. Neither establishes the cause of a real loss.
- A103 is the configurable overuse example at 16–20 L/min. It crosses the limit quickly enough for a short demo. The M1 sample shows a limit crossing. M2 also creates the alert.
- Sensor values are generated to two decimal places. Balances and accumulated volumes are rounded to nine decimal places to reduce floating-point noise. Daily totals use one simulated local clock without time-zone shifts.

No field measurements were used to calibrate these choices. The time available remains unconfirmed. Later reviews should settle the automatic scenario schedule, the alert-history bound and reset behavior.

## M2 · 16 December 2026

The developer approved M1, M2 only and installation of required dependencies in the local virtual environment. The new direct dependencies match the verified M0 inventory. [Runtime requirements](../requirements.txt) are included in [development requirements](../requirements-dev.txt). Neither global Python nor the older WaterGuard project was changed.

### Model and evaluation choices

- Use the normal simulator with seed 101 for seven days. Train 100 Isolation Forest trees with seed 303. Use seed 202 for separate test runs that start after the training dates. Set the contamination parameter to 0.01 as an initial demonstration choice. It sets a cutoff near the most unusual 1% of training examples. It does not estimate a real anomaly rate. No test results were used for tuning.
- Use only the four numerical inputs approved for the model. Keep the estimator in a process cache. Rebuilding from the fixed generator on a fresh process avoids shipping a serialized model. Sequential requests in the same process reused the fitted object in testing.
- Use eight independent test runs spanning different times of day, including ordinary intervals between loss scenarios. Mark an injected event as abnormal from its first interval, even while the rules wait for persistence or the daily limit. This exposes the cost of waiting. Count a general model advisory as an anomaly flag, never as a specific diagnosis.

### Rule and alert choices

- Three consecutive valid gaps strictly above 2 L/min trigger a loss warning. Use the current pressure to classify the gap. Pressure below 2 bar supports suspected leakage (High). Pressure at or above 2 bar prompts investigation of suspicious water loss (Warning). A gap at or below the tolerance resets the count.
- Check each flat independently. More than 500 L in a simulated day triggers overuse (Warning). The final interval before midnight can create a closing event. It does not remain active on the next day. Overuse and a supply gap can coexist.
- A negative model decision score without a specific alert triggers a general anomaly (Advisory). The detector cannot attribute a loss to a resident. A pending gap without an advisory shows Monitoring imbalance until the rule is satisfied or the gap clears.
- Record the time of observation at the end of the interval. Each alert carries a type, severity, numerical evidence, explanation and flat ID when identifiable. Deduplicate by type, flat and usage day. The same condition can trigger again after it clears.

## M3 · 16 December 2026

The developer approved M2 and authorized M3 and the dashboard dependencies only. Streamlit 1.64.0 and Plotly 7.1.0 match the verified inventory and are pinned in the project requirements. The server listens on 127.0.0.1 for local review.

### Dashboard choices

- Reuse the top-right water artwork from an unchanged local copy of the [original design](../static/dashboard-reference.png). The CSS shows just the decorative header region. Titles, icons, controls, cards, charts, tables and health indicators are rendered separately. All four views display a simulated-data replay notice.
- Use the sixth recorded run in the existing M2 evaluation so every number and alert comes from the previously validated synthetic pipeline. This is a finite, read-only preview. Presentation does not run the model or write session history.
- The manual examples open at 07:18, 08:36, 09:20 and 10:30 on 13 January 2026 simulated time. They demonstrate normal use, suspected leakage, unexplained loss and overuse respectively. Manual playback stops at the next scenario boundary. Automatic playback starts at the normal example and ends at 10:48.
- The chart compares current flow against the past 30-minute peak. This keeps inactive flats visible without inventing consumption. The values above the solid bars show current flow. The two flow traces share the same time axis.
- Reset returns to a preview bookmark. The earlier rows in the recording remain available. Session reset, dynamic simulations and history export belong to M4. Local-only server settings will need review before Docker and cloud work.

## M4 · 16 December 2026

The developer approved M3 and authorized live integration and CSV downloads only. No new packages were needed.

- Start with blank flow values at 07:00 on 1 January 2026. Start generates the first interval immediately. Pause preserves the latest result. Resume waits a refresh interval and ignores paused time. Reset clears the run, alerts, timers and random stream while retaining the selected page, mode and scenario.
- Use a repeating 37-reading automatic sequence. It runs five normal, five leakage, three normal, five suspected theft, three normal and sixteen overuse intervals. Normal intervals break the loss streak between scenarios. Sixteen overuse intervals allow A103 to exceed 500 L even at the minimum 16 L/min during one day.
- Manual mode holds the automatic position. A selection affects the next eligible reading. Keep the previous totals and detection context when switching. Consecutive positive gaps can therefore continue across a manual switch. An overuse warning can coexist with a loss warning until midnight or Reset.
- Use the approved 500-reading window and choose a separate 100-event limit. Preserve only the first evidence for each event in history and show the changing evidence separately under Active alerts. The two histories can cover different periods.
- Keep exports in memory until the browser downloads them. Use two chronological CSVs. The readings include the scenario for interpreting the simulation after inference. The alert evidence column holds JSON because a pressure warning and an overuse alert have different measurements. Include dates to distinguish days.

## M5 · 16 December 2026

The developer approved M4 and authorized local verification and Docker packaging. No runtime dependency or detection logic changed.

- Create a separate copy in `.m5-check` and install the pinned requirements into a new virtual environment with user packages disabled. Keep the existing environment intact. Ignore the verification copy in Git and the Docker build.
- Use Python 3.12 on both platforms. The tested Windows and Linux patch versions were 3.12.10 and 3.12.16. Use the official slim Bookworm image, binary wheels, a non-root runtime account and a file allowlist. Record the tested image digest because the base tag and transitive dependencies may change.
- Retain the native server on 8501. Reserve 8502 for clean verification and publish the container on 127.0.0.1 port 8503. The internal container bind is configured only in the image.
- Keep first page load, Start to first reading and time between displayed readings separate. Record incomplete browser observations and check retained history for skipped or duplicate batches. Emphasize the measured local conditions when interpreting the five-second refresh target.

## M5 security follow-up · 16–17 December 2026

- Pair Streamlit 1.68.0 with an explicit Pillow 13.0.0 pin. The old Streamlit 1.64.0 requirement excluded Pillow 13. Preserve the numerical, model and chart package pins.
- Retain the official slim Python 3.12 image family, move to Debian 13 and apply available distribution updates during the build. Check the installed wheels with pip 26.3.1 and remove pip and ensurepip from the runtime. Keep essential Debian packages and track their remaining advisories in the [security review](SECURITY_REVIEW.md).
- Keep the baseline tag for comparison and use `waterguard:m5-patched` on 127.0.0.1 port 8505. Use the isolated Windows verification environment for the updated pins. Preserve the original developer environment.

## M6 · 17 December 2026

- M5 was approved. The developer separately authorized a new public [GitHub repository](https://github.com/sangami-tech/waterguard-streamlit), a push to `main` and a free public Streamlit Community Cloud deployment of `app.py` on Python 3.12. The older project remains separate.
- Use the same runtime pins as the patched Linux image. Keep tests and offline evaluation in the project and pytest in the development requirements. The hosted platform builds the app from source.
- Move the loopback setting from shared Streamlit configuration to the documented local launch command. This allows the hosted platform to supply its own listener. Docker retains its internal address and loopback-only publication.
- Keep local checks, GitHub publication and public URL verification separate. The owner deployed the [live application](https://waterguard-sangami.streamlit.app/). AC15 passed after independent anonymous sessions exercised the hosted application. The [final report](FINAL_VERIFICATION.md) distinguishes hosted service response timings from browser rendering. No paid capacity, application credentials or additional cloud services were used.
