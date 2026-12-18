# Water Guard deployment readiness

**18 December 2026 · Timing enhancement M6 · Awaiting Approval**

**Decision requested** — Review the local candidate for the existing [Water Guard site](https://waterguard-sangami.streamlit.app/). M5 was approved after the owner manually verified Docker. No source has been pushed or deployed during M6. Hosted verification of the timing update is pending.

## What is ready

| Evidence | Result |
| --- | --- |
| Source | The public [GitHub repository](https://github.com/sangami-tech/waterguard-streamlit) uses main. The connector returned [763dd4e](https://github.com/sangami-tech/waterguard-streamlit/commit/763dd4ea7940a63411fb9f8ac944f3a7b5f1ae04), matching local HEAD at preparation. This identifies the earlier release, not a new commit. |
| Behaviour | Current IST time, two-minute accelerated steps, Manual and Automatic, all four scenarios, separate sessions, independent rules, Isolation Forest, bounded histories and two CSVs were exercised locally. |
| Regression | The isolated M6 copy passed all 151 tests in 34.65 s. The M5 run passed the same suite in 54.27 s. The seeded benchmark reproduced both datasets. Hybrid precision 97.25%, recall 92.19% and F1 94.65% apply only to the 1,152 synthetic evaluation intervals. |
| Docker | [Local preview](http://127.0.0.1:8509/) served the reviewed image as UID 10001. All 14 runtime paths and six pins matched. The owner manually checked this application. |
| Dashboard | Five CSV pairs covered 95 readings and 14 events. The longest of 36 measured refresh intervals was 2.699 s. First chart loading took up to 6.515 s after Start. |
| Handover | [Algorithms, operation and metrics](HANDOVER.md), [generation formulas](SIMULATOR_GUIDE.md), [release procedure](DEPLOYMENT.md), [test evidence](TEST_REPORT.md) and [progress](../PROGRESS.md) are available in the source. |

## Candidate contents

The transfer archive contains the current working copies of 42 tracked paths plus six new files. Include these six when preparing an approved commit. A diff of tracked paths alone would miss them.

| File | Purpose |
| --- | --- |
| [modules/timing.py](../modules/timing.py) | Required clock and IST handling |
| [tests/test_timing.py](../tests/test_timing.py) | Scheduling and timing tests |
| [tests/test_live_intervals.py](../tests/test_live_intervals.py) | Integrated real and simulated interval tests |
| [docs/SIMULATOR_GUIDE.md](SIMULATOR_GUIDE.md) | Sensor distributions, seeds and worked examples |
| [docs/HANDOVER.md](HANDOVER.md) | Technical handover and current demonstration |
| [docs/DEPLOYMENT_READINESS.md](DEPLOYMENT_READINESS.md) | This decision record |

The local transfer copy excludes Git metadata, environments, secrets, caches, logs, internship materials, live downloads and review documents. Its two benchmark datasets are synthetic. The separate historical Scout findings table belongs to an older image. Use the original checkout for Git history. Do not commit the transfer archive.

## Open checks and publication boundary

1. Before publication, reconfirm the repository tip and the existing site's branch, root `app.py`, Python 3.12, public visibility and free hosting. Preserve the existing URL. The hosting settings were last verified for the [earlier release](FINAL_VERIFICATION.md).
2. Obtain explicit owner permission for both GitHub publication and the automatic public update. [Streamlit watches the connected repository](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app). If either approval is missing, keep the reviewed source local.
3. After an approved release, check the logs and anonymously repeat the [hosted acceptance checks](DEPLOYMENT.md#hosted-acceptance-checklist). Record the new commit, startup and browser results. Revert only with permission using a new commit if needed.
4. Local tests cover synthetic scenarios. Actual hosted latency, resource limits, browser coverage beyond Edge and mobile layout remain unverified for this update. Sessions are temporary. Save CSVs before Reset or maintenance. The [older image scan](SECURITY_REVIEW.md) cannot establish the current image or host's vulnerability count.

**Current status** — Ready for owner review. The public update and its verification remain separate actions.
