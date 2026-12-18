# Water Guard M5 security review

> **Historical scan of the original Docker images.** These findings belong to their stated image IDs. The timing update uses `waterguard:timing-m5` on port 8509. There is no new Scout count for that image or the cloud host. See [current verification](TEST_REPORT.md#timing-enhancement-milestone-5-review).

**Scan date 16 December 2026 · Runtime rechecked 17 December 2026**

The original patched build used [port 8505](http://127.0.0.1:8505) and `waterguard:m5-patched`. Docker Scout reported **140 fewer findings (79.5%)**. All five critical findings and 49 of the 50 high findings cleared. One high finding remains under review. The original and intermediate images are retained for comparison.

## Docker Scout comparison

| Severity | Original m5 | Patched m5 | Fewer |
| --- | ---: | ---: | ---: |
| Critical | 5 | 0 | 5 |
| High | 50 | 1 | 49 |
| Medium | 55 | 1 | 54 |
| Low | 57 | 27 | 30 |
| Unspecified | 9 | 7 | 2 |
| **Total** | **176** | **36** | **140** |

The [complete findings CSV](SCOUT_FINDINGS.csv) lists every original ID, severity, ecosystem, source package, both installed versions, disposition and advisory link. Filter `disposition` to `Remaining` for the 36 open findings. All 36 were present in the baseline. No new IDs appeared in the final image. “Cleared” means the finding disappeared from the final Scout report. Both package upgrades and changes to the base image contributed.

Both images use Linux amd64 and Python 3.12.16. Docker Desktop's local Scout view indexed 227 packages originally and 195 after remediation. I compared every page of the unfiltered Vulnerabilities tab by advisory ID and package. The Scout CLI required sign-in, so both counts use the same Desktop interface. No exceptions were added. Scout's **Fixable** filter returned zero results for the patched image. A separate disposable container refreshed the configured Debian repositories and reported zero upgrades, removals or held-back upgrades. These findings reflect the scan date. Advisory databases and package feeds change.

## What changed and why

- **Pillow 12.3.0 → 13.0.0.** The original 43 Pillow findings included all five critical IDs, CVE-2026-96639, CVE-2026-112900, CVE-2026-112403, CVE-2026-112398 and CVE-2026-112393. The [Pillow 13 release notes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html) describe the fixes. [Runtime requirements](../requirements.txt) now pin Pillow explicitly. No Pillow findings remained. Pillow also verified the bundled 1536 × 1024 PNG.
- **Streamlit 1.64.0 → 1.68.0.** Installed metadata in the original image required Pillow >=7.1.0 and <13. The [1.68.0 requirements](https://github.com/streamlit/streamlit/blob/1.68.0/lib/pyproject.toml) accept >=9.2.0 and <14. Both new versions installed together and passed the dependency check. The runtime resolutions also changed PyArrow 25.0.1 → 26.0.1, watchdog 6.0.0 → 7.1.1 and websockets 16.1.1 → 17.4. The final environment no longer included toml 0.10.2 or httptools 0.9.0.
- **Python 3.12 slim Bookworm → slim Trixie.** The [Dockerfile](../Dockerfile) selects the official Debian 13 variant, refreshes package indexes and applies available upgrades before installing wheels. The build upgraded OpenSSL from the new base's 3.5.9-1~deb13u1 to [Debian's 3.5.10-1~deb13u1 security build](https://security-tracker.debian.org/tracker/source-package/openssl). One low OpenSSL finding remains.
- **Installer removed from the runtime.** Scout identified six findings against pip 25.0.1. The build upgrades to [pip 26.3.1](https://pip.pypa.io/en/stable/news/), installs binary wheels, runs `pip check` and removes pip and ensurepip, including the bundled bootstrap wheel. A first candidate with pip still installed reported 39 findings. Three were attributed to setuptools 70.3.0 in pip's bundled `_vendor/bom.cdx.json`. Setuptools was not importable. Removing the unneeded installer eliminated those entries. No scanner metadata was edited. Apply future dependency changes by rebuilding.
- **Preserved behavior.** NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, Plotly 7.1.0 and pytest 9.2.0 stayed pinned. Application code, detection thresholds, model features, dashboard, session storage, exports and tests were unchanged. Docker retained the file allowlist, non-root UID 10001, port 8501 inside the container and HTTP health check.

## Findings still open

**High · [CVE-2026-148636](https://security-tracker.debian.org/tracker/CVE-2026-148636)** affects CPAN::Meta::YAML before 0.021. Debian tracks the issue against the Perl source package. Only the essential `perl-base` binary was installed from that source. The affected module was absent under `/usr` and from every Perl library search directory. A direct Perl import also reported it missing. This reduces apparent exposure for this build. The finding stays open because Debian still flags the source package. Recheck when its stable update ships or if Perl modules are added.

**Medium · [CVE-2025-45582](https://security-tracker.debian.org/tracker/CVE-2025-45582)** concerns extraction of crafted tar archives. Debian records an upstream dispute. Water Guard does not accept or extract untrusted archives. Debian marks tar and perl-base as essential. Retain them and monitor distribution updates.

**27 low and seven unspecified** findings remain across the Debian source packages below. Six of the unspecified findings concern Perl and one concerns SQLite. Keep all seven in review as severity information changes. Rebuild and rescan after relevant security releases and before any hosting decision. Absence of an available upgrade does not establish safety.

## Vulnerable packages and installed versions

Scout attributed 49 original findings to Python packages and 127 to Debian. All remaining findings are Debian entries. Debian rows use source-package names and versions from the installed binaries. “Absent” means no installed package under that exact name in the final inventory. For example, gcc-14 supplies the current runtime libraries in place of gcc-12.

| Source package | Original version | Patched version | Before | After |
| --- | --- | --- | ---: | ---: |
| pillow | 12.3.0 | 13.0.0 | 43 | 0 |
| krb5 | 1.20.1-2+deb12u5 | absent | 28 | 0 |
| sqlite3 | 3.40.1-2+deb12u2 | 3.46.1-7+deb13u2 | 16 | 3 |
| zlib | 1:1.2.13.dfsg-1 | 1:1.3.dfsg+really1.3.1-1+deb13u1 | 3 | 0 |
| util-linux | 2.38.1-5+deb12u3 | 2.41.5-0+deb13u1 | 6 | 1 |
| glibc | 2.36-9+deb12u14 | 2.41-12+deb13u6 | 22 | 7 |
| pam | 1.5.2-6+deb12u2 | 1.7.0-5 | 3 | 1 |
| openssl | 3.0.22-1~deb12u2 | 3.5.10-1~deb13u1 | 8 | 1 |
| perl | 5.36.0-7+deb12u4 | 5.40.1-6+deb13u1 | 9 | 8 |
| libtirpc | 1.3.3+ds-1 | absent | 4 | 0 |
| pip | 25.0.1 | absent | 6 | 0 |
| tar | 1.34+dfsg-1.2+deb12u1 | 1.35+dfsg-3.1 | 2 | 2 |
| libzstd | 1.5.4+dfsg2-5 | 1.5.7+dfsg-1+deb13u1 | 1 | 0 |
| gnutls28 | 3.7.9-2+deb12u7 | absent | 7 | 0 |
| coreutils | 9.1-1 | 9.7-3 | 4 | 4 |
| systemd | 252.39-1~deb12u2 | 257.13-1~deb13u1 | 4 | 4 |
| dash | 0.5.12-2 | 0.5.12-12 | 2 | 2 |
| libgcrypt20 | 1.10.1-3+deb12u1 | absent | 2 | 0 |
| shadow | 1:4.13+dfsg1-1+deb12u2 | 1:4.17.5-0+deb13u1 | 2 | 1 |
| apt | 2.6.2 | 3.0.4 | 1 | 1 |
| diffutils | 1:3.8-4 | 1:3.10-4 | 1 | 1 |
| gcc-12 | 12.2.0-14+deb12u1 | absent | 1 | 0 |
| gnupg2 | 2.2.40-1.1+deb12u2 | absent | 1 | 0 |

## Verification and reproduction

| Local reference | Identifier recorded for this comparison |
| --- | --- |
| Original `waterguard:m5` image ID | `sha256:c8733eaf43161ca563672638c14eac01112e3baeb869372ac38f145e6921c082` |
| Patched `waterguard:m5-patched` image ID | `sha256:53615414c0195fe9da352dcc8991d3cbfe07c09b2ecdf19855aa43a119779a91` |
| Pulled `python:3.12-slim-trixie` base digest | `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |

- Version-specific PyPI metadata for 43 original distributions showed active advisories against [Pillow 12.3.0](https://pypi.org/pypi/pillow/12.3.0/json) and [pip 25.0.1](https://pypi.org/pypi/pip/25.0.1/json). All 40 final distributions had zero active records in that check. Advisory sources count aliases differently. Only Scout supplied the comparison totals.
- The [test report](TEST_REPORT.md) covers 105 passing Windows tests, 105 passing tests in the final image, a complete 37-reading scenario cycle, both CSV outputs and live checks of all four views. The final container uses a loopback-only host port. The original Windows `.venv` is unchanged. The isolated `.m5-check\.venv` was used to test the updated requirements.
- On 17 December both image IDs still matched. The patched container served HTTP 200 and returned `ok` for health. Its 13 application files matched the workspace by SHA-256. The 40 Python and 61 Debian source-package versions matched the recorded inventories. All 105 tests passed again in the same image.

To repeat the comparison, keep the baseline tag and use a fresh local tag for the next build. The [Docker instructions](../README.md) describe the first launch. Use a different container name and free loopback port when testing alongside the current instance.

```powershell
Set-Location C:\WaterGuard
docker build --pull --no-cache -t waterguard:m5-recheck .
docker image inspect waterguard:m5 waterguard:m5-recheck --format '{{.Id}} {{.Os}}/{{.Architecture}}'
docker run --rm --network none waterguard:m5-recheck python -c "import importlib.metadata as m; print(sorted((d.name,d.version) for d in m.distributions()))"
docker run --rm --network none waterguard:m5-recheck dpkg-query -W '-f=${source:Package} ${source:Version}\n' | Sort-Object -Unique
```

Open **Docker Desktop → Images** and select each local image by tag and ID. Start analysis if needed. Compare the unfiltered **Vulnerabilities** list, then check **Fixable** separately. Record new IDs and any severity changes. Build tags, distribution updates and unpinned indirect dependencies can change over time. Recheck the [test suite and health endpoint](DEPLOYMENT.md) for each new build.
