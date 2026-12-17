# Water Guard engineering instructions

## Start each session here

1. Read [progress](PROGRESS.md), the [plan](docs/DEVELOPMENT_PLAN.md) and [decisions](docs/DECISIONS.md). Check the user's latest approval and the working directory.
2. Inspect existing code, Git status, [scope](docs/PROJECT_SCOPE.md), [architecture](docs/ARCHITECTURE.md) and any relevant documentation before editing. Read ENVIRONMENT.md if available before selecting package versions. Report missing sources instead of reconstructing them.
3. Work on **one approved milestone**. Ask before starting a new milestone, changing scope or stack, installing dependencies, making system-wide changes or performing destructive operations. Preserve user work, including samples and Git history.
4. Stop after the approved milestone and request review. Get explicit permission before pushing to GitHub, publishing, exposing the app publicly or deploying it. Approval to implement a milestone alone does not authorize these actions.

## Project boundaries

- Build a ₹0 educational proof of concept for one building and five virtual flats. Use synthetic data exclusively. Keep credentials and personal information out of files, exports, logs and commits. Use environment variables or platform secrets only if needed.
- Keep one Streamlit application with internal Python functions. Use Plotly, pandas, NumPy, scikit-learn Isolation Forest, Session State, CSV and pytest. Use Git and GitHub, Docker for local packaging and Streamlit Community Cloud or an approved free alternative.
- Keep business logic independent of the interface. Avoid unnecessary dependencies, services and features. No physical devices, permanent database, login, billing, valve control, separate API or runtime OpenAI key.
- Label simulated data clearly. Never claim confirmed theft, name a suspect, locate a physical leak or claim real-world accuracy. Scenario labels are for generation and evaluation only. Keep detection rules independent of the model.
- Validate complete, synchronized batches before updating state. Distinguish flow from volume and simulated time from refresh time. Bound history and keep user sessions separate.

## Changes and verification

- Make small, understandable changes with meaningful names, appropriate type hints and docstrings. Prefer simple functions. Explain important choices in plain language.
- Write tests for important behavior. Run relevant tests after changes, review the changes and fix critical defects before reporting completion. Use reproducible synthetic examples. Never invent outputs, test passes, performance or model results.
- Maintain [README](README.md), [progress](PROGRESS.md), [decisions](docs/DECISIONS.md), [test report](docs/TEST_REPORT.md) and related architecture and deployment notes. Keep them consistent with the implementation.
- At each handoff, record the objective, activities, files created and modified, decisions, actual commands and results, acceptance evidence, untested items, blockers, remaining effort and next approval. Use the status vocabulary in the plan.
