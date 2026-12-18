# Water Guard project scope

**Goal.** A beginner developer should be able to demonstrate how synthetic water readings lead to an explainable warning, locally and on the approved free public host. The AALROOT internship project has a ₹0 budget. It covers one building, five virtual flats and a single administrator-style dashboard without login.

This summary uses the supplied engineering prompt, the scope and architecture Word documents and the dashboard image listed in the [decision log](DECISIONS.md). The original files remain unchanged.

## Functional requirements

| ID | What the user should be able to do | Main evidence |
| --- | --- | --- |
| FR01 | Start automatic batches from the simulator. | AC01, AC11, AC12 |
| FR02 | Compare supply, flat flows, pressure, balance and daily litres. | AC01, AC06, AC09 |
| FR03 | See suspected leakage when a persistent gap has low-pressure support. | AC03 |
| FR04 | See unexplained positive loss flagged for investigation. | AC04 |
| FR05 | Identify a flat that exceeds its daily limit. | AC05 |
| FR06 | See a trained Isolation Forest analyze unseen synthetic readings. | AC08 |
| FR07 | Understand each alert from its numerical evidence and explanation. | AC07 |
| FR08 | Use Overview, Flat Monitoring, Alerts and History. | AC09, AC10, AC17 |
| FR09 | Switch between automatic and manual simulation of normal use, leakage, suspected theft and overuse. | Four scenario demonstrations and AC02–AC05 |
| FR10 | Review bounded recent readings and alerts and export CSV. | AC10 and CSV checks |
| FR11 | Open the deployed app at a verified URL after approval. | AC15 |
| FR12 | Choose actual elapsed IST time or a two-minute accelerated interval independently of Manual and Automatic. Pause without accumulating volume and reset before switching clocks once readings exist. | [Timing and export checks](TEST_REPORT.md#timing-enhancement-milestone-5-review) |

The original AC01–AC18 register describes the first release. For the timing enhancement use the [handover](HANDOVER.md) and [current readiness report](DEPLOYMENT_READINESS.md).

## Quality requirements

| ID | Constraint | How to check |
| --- | --- | --- |
| NFR01 | A beginner can read the display and use the controls. | Manually check labels, units, contrast and warning text. |
| NFR02 | Display readings within five seconds under normal demo conditions. | Measure visible updates and record environment, timing and any cold start separately. |
| NFR03 | Handle invalid data safely. | Check rejection and unchanged session totals and history. |
| NFR04 | Protect credentials. | Review project files, exports and Git changes before sharing. |
| NFR05 | Use only synthetic data. | Inspect generators, datasets and exports for personal information. |
| NFR06 | Keep code modular and modifiable. | Review interfaces and run isolated tests. |
| NFR07 | Support modern browsers. | Record the actual browsers used for manual checks. |
| NFR08 | Stay within free tools and quotas. | Verify current terms before deployment. |

## Limits

There is no real sensor feed, resident data or real-world validation. An unexplained loss is a reason to investigate. It cannot identify a person or establish theft. Exact leak location, valve control, billing, physical devices, multiple buildings, production infrastructure, accounts, mobile apps, permanent storage, deep learning and predictive maintenance are outside scope. Keep Docker packaging and free cloud deployment as separate deliverables.
