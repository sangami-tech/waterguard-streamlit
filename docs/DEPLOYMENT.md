# Water Guard deployment

## Streamlit Community Cloud · M6

**[Open the public dashboard](https://waterguard-sangami.streamlit.app/)**. The deployment was verified on 17 December 2026. Use this link to view the app. The creation steps below are for reproducing the setup.

The approved free host is [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud). It builds from GitHub and supplies the operating system. It does not run the local Docker image. A signed-in workspace must have capacity for a public app. Stop if the service asks for payment or offers only a paid plan.

| Deployment field | Value |
| --- | --- |
| Repository | [sangami-tech/waterguard-streamlit](https://github.com/sangami-tech/waterguard-streamlit) |
| Branch | `main` |
| Main file path | `app.py` |
| Python | 3.12 |
| Visibility | Public |
| Dependencies | [requirements.txt](../requirements.txt) in the repository root |
| Secrets | Leave empty |
| App URL | [waterguard-sangami.streamlit.app](https://waterguard-sangami.streamlit.app/) |

### First publication

1. Open [Community Cloud](https://share.streamlit.io/) and sign in. Connect the GitHub account with [repository administrator access](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account). Select the workspace for `sangami-tech`. Public repository access is sufficient.
2. Choose **Create app** and the option to **deploy a public app from GitHub**. If a deployment of this repository already exists, open that app instead of creating a duplicate.
3. Enter the values above or paste the [GitHub entry point](https://github.com/sangami-tech/waterguard-streamlit/blob/main/app.py). The older repository named `Water_Guard` contains a different application.
4. Open **Advanced settings**, choose Python **3.12**, leave Secrets blank and save. Use the [official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) if the labels differ.
5. Choose **Deploy**. Wait for the Water Guard overview to display **System ready**. Review the build logs for Python and package errors. The [dependency file](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) selects Streamlit 1.68.0 and Pillow 13.0.0. The app requires no login, API key, database, system package list or Docker registry.
6. Copy the actual `https://…streamlit.app` link from the running app. Open it in a private browser window to check public access without an owner session. Record only the public URL and sanitized results.

### Verification after startup

- Confirm the HTTPS page loads the header artwork, five flats, simulation label, charts and controls. Confirm the browser establishes a secure Streamlit WebSocket. Health responses alone cannot establish working inference.
- Start **Automatic**. Check a quiet reading, suspected leakage around 07:16, suspicious water loss around 07:32 and A103 overuse around 08:10 simulated time. Compare alert evidence with [the demo steps](../README.md). The suspected theft scenario represents unexplained loss.
- Pause and visit **Flat Monitoring**, **Alerts** and **History**. Check both CSVs against the displayed run and check that continuing events do not generate duplicate entries. Verify a second window starts empty and Reset clears only its own session.
- Record cold startup separately from **Start** to first reading and ten consecutive visible updates. The target is under five seconds per refresh during ordinary demo use. Record actual results in [final verification](FINAL_VERIFICATION.md).
- For a startup error, open the app's management panel and logs. Check the repository, branch, exact filename, Python version and first failed dependency. Share only the relevant error with credentials removed. The [host can override some settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/status). The [management guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) describes sleep after 12 hours without traffic. Wake the app before a demo.
- Changes pushed to a deployed branch can update the live application. Review changes and obtain permission before future publications. Save needed CSVs before a restart.

## M5 local container

Use the [PowerShell instructions](../README.md) with Docker Desktop in Linux mode. The [Dockerfile](../Dockerfile) installs only the runtime requirements and runs the dashboard as the unprivileged `waterguard` user. The [build context](../.dockerignore) includes only the live application, its settings, styles, artwork and runtime requirements. The app generates synthetic data in memory. No database, mounted directory, device or credentials are needed.

The native Streamlit setting stays on 127.0.0.1. The container listens on port 8501 on its internal network. Always use the explicit `127.0.0.1:8505:8501` mapping for this local demonstration.

Use the [patched image](SECURITY_REVIEW.md) for new runs. Refresh the base and rerun the package upgrade layer with `docker build --pull --no-cache -t waterguard:m5-patched .` when checking for fixes. The build checks package consistency before removing the Python installer. Change dependencies in [requirements.txt](../requirements.txt) and rebuild to update a container. Recheck the image ID, run tests and repeat the local Scout analysis after any rebuild.

### Diagnose a local run

```powershell
docker desktop status
docker info --format '{{.OSType}} {{.ServerVersion}}'
docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' waterguard-m5-patched
docker port waterguard-m5-patched
(Invoke-WebRequest -Uri 'http://127.0.0.1:8505/_stcore/health' -UseBasicParsing).Content
docker logs --tail 25 waterguard-m5-patched
```

- If Docker Desktop is stopped, use `docker desktop start` and wait for the Linux engine to respond. If the engine still fails, check its status in Docker Desktop before building.
- The status should settle at `running healthy` and the endpoint should return `ok`. Also open [the local container](http://127.0.0.1:8505) and try **Automatic → Start**. Check the changing time, readings, charts and alert evidence. The health check alone cannot establish that inference works.
- If port 8505 is occupied, choose another free host port while keeping 127.0.0.1 and the internal port 8501. Use that host port in the browser and health checks. To test a new image without replacing an existing container, choose a different name and host port.
- Download any session data before stopping the server. A new run starts with a fresh clock and empty history.

### M5 security follow-up · 16–17 December 2026

Docker Scout reported 36 findings on `waterguard:m5-patched`, including one high and zero critical. Review the [remaining findings](SECURITY_REVIEW.md) before considering any hosting. Use port 8505 for the verified patch. Ports 8503 and 8504 belong to the baseline and intermediate builds. The original 8503 result below is historical.

### M5 result · 16 December 2026

Docker Desktop initially reported no running engine. Starting the installed engine resolved this. The Linux build succeeded. Container `waterguard-m5` ran from image `waterguard:m5` with port 8501 published only on 127.0.0.1 port 8503. Docker reported healthy with zero restarts. Both HTTP and browser checks passed. See the [test report](TEST_REPORT.md) for the image identifier, runtime checks and timings. The local container was left running for review.

## Deployment evidence

The [final verification report](FINAL_VERIFICATION.md) distinguishes the tested local image, the GitHub source and the hosted application. A local port or an older project's URL cannot satisfy the public access criterion.
