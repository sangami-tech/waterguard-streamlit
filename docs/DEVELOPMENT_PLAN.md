# Development plan

**Timing enhancement · 18 December 2026.** M1 review, M2 clocks, M3 sensor and control changes, M4 integration and M5 verification are completed and owner-approved. M6 documentation and deployment preparation are **Awaiting Approval**. Publication and verification of the updated site remain pending. See [readiness](DEPLOYMENT_READINESS.md) and [progress](../PROGRESS.md).

The tables, estimates and checklists below record the original 20-hour project plan. Its completed hosting milestone applies to the earlier release. For the current layout, including `modules/timing.py`, see the [architecture](ARCHITECTURE.md) and [handover](HANDOVER.md).

## Original milestones and review points

| Milestone | Estimate | Deliverable and review evidence | Status |
| --- | ---: | --- | --- |
| M0 · Initialization | 1 h | Inspect workspace, tools, prior work, references and hosting. Prepare guidance, plan and verification record. | Completed |
| M1 · Simulation and processing | 2 h | Show reproducible samples and run pytest for valid and invalid readings, four scenarios, flow balance and daily volume. | Completed |
| M2 · AI and detection | 4 h | Train and reuse Isolation Forest, evaluate unseen synthetic CSV data, test independent rules and explain alerts. | Completed |
| M3 · Dashboard | 4 h | Review the four views, charts, controls, accessible warnings and simulated-data labels against the design. | Completed |
| M4 · Integration | 3 h | Trace each scenario end to end. Verify automatic updates, pause, reset, isolation, deduplication, bounds and CSV. | Completed |
| M5 · Testing and Docker | 4 h | Run the full suite and browser checks, measure visible updates, build and run locally in Docker and verify the served app. | Completed |
| M6 · Hosting and handoff | 2 h | Publish the approved source, verify the [live app](https://waterguard-sangami.streamlit.app/) and four scenarios, and record [results and timing limits](FINAL_VERIFICATION.md). | Completed |

At each review, stop and obtain approval for the next milestone. Use Not Started, In Progress, Completed, Blocked or Awaiting Approval. Record evidence in [Test report](TEST_REPORT.md) and summarize the handoff in [Progress](../PROGRESS.md). If time is tight, simplify styling and optional export refinements first. Discuss any reduction in required functionality with the developer.

## Proposed repository layout

Only the Markdown guidance and planning files are created in M0. The following map includes future files, grouped by when they are needed.

```text
WaterGuard/
  AGENTS.md  README.md  PROGRESS.md
  ENVIRONMENT.md                         original if located
  docs/
    PROJECT_SCOPE.md    ARCHITECTURE.md
    DEVELOPMENT_PLAN.md DECISIONS.md
    TEST_REPORT.md      DEPLOYMENT.md
  .gitignore  requirements-dev.txt  pytest.ini
  config.py  demo.py                     M1
  requirements.txt  evaluate.py          M2
  modules/
    __init__.py  simulator.py  processing.py
    model.py  detector.py                M2
    dashboard.py  dashboard.css  preview.py  M3
    storage.py                           M4
  tests/
    test_simulator.py  test_processing.py
    test_model.py      test_detector.py
    test_dashboard.py  test_storage.py
  data/
    training/  testing/                  M2 synthetic CSVs
  app.py                                 M3
  .streamlit/config.toml                 M3 local settings
  static/dashboard-reference.png         M3 header artwork
  Dockerfile  .dockerignore              M5
```

## M1 review checklist

M1 was approved for this workspace using the verified inventory and proposed defaults. See [decisions](DECISIONS.md) and [results](TEST_REPORT.md).

1. Set up only the necessary configuration, simulator, processing functions and tests. Use a fixed seed and starting timestamp for reproducibility.
2. Generate exactly five flat readings with one main meter and pressure. Compare approximate balance under normal use, excess supply with low pressure, excess supply without low pressure and sustained high usage by a flat.
3. Validate before calculating. Test missing values, negative and non-finite inputs, wrong flat IDs, time mismatches and invalid durations.
4. Check the example in [Architecture](ARCHITECTURE.md), intervals of different lengths and midnight rollover. Show that cumulative use can exceed the proposed limit for one flat. Reserve alert classification for M2.
5. Run pytest and record the command, real results and small sample batches. Review failures and stop for approval. Model training, dashboard development, packaging and deployment remain in later milestones.

## M2 review checklist

1. Reproduce [the synthetic evaluation](../evaluate.py) and verify the two CSVs, fixed feature order and separate seeds.
2. Check the independent rules at pressure, gap, persistence and daily boundaries. Check new, continuing, resolved and recurring events.
3. Compare interval metrics with the timing of specific alerts in the [test report](TEST_REPORT.md). Review false positives and missed intervals before authorizing M3.

## M3 review checklist

1. Use the [local instructions](../README.md) to view the four pages and compare them with the dashboard design.
2. Verify that the cards, charts and alert text reflect the same recorded time. Exercise manual selection and automatic playback, pause and reset.
3. Review the [M3 test report](TEST_REPORT.md). Live simulation and per-session storage require M4 approval.

## M4 review checklist

1. Follow the [live demonstration](../README.md). Compare automatic and manual warnings with the numerical evidence in [the results](TEST_REPORT.md).
2. Pause, change pages and inspect both CSVs. Resume and change scenario. Check that daily totals continue and a continuing event has one history entry.
3. Reset and verify that the empty session is stopped at 07:00. Open a separate tab to check independence. The clean setup, timing study and Docker work require M5 approval.

## M5 review checklist

1. Install the two requirements files via `requirements-dev.txt` in a fresh Python 3.12 environment. Run `pip check` and all pytest cases. Compare the clean copy with the project.
2. Exercise the dashboard and capture startup, Start to first reading and successive visible updates. Compare observed intervals with the five-second target.
3. Build the [Dockerfile](../Dockerfile) with its [restricted context](../.dockerignore). Verify container health, runtime files, live inference and browser behavior through a loopback-only port. Record results before requesting M5 review.

## M6 review checklist

1. Check the patched image, dependencies, test suite and synthetic evaluation. Review the Git snapshot for secrets and unrelated files.
2. Verify the approved public repository, branch and entry point. Confirm the hosted build uses Python 3.12, the intended requirements and only free resources.
3. Verify the HTTPS URL in a fresh browser session. Test four scenarios, two isolated sessions, both downloads, pause, reset and refresh timing. Update [final verification](FINAL_VERIFICATION.md) and the [acceptance register](TEST_REPORT.md) only with observed results.
