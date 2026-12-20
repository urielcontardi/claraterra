"""Reproduz dois fluxos ASGI sem rede, sobre a mesma partição imutável."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from importlib.metadata import version
import io
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import time

import pyarrow.parquet as pq

from scripts.validar_fluxo_oficial import (
    BBOX, IBGE, LIMIT, SINCE, STATUS, UF, UNTIL, artifact, failed_filters,
    ms, require, stamp, verify_unique,
)


FIELDS = ("cod_imovel", "uf", "cod_municipio_ibge", "status_imovel", "data_atualizacao")
BOUNDS = ("xmin", "ymin", "xmax", "ymax")
HEADERS = {"Accept-Encoding": "identity"}
PARAMS = dict(uf=UF, cod_municipio_ibge=IBGE, status_imovel=STATUS,
              bbox=",".join(map(str, BBOX)), updated_since=SINCE, updated_before=UNTIL, limit=LIMIT)


def write_csv(path, rows):
    ids = [row["cod_imovel"] for row in rows]
    verify_unique(ids)
    require(0 < len(ids) < LIMIT, "recorte vazio ou possivelmente truncado")
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["cod_imovel"]))


def response(client, path, params=None):
    r = client.get(path, params=params, headers=HEADERS)
    r.raise_for_status()
    require(not r.headers.get("content-encoding"), "resposta inesperadamente comprimida")
    require(int(r.headers["content-length"]) == len(r.content), "Content-Length divergente")
    return r


def package_flow(client, directory):
    start = lap = time.perf_counter()
    r = response(client, "/api/benchmark-local/pacote")
    receive = ms(lap)
    lap = time.perf_counter()
    package = directory / "pacote.parquet"
    package.write_bytes(r.content)
    save = ms(lap)
    lap = time.perf_counter()
    records = pq.ParquetFile(package).read(columns=[*FIELDS, *BOUNDS]).to_pylist()
    parse = ms(lap)
    lap = time.perf_counter()
    rows = []
    for r0 in records:
        if r0["uf"] != UF or r0["cod_municipio_ibge"] != IBGE:
            continue
        b = tuple(r0[k] for k in BOUNDS)
        if not failed_filters(r0["status_imovel"], r0["data_atualizacao"], b if None not in b else None):
            rows.append(r0)
    select = ms(lap)
    lap = time.perf_counter()
    write_csv(directory / "pacote.csv", rows)
    write = ms(lap)
    total = ms(start)
    return dict(receive_ms=receive, save_input_ms=save, parse_ms=parse, filter_ms=select,
                write_csv_ms=write, total_until_csv_ms=total, response_body_bytes=len(r.content),
                input_records=len(records), selected=len(rows))


def prototype_flow(client, directory):
    start = lap = time.perf_counter()
    r = response(client, "/api/v1/export", params={**PARAMS, "format": "csv"})
    receive = ms(lap)
    lap = time.perf_counter()
    native = directory / "prototipo-nativo.csv"
    native.write_bytes(r.content)
    save = ms(lap)
    lap = time.perf_counter()
    reader = csv.DictReader(io.StringIO(native.read_text(encoding="utf-8")))
    require(set(FIELDS).issubset(reader.fieldnames or ()), "colunas de export ausentes")
    rows = list(reader)
    parse = ms(lap)
    lap = time.perf_counter()
    write_csv(directory / "prototipo.csv", rows)
    write = ms(lap)
    total = ms(start)
    require(int(r.headers["X-CAR-ZeroLoad-Bytes"]) == len(r.content), "header de produto divergente")
    return dict(receive_ms=receive, save_input_ms=save, parse_ms=parse,
                write_csv_ms=write, total_until_csv_ms=total, response_body_bytes=len(r.content),
                selected=len(rows))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data-dir", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--repeats", type=int, default=8)
    a = p.parse_args()
    require(2 <= a.repeats <= 40, "use 2 a 40 repetições")
    repo = Path(__file__).resolve().parents[1]
    out = a.out.resolve()
    source = a.data_dir.resolve() / "enriched" / f"uf={UF}" / "data.parquet"
    snapshot = artifact(source)
    out.mkdir(mode=0o700)
    runtime = out / "runtime"
    partition = runtime / "enriched" / f"uf={UF}"
    partition.mkdir(parents=True)
    (partition / "data.parquet").symlink_to(source)
    for key in ("CAR_PARQUET_URI", "CAR_ASSESSMENT_DIR", "CAR_AUDIT_HMAC_KEY"):
        os.environ.pop(key, None)
    os.environ.update(CAR_DATA_DIR=str(runtime), CAR_DUCKDB_POOL_SIZE="1", CAR_DUCKDB_THREADS="2")

    from fastapi.responses import Response
    from fastapi.testclient import TestClient
    from sicar_datahub.api.main import app

    @app.get("/api/benchmark-local/pacote", include_in_schema=False)
    def complete_package():
        return Response(source.read_bytes(), media_type="application/vnd.apache.parquet")

    flows = {"package": package_flow, "prototype": prototype_flow}
    report = {
        "utc_started": stamp(), "head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip(),
        "source_file_sha256": {
            name: artifact(repo / name)["sha256"] for name in [
                "scripts/comparar_recorte_local.py", "scripts/validar_fluxo_oficial.py",
                "src/sicar_datahub/api/main.py", "src/sicar_datahub/api/routes_data.py",
                "src/sicar_datahub/engine/query.py", "src/sicar_datahub/engine/storage.py",
            ]
        },
        "snapshot": snapshot, "versions": {
            name: version(name) for name in ("duckdb", "pyarrow", "fastapi", "starlette", "httpx", "pandas")
        }, "python": platform.python_version(), "platform": platform.platform(),
        "parameters": PARAMS, "fields": FIELDS, "transport": "in-process ASGI, identity encoding",
        "samples": [],
    }
    final_hash = None
    setup = time.perf_counter()
    with TestClient(app) as client:
        report["engine_setup_ms_excluded"] = ms(setup)
        for i in range(a.repeats + 1):
            directory = out / f"pass-{i:02d}"
            directory.mkdir()
            order = list(flows) if i % 2 == 0 else list(reversed(flows))
            sample = {"index": i, "order": order}
            for name in order:
                sample[name] = flows[name](client, directory)
            # All verification is after the timed workload in both legs.
            left, right = [ (directory / f"{name}.csv").read_bytes()
                           for name in ("pacote", "prototipo") ]
            require(left == right, "campos, valores, ordem ou bytes do CSV divergem")
            require(artifact(directory / "pacote.parquet") == snapshot, "bytes do pacote divergem da fonte")
            result = {"bytes": len(left), "sha256": sha256(left).hexdigest(),
                      "records": sample["package"]["selected"]}
            if final_hash is None:
                final_hash = result
            require(result == final_hash, "CSV mudou entre repetições")
            if i:
                report["samples"].append(sample)
            else:
                report["warmup_excluded"] = sample

        listing = response(client, "/api/v1/imoveis", params=PARAMS).json()
        with (out / "pass-00" / "pacote.csv").open() as f:
            expected_ids = sorted(row["cod_imovel"] for row in csv.DictReader(f))
        require(listing["total_matched"] == len(expected_ids), "listagem não tem a mesma cardinalidade")
        require(sorted(row["cod_imovel"] for row in listing["items"]) == expected_ids,
                "listagem não tem os mesmos IDs")
    require(artifact(source) == snapshot, "snapshot mudou durante a medição")
    report["common_output"] = final_hash
    report["verified_each_pass"] = ["package bytes equal snapshot", "both CSVs identical byte for byte",
                                   "nonempty unique IDs below export limit"]
    report["listing_ids_and_total_verified"] = True
    report["summary"] = {}
    for name in flows:
        samples = [s[name] for s in report["samples"]]
        values = [s["total_until_csv_ms"] for s in samples]
        report["summary"][name] = {
            "response_body_bytes": samples[0]["response_body_bytes"],
            "total_min_ms": min(values), "total_median_ms": round(median(values), 2),
            "total_max_ms": max(values),
            "stage_medians_ms": {
                k.removesuffix("_ms"): round(median(s[k] for s in samples), 2)
                for k in samples[0] if k.endswith("_ms") and k != "total_until_csv_ms"
            },
        }
        require(all(s["response_body_bytes"] == samples[0]["response_body_bytes"] for s in samples),
                "tamanho de resposta variou")
    (out / "relatorio.json").write_text(json.dumps(report, indent=2) + "\n")
    print(out / "relatorio.json")


if __name__ == "__main__":
    main()
