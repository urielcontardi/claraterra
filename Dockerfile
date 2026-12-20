FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
COPY scripts ./scripts

RUN uv sync --locked --no-dev

# Baixa as extensões oficiais da ABI/plataforma realmente instalada.
# LOAD no build mantém a verificação de assinaturas habilitada no DuckDB.
RUN .venv/bin/python - <<'PYTHON'
import gzip
import shutil
from pathlib import Path
from urllib.request import urlopen

import duckdb

with duckdb.connect() as con:
    platform = con.execute("PRAGMA platform").fetchone()[0]
    version = con.execute("SELECT version()").fetchone()[0]
    root = Path.home() / ".duckdb" / "extensions" / version / platform
    root.mkdir(parents=True, exist_ok=True)
    for name in ("spatial", "httpfs"):
        url = f"https://extensions.duckdb.org/{version}/{platform}/{name}.duckdb_extension.gz"
        with urlopen(url, timeout=30) as response, gzip.GzipFile(fileobj=response) as src:
            with (root / f"{name}.duckdb_extension").open("wb") as out:
                shutil.copyfileobj(src, out)
        con.execute(f"LOAD {name}")
PYTHON

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["/app/.venv/bin/uvicorn", "sicar_datahub.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
