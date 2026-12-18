# Water Guard deployment

**Release state · 18 December 2026** — The timing update is prepared locally for review. The owner approved the M5 Docker build. No push, reboot, settings change or public deployment has been performed for this update. [Readiness report](DEPLOYMENT_READINESS.md) · [Handover](HANDOVER.md)

## Update the existing Streamlit site

Use the existing free [Streamlit Community Cloud workspace](https://share.streamlit.io/). The [existing dashboard](https://waterguard-sangami.streamlit.app/) is the update target. Preserve its URL, visibility and settings. There is no need to create a new site. The repository named `Water_Guard` is a different project.

| Setting | Expected value |
| --- | --- |
| Source | [sangami-tech/waterguard-streamlit](https://github.com/sangami-tech/waterguard-streamlit) |
| Deployed branch and entry point | `main` and root [app.py](../app.py) |
| Python | 3.12 as used for the previous hosted release. Confirm the actual runtime in the logs. |
| Runtime dependencies | Root [requirements.txt](../requirements.txt). [requirements-dev.txt](../requirements-dev.txt) adds pytest for local checks only. |
| App configuration | [.streamlit/config.toml](../.streamlit/config.toml) enables static serving, headless mode and the approved theme. The host controls the network address. |
| Cost and access | Existing free public app. No secrets, API key, database, Docker registry or system package file needed. |

**Approval boundary.** A change to the connected GitHub branch can update the public site automatically. Obtain explicit approval for both the GitHub push and the resulting live update before changing `main`. An approval for documentation, a local build or GitHub alone does not authorize this publication. See [how Streamlit handles updates and logs](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

### Before publication

1. In **My apps**, locate the existing repository, branch and app path. Confirm the target above, Python 3.12 and free hosting. If a field differs, a paid option appears or migration is needed, stop and review it with the owner. Avoid deleting or recreating the app. See [Python version guidance](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/upgrade-python).
2. Download any needed session data first. An update can interrupt active sessions. Record the last good remote commit and check for intervening work. At preparation, public `main` and local HEAD were [763dd4e](https://github.com/sangami-tech/waterguard-streamlit/commit/763dd4ea7940a63411fb9f8ac944f3a7b5f1ae04). The timing changes are still in the working directory.
3. Compare the candidate with the local checkout. Review the exact change list and untracked files. Include `modules/timing.py`, both new test files, the sensor guide, handover and readiness report. Retain the dashboard CSS, case-sensitive artwork path `static/dashboard-reference.png`, config, runtime modules and pins. Exclude the local `output/` folder, verification folders, environments, credentials, caches and logs. A ZIP is for review and transfer only.
4. Run the suite and benchmark using the tested Python environment or the [fresh setup](../README.md#run-water-guard-in-powershell). Confirm the working copy matches the reviewed candidate. Check the [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) before adding any competing package file.

```powershell
git status --short --branch
git diff --check
git rev-parse HEAD
git ls-remote origin refs/heads/main
.\.m5-check\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.m5-check\.venv\Scripts\python.exe -B evaluate.py
```

These are local checks and a read-only remote query. A fresh checkout uses `.venv` instead of the review machine's `.m5-check\.venv`. If the remote tip differs from the recorded baseline, review the intervening changes and repeat verification before publication.

### Only after explicit permission for GitHub and the cloud update

1. From the original checkout, stage the reviewed paths individually. Check `git diff --cached --name-status`, `git diff --cached --check` and the full staged diff. Commit only the intended release and record its SHA. Use the approved repository workflow to deliver the reviewed commit to `origin/main`. Never force-push.
2. Observe the existing app in **My apps → Manage app**. Follow the build or restart logs. Check for missing modules, filename case, dependency or timezone errors. Confirm the running Python and Streamlit versions. Community Cloud builds from GitHub using its own operating system. The local image is not uploaded.
3. Open the same HTTPS URL in a fresh private window. Record the release SHA, date, URL, runtime, results and any open issues separately from [the earlier hosted record](FINAL_VERIFICATION.md). Keep secrets and raw logs out of reports.

### Hosted acceptance checklist

- Confirm the header artwork, five virtual flats, simulated data indicator, Real-Time default and current India date. Verify the clock and graphs advance. An HTTP success alone is insufficient.
- Try Manual normal use, then Leakage. Count three qualifying gaps. Check a suspected leakage warning and pressure below 2 bar. Pause, verify frozen totals and resume. Confirm the chart leaves a gap over the pause.
- Save both CSVs. Reset and confirm empty history, unlocked Timing Mode and a fresh clock. Choose Accelerated Demo Mode and Automatic. Look for two simulated minutes per update. Use the [scenario sequence](HANDOVER.md#operate-the-demo) to check the three specific warnings. A midnight crossing may require another full overuse block.
- Review all four pages, the latest and first-event evidence, ISO timestamps with IST offsets, first and last CSV rows, daily litres and session isolation in a second window. Confirm the timing selector locks correctly in each mode.
- Record cold start, first numeric card, first two charts and at least ten visible intervals separately. Check ordinary readings against the five-second goal. Keep hosted results separate from local measurements.

### Recovery

For a build failure, note the first actionable error in **Manage app** and compare the source commit, root dependencies, configuration and exact paths. If a restart is needed, first protect session downloads and obtain permission for the interruption. See the [reboot instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/reboot-your-app).

For a regression, pause publication work and report the observed failure. With express rollback authorization, revert the identified release commit in a new commit using the repository's review process. Preserve unrelated changes and history. Retest before publishing that revert. Confirm the old site's own baseline behaviours, URL and logs after recovery. Reverting source cannot restore lost session data.

## Local Docker configuration

The [Dockerfile](../Dockerfile) uses `python:3.12-slim-trixie`, a Debian package upgrade, binary Python packages, a package consistency check and removal of pip and ensurepip. The [build context](../.dockerignore) includes only runtime files. The unprivileged user `waterguard` has UID 10001. The working directory is `/app`. Streamlit runs headless on internal port 8501 with file watching disabled. The HTTP health probe runs every 15 seconds, with a five-second timeout, a 15-second start period and three retries.

Use [the local build instructions](../README.md#run-water-guard-in-docker). The reviewed image is `waterguard:timing-m5`. Its running container is `waterguard-timing-m5` on [127.0.0.1:8509](http://127.0.0.1:8509/). No host volume, database or credential is needed. Check a running instance with the following commands.

```powershell
docker inspect --format '{{.State.Status}} {{.State.Health.Status}}' waterguard-timing-m5
docker port waterguard-timing-m5
(Invoke-WebRequest -Uri 'http://127.0.0.1:8509/_stcore/health' -UseBasicParsing).Content
docker logs --tail 25 waterguard-timing-m5
```

Expect `running healthy`, a loopback-only mapping and `ok`. Then verify an interactive run. If the port is occupied, check the existing container before deciding whether a new tag, name and port are needed. A stopped container retains its original image. A new build requires a new container to exercise the new files.

The original patched image on 8505, intermediate image on 8504 and baseline on 8503 are historical. The [security review](SECURITY_REVIEW.md) belongs to those images. Run a fresh scan on the exact image before reporting a current vulnerability count. A local Scout result does not assess the hosted operating system.
