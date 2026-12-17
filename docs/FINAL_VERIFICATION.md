# Water Guard final verification

**17 December 2026 · M6 in progress · 17 of 18 acceptance criteria passed**

**Public URL pending.** The [approved GitHub destination](https://github.com/sangami-tech/waterguard-streamlit) is public. The intended host is Streamlit Community Cloud on its free service. Use [these steps](DEPLOYMENT.md) to select `main`, `app.py` and Python 3.12. No secrets are required. A URL will be recorded after the running application is verified independently.

| Area | Observed result | Status |
| --- | --- | --- |
| Installation | Patched Windows Python 3.12.10 passed dependency checks. Linux Python 3.12.16 matched the recorded package inventory. | Passed |
| Staged source | 105 tests passed in 9.71 s in the isolated Linux test run and 12.17 s on Windows. Zero failures or skips. | Passed |
| Data and detection | 5,040 training intervals and 1,152 evaluation intervals reproduced. All four simulation cases are covered. | Passed |
| User workflows | Local tests covered the five flats, live readings, warnings, controls, history, per-session state and exports. The earlier browser checks are recorded in the [test report](TEST_REPORT.md). | Passed |
| Local source startup | A clean staged copy served HTTP 200, health `ok`, matching artwork and an open local WebSocket on a temporary loopback mapping. | Passed |
| Local security | The patched Docker scan recorded 36 findings, including zero critical and one high. All 40 application environment distributions matched the recorded versions before release preparation. | [Residual findings](SECURITY_REVIEW.md) |
| Hosted access, AC15 | The intended service, repository and public visibility have approval. A running public app still needs an HTTPS check in a fresh session. | Not Tested |
| Hosted behavior | Secure WebSocket, four scenarios, isolation, downloads, cold start and visible refresh times require a hosted session. | Not Tested |

## How to interpret the results

In the fixed synthetic evaluation, the combined rule and Isolation Forest detector had **97.25% precision, 92.19% recall and 94.65% F1**. It missed 30 abnormal intervals and flagged 10 normal intervals. These figures describe the simulator only. A warning cannot establish theft or locate a physical leak.

The original local performance study measured 40 visible refresh intervals below five seconds. The longest was 3.400 seconds. M6 measured 1.798 seconds to local server health on the staged configuration. Neither measurement establishes the cloud refresh rate.

The [Docker comparison](SCOUT_FINDINGS.csv) covers the local image identified in the [security review](SECURITY_REVIEW.md). The only M6 runtime configuration change removed the fixed loopback address from the shared settings. The native command specifies it explicitly. The cloud host controls its own OS, package installation and networking. No hosted security scan is claimed.

## Open verification

Record the tested commit, actual public URL, hosting settings and verification date. Follow the [hosted test sequence](DEPLOYMENT.md). Record failures or unavailable observations and update [AC15](TEST_REPORT.md) only after successful access. No paid resources are part of this plan.
