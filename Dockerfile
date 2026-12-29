FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
COPY rules ./rules
COPY scripts ./scripts

RUN uv sync --locked --no-dev

# Instala as extensões oficiais pelo mecanismo nativo do DuckDB (verificação de assinaturas ativa).
RUN .venv/bin/python - <<'PYTHON'
import duckdb

with duckdb.connect() as con:
    for name in ("spatial", "httpfs"):
        con.execute(f"INSTALL {name}")
        con.execute(f"LOAD {name}")
    area = con.execute(
        "SELECT ST_Area(ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 1,0 0))'))"
    ).fetchone()[0]
    assert area == 1.0, f"Área inesperada na validação spatial: {area}"
PYTHON

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["/app/.venv/bin/uvicorn", "sicar_datahub.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
