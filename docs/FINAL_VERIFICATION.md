# Water Guard final verification

> **Historical record of the first release.** The fixed timestamps, seeded readings and cloud results below were observed on 17 December. For the timing update see [deployment readiness](DEPLOYMENT_READINESS.md). The update has only been verified locally.

**17 December 2026 · M6 completed · 18 of 18 acceptance criteria passed under the documented conditions**

**[Open Water Guard](https://waterguard-sangami.streamlit.app/)** · [Public source](https://github.com/sangami-tech/waterguard-streamlit) · [Deployment instructions](DEPLOYMENT.md)

The owner launched the public app on free Streamlit Community Cloud. Fresh anonymous connections retrieved the dashboard and exercised live simulation and inference over a secure WebSocket. The hosted service reported Linux, Python 3.12.16 and Streamlit 1.68.0. The deployment uses the root `app.py` and the pinned [runtime requirements](../requirements.txt). No app secrets or paid services were required.

| Area | Observed result | Status |
| --- | --- | --- |
| Public source | The remote main branch matched [8e6e6ab](https://github.com/sangami-tech/waterguard-streamlit/commit/8e6e6ab37b484643066bb82751fe4eb9ca27b7a9). An anonymous GitHub check matched all 42 paths and Git blob IDs. | Passed |
| Installation | Patched Windows Python 3.12.10 passed dependency checks. Linux Python 3.12.16 matched the recorded package inventory. | Passed |
| Staged source | 105 tests passed in 9.71 s in the isolated Linux test run and 12.17 s on Windows. Zero failures or skips. | Passed |
| Data and detection | 5,040 training intervals and 1,152 evaluation intervals reproduced. All four simulation cases are covered. | Passed |
| User workflows | Local tests covered the five flats, live readings, warnings, controls, history, per-session state and exports. The earlier browser checks are recorded in the [test report](TEST_REPORT.md). | Passed |
| Local source startup | A clean staged copy served HTTP 200, health `ok`, matching artwork and an open local WebSocket on a temporary loopback mapping. | Passed |
| Local security | The patched Docker scan recorded 36 findings, including zero critical and one high. All 40 application environment distributions matched the recorded versions before release preparation. | [Residual findings](SECURITY_REVIEW.md) |
| Hosted access, AC15 | Public HTTPS returned 200, Streamlit health returned `ok`, and the header image matched the local PNG by SHA-256. The secure application session returned the Water Guard title, five virtual flats, simulated-data label and controls. | Passed |
| Live simulation | Automatic mode returned 37 consecutive readings and two Plotly charts per interval, across all four scenarios. The owner's screenshot confirmed the running dashboard with readings and charts. | Passed |
| State and controls | At 08:14 the first session paused. A second session opened empty at 07:00, started and reset independently. The first session retained its time and data across Flat Monitoring, Alerts and History. Reset then cleared its history and disabled both downloads. | Passed |
| Hosted exports | Two CSV downloads returned HTTP 200 with 37 unique chronological readings and six distinct events. Repeated active alerts did not create extra events. | Passed |

## Live scenario evidence

All times below are simulated on 1 January 2026. A two-minute simulated interval advances on a two-second refresh schedule.

| Scenario | First example | Observed result |
| --- | --- | --- |
| Normal | 07:02 | Supply 2.45 L/min and recorded use 2.33 L/min. No active alert. A quiet interval at 07:10 in the matching replay had zero supply. |
| Leakage | 07:16 | Three gaps above 2 L/min, latest 7.96 L/min. Pressure of 1.58 bar supported suspected leakage. |
| Suspected theft | 07:32 | A 4.61 L/min gap at 3.16 bar produced suspicious water loss. The cause was left undetermined. |
| Overuse | 08:10 | A103 reached 533.54 L against a 500 L daily limit. The original event remained in history as daily use increased. |

The other three events were general anomaly advisories at 07:12, 07:26 and 07:44. Both downloads matched a local replay of the same 37 steps byte for byte on Linux. Converting CRLF to LF reproduced the same hashes on Windows.

| Download | Bytes | SHA-256 |
| --- | ---: | --- |
| Readings | 8,268 | `1296085e55027ad6cd81b8e9f033e1b47ce514ccfe0d5a8a91e791d9cb4601cb` |
| Alerts | 1,743 | `b2e202a852483d4915dfc43d23e34a73cd2e14aa42463b4ca3ea2127f9e421fb` |

## How to interpret the results

In the fixed synthetic evaluation, the combined rule and Isolation Forest detector had **97.25% precision, 92.19% recall and 94.65% F1**. It missed 30 abnormal intervals and flagged 10 normal intervals. These figures describe the simulator only. A warning cannot establish theft or locate a physical leak.

The original [local browser study](TEST_REPORT.md) measured 40 visible refresh intervals below five seconds. The longest was 3.400 seconds. M6 measured 1.798 seconds to local server health on the staged configuration.

For the hosted check, an anonymous Streamlit protocol client opened a new secure WebSocket and received the first complete dashboard response in **0.437 s** after sending the initial request to an already running service. Start to first completed reading took **0.484 s**. The client requested subsequent fragment runs at the app's two-second interval plus a 150 ms margin. The 37 request-to-completion measurements ranged from **0.437 to 0.672 s**. The 36 gaps between completed updates averaged **2.152 s**, with a range of **2.031 to 2.344 s**. The client schedule affects these intervals. They measure server responses and network delivery.

The owner supplied a screenshot of the live browser. Browser automation was unavailable, so cloud cold start, browser paint time and visible refresh cadence were not independently timed. No load or multi-browser benchmark was run. The public service can sleep after inactivity. Save session CSVs before resetting, closing a tab or restarting the service.

The [Docker comparison](SCOUT_FINDINGS.csv) covers the local image identified in the [security review](SECURITY_REVIEW.md). The only M6 runtime configuration change removed the fixed loopback address from the shared settings. The native command specifies it explicitly. The cloud host controls its own OS, package installation and networking. No hosted security scan is claimed.

## Handoff

For a demonstration, open the public URL ahead of time. Choose Automatic, start once, pause to explain an event, then open History to save both CSVs. Use the [acceptance register](TEST_REPORT.md) for the full criteria. Review the [remaining Docker advisories](SECURITY_REVIEW.md) when rebuilding. Public hosting is intended for the synthetic educational demonstration only.
