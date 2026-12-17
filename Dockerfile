FROM python:3.12-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
# Apply Debian fixes published since the base image was built.
RUN --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update --error-on=any \
    && DEBIAN_FRONTEND=noninteractive apt-get -y --no-install-recommends upgrade

COPY requirements.txt ./
# The dashboard needs no package installer. Verify the resolved environment
# before removing pip and Python's bundled bootstrap copy from the runtime.
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --only-binary=:all: --upgrade pip==26.3.1 \
    && python -m pip install --only-binary=:all: -r requirements.txt \
    && python -m pip check \
    && python -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python3.12/ensurepip \
    && useradd --create-home --uid 10001 waterguard

COPY app.py config.py ./
COPY modules/ ./modules/
COPY .streamlit/config.toml ./.streamlit/
COPY static/dashboard-reference.png ./static/

USER waterguard
EXPOSE 8501
HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).read().strip() == b'ok'"]

CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--server.fileWatcherType=none"]
