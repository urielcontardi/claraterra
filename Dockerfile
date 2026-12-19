FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY scripts ./scripts

RUN uv sync --no-dev && \
    uv run python -c "import duckdb; c=duckdb.connect(); c.execute('INSTALL spatial;')"

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["uv", "run", "uvicorn", "sicar_datahub.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
