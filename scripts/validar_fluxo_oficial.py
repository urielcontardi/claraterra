"""Recorte cadastral até CSV: controle local e, sob opt-in, pacote público WFS."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET

import duckdb
import httpx
import pyarrow
import pyarrow.parquet as pq
import shapely
from shapely.geometry import shape


WFS = "https://geoserver.car.gov.br/geoserver/sicar/wfs"
LAYER = "sicar:sicar_imoveis_ap"
UF, IBGE, STATUS, LIMIT = "AP", 1600055, "AT", 600
BBOX = (-52.05, 0.87, -51.93, 1.0)
SINCE, UNTIL = "2025-01-01T00:00:00Z", "2025-12-31T23:59:59Z"
PROJECTION = "cod_imovel,cod_municipio_ibge,status_imovel,data_atualizacao,geo_area_imovel"
WFS_CAP = 3 * 1024**2


def require(cond, message):
    if not cond:
        raise ValueError(message)


def ms(start):
    return round((time.perf_counter() - start) * 1000, 2)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def artifact(path: Path):
    return {"bytes": path.stat().st_size, "sha256": sha256(path.read_bytes()).hexdigest()}


def iso(s):
    dt = datetime.fromisoformat(s)
    require(dt.tzinfo is not None, "data sem fuso explícito")
    return dt


def failed_filters(status, updated, bounds):
    west, south, east, north = BBOX
    bbox_ok = (bounds is not None and bounds[2] >= west and bounds[0] <= east
               and bounds[3] >= south and bounds[1] <= north)
    checks = {"status": status == STATUS,
              "date": bool(updated and iso(SINCE) <= iso(updated) <= iso(UNTIL)),
              "bbox": bbox_ok}
    return tuple(k for k, ok in checks.items() if not ok)


def cohort_differences(source_ids, other_ids, other_cohort):
    counts = Counter()
    for code in set(source_ids) - set(other_ids):
        if code not in other_cohort:
            counts["missing_from_municipality"] += 1
        else:
            reasons = failed_filters(*other_cohort[code])
            require(reasons, "ID classificado incorretamente na comparação")
            counts["+".join(reasons)] += 1
    return dict(sorted(counts.items()))

def verify_unique(ids):
    require(all(isinstance(x, str) and x.startswith(f"{UF}-{IBGE}-") for x in ids),
            "código CAR ausente ou incompatível com UF/IBGE selecionados")
    require(len(set(ids)) == len(ids), "código CAR repetido no recorte")


def write_ids(path, ids):
    verify_unique(ids)
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["cod_imovel"])
        writer.writerows((r,) for r in sorted(ids))


def read_ids(body):
    return [r["cod_imovel"] for r in csv.DictReader(io.StringIO(body.decode("utf-8")))]


def control(source, out):
    # Cópia integral de um pacote previamente disponível; não é rede nem tamanho de I/O físico.
    task_start = start = time.perf_counter()
    package = out / "pacote-local-ap.parquet"
    package.write_bytes(source.read_bytes())
    copy_ms = ms(start)
    start = time.perf_counter()
    rows = pq.ParquetFile(package).read(columns=[
        "cod_imovel", "cod_municipio_ibge", "status_imovel", "data_atualizacao",
        "xmin", "ymin", "xmax", "ymax",
    ]).to_pylist()
    load_ms = ms(start)
    start = time.perf_counter()
    ids = []
    cohort = {}
    for r in rows:
        if r["cod_municipio_ibge"] != IBGE:
            continue
        code = r["cod_imovel"]
        require(code not in cohort, "código CAR repetido no pacote local municipal")
        b = (r["xmin"], r["ymin"], r["xmax"], r["ymax"])
        info = r["status_imovel"], r["data_atualizacao"], b if None not in b else None
        cohort[code] = info
        if not failed_filters(*info):
            ids.append(code)
    filter_ms = ms(start)
    start = time.perf_counter()
    result = out / "controle-ids.csv"
    write_ids(result, ids)
    write_ms = ms(start)
    task_ms = ms(task_start)
    return ids, cohort, {
        "source_records": len(rows), "municipality_records": len(cohort), "matched": len(ids),
        "task_until_csv_ms": task_ms,
        "copy_ms": copy_ms, "read_project_ms": load_ms, "filter_ms": filter_ms,
        "write_csv_ms": write_ms, "package": artifact(package), "ids_csv": artifact(result),
    }


def prototype(data_root, out, expected):
    # Usa a rota e middleware reais, mas sem TCP e sem escrever na árvore do produto.
    for key in ("CAR_PARQUET_URI", "CAR_ASSESSMENT_DIR", "CAR_AUDIT_HMAC_KEY"):
        os.environ.pop(key, None)
    work = out / "runtime"
    work.mkdir()
    (work / "enriched").symlink_to(data_root / "enriched", target_is_directory=True)
    os.environ.update(CAR_DATA_DIR=str(work), CAR_DUCKDB_POOL_SIZE="1", CAR_DUCKDB_THREADS="2")
    from fastapi.testclient import TestClient
    from sicar_datahub.api.main import app

    params = dict(uf=UF, cod_municipio_ibge=IBGE, status_imovel=STATUS,
                  bbox=",".join(map(str, BBOX)), updated_since=SINCE, updated_before=UNTIL, limit=LIMIT)
    require(0 < len(expected) < LIMIT, "controle vazio ou maior que o limite da exportação")

    setup = time.perf_counter()
    with TestClient(app) as client:
        setup_ms = ms(setup)
        start = time.perf_counter()
        r = client.get("/api/v1/export", params={**params, "format": "csv"},
                       headers={"Accept-Encoding": "identity"})
        r.raise_for_status()
        received_ms = ms(start)
        require(r.headers["content-type"].startswith("text/csv"), "export não é CSV")
        require(int(r.headers["X-CAR-ZeroLoad-Bytes"]) == len(r.content), "header de bytes diverge")
        native = out / "prototipo-nativo.csv"
        native.write_bytes(r.content)
        native_on_disk_ms = ms(start)
        ids = read_ids(native.read_bytes())
        path = out / "prototipo-ids.csv"
        write_ids(path, ids)
        canonical_on_disk_ms = ms(start)
        require(len(ids) == len(expected) and Counter(ids) == Counter(expected),
                "IDs do export divergem do controle independente")
        # Não afeta o tempo até o arquivo; afere também completude/paridade com a listagem.
        response = client.get("/api/v1/imoveis", params=params)
        response.raise_for_status()
        payload = response.json()
        require(payload["total_matched"] == len(expected), "listagem truncada ou quantidade divergente")
        require(Counter(row["cod_imovel"] for row in payload["items"]) == Counter(ids),
                "IDs da listagem divergem do arquivo")
    return {
        "engine_setup_ms_excluded": setup_ms,
        "export_asgi_response_ms": received_ms,
        "export_native_on_disk_ms": native_on_disk_ms,
        "export_canonical_on_disk_ms": canonical_on_disk_ms,
        "native_csv": artifact(native), "ids_csv": artifact(path), "matched": len(ids),
        "api_list_total_and_ids_equal": True,
    }


def request(client, params, max_bytes, probes):
    start = time.perf_counter()
    with client.stream("GET", WFS, params={
        "service": "WFS", "version": "2.0.0", "request": "GetFeature",
        "typeNames": LAYER, "CQL_FILTER": f"cod_municipio_ibge = {IBGE}", **params,
    }) as r:
        trace = {"url": str(r.url), "status": r.status_code, "headers": {
            k: v for k in ("content-type", "content-length", "content-encoding", "date",
                           "etag", "last-modified", "x-amzn-waf-action") if (v := r.headers.get(k))
        }, "header_ms": ms(start), "body_bytes_read": 0}
        probes.append(trace)
        r.raise_for_status()
        require(not r.headers.get("x-amzn-waf-action"), "WAF: interrompido")
        ct = r.headers.get("content-type", "").lower()
        require(("json" in ct if "outputFormat" in params else "xml" in ct),
                "resposta não é o tipo WFS esperado; interrompido")
        require(r.headers.get("content-encoding", "identity") == "identity", "esperava corpo sem compressão HTTP")
        if r.headers.get("content-length"):
            require(int(r.headers["content-length"]) <= max_bytes, "tamanho excede limite")
        body = bytearray()
        for chunk in r.iter_raw():
            trace["body_bytes_read"] += len(chunk)
            require(trace["body_bytes_read"] <= max_bytes, "tamanho excede limite")
            require(ms(start) <= 20_000, "limite de tempo total do corpo atingido")
            body.extend(chunk)
        trace["body_complete_ms"] = ms(start)
        return bytes(body)


def fetch_wfs(out, probes):
    start = time.perf_counter()
    with httpx.Client(timeout=12, follow_redirects=False, headers={"Accept-Encoding": "identity"}) as c:
        hits = request(c, {"resultType": "hits"}, 16 * 1024, probes)
        (out / "wfs-hits.xml").write_bytes(hits)
        root = ET.fromstring(hits)
        require(root.tag == "{http://www.opengis.net/wfs/2.0}FeatureCollection",
                "hits não é FeatureCollection WFS")
        size = int(root.attrib["numberMatched"])
        require(0 < size < LIMIT, "pacote WFS vazio ou acima do limite de carga")
        body = request(c, {"count": str(LIMIT), "outputFormat": "application/json",
                           "srsName": "urn:ogc:def:crs:OGC:1.3:CRS84", "propertyName": PROJECTION},
                       WFS_CAP, probes)
    path = out / "pacote-wfs.geojson"
    path.write_bytes(body)
    return path, size, root.attrib.get("timeStamp"), ms(start)


def filter_wfs(path, out, expected_package, task_start):
    start = time.perf_counter()
    data = json.loads(path.read_bytes())
    require(data["type"] == "FeatureCollection", "não é GeoJSON FeatureCollection")
    rows = data["features"]
    require(0 < len(rows) < LIMIT, "pacote vazio ou potencialmente truncado")
    require(all(data[k] == len(rows) for k in ("totalFeatures", "numberMatched", "numberReturned")
                if k in data), "GeoJSON truncado ou divergente")
    if expected_package is not None:
        require(len(rows) == expected_package, "quantidade mudou entre hits e resposta")
    parse_ms = ms(start)
    start = time.perf_counter()
    ids = []
    excluded_no_geom = 0
    cohort = {}
    for f in rows:
        p = f["properties"]
        require(p["cod_municipio_ibge"] == IBGE, "WFS desrespeitou o filtro de município")
        b = None
        if not f["geometry"]:
            excluded_no_geom += 1
        else:
            b = shape(f["geometry"]).bounds
            require(-60 < b[0] <= b[2] < -40 and -10 < b[1] <= b[3] < 10,
                    "bounds improváveis no AP: confira CRS e ordem dos eixos")
        code = p["cod_imovel"]
        require(code not in cohort, "código CAR repetido no pacote WFS")
        info = p["status_imovel"], p["data_atualizacao"], b
        cohort[code] = info
        if not failed_filters(*info):
            ids.append(code)
    filter_ms = ms(start)
    start = time.perf_counter()
    result = out / "oficial-wfs-ids.csv"
    write_ids(result, ids)
    write_ms = ms(start)
    task_ms = ms(task_start)
    return ids, cohort, {"matched": len(ids), "package_records": len(rows), "without_geom": excluded_no_geom,
                 "crs_reported": data.get("crs"), "response_timestamp": data.get("timeStamp"),
                 "parse_ms": parse_ms, "filter_ms": filter_ms, "write_csv_ms": write_ms,
                 "task_until_csv_ms": task_ms,
                 "package": artifact(path), "ids_csv": artifact(result)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data-dir", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, required=True, help="diretório que ainda não existe")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--wfs", action="store_true", help="1 hits + no máx. 1 GetFeature limitado, sem retry")
    mode.add_argument("--replay-wfs", type=Path, help="pacote GeoJSON recebido por --wfs; sem rede")
    a = p.parse_args()
    out, data_root = a.out.resolve(), a.data_dir.resolve()
    source = data_root / "enriched" / f"uf={UF}" / "data.parquet"
    require(source.is_file(), "partição AP inexistente")
    out.mkdir(mode=0o700)
    report = {
        "utc_started": stamp(),
        "versions": {"python": sys.version.split()[0], "duckdb": duckdb.__version__,
                     "pyarrow": pyarrow.__version__, "shapely": shapely.__version__, "httpx": httpx.__version__},
        "filters": {"uf": UF, "cod_municipio_ibge": IBGE, "status_imovel": STATUS, "bbox_xy": BBOX,
                    "updated_since_inclusive": SINCE, "updated_before_inclusive": UNTIL, "limit": LIMIT},
    }
    source_before = artifact(source)
    expected, local_cohort, report["local_package_control"] = control(source, out)
    report["local_prototype_asgi"] = prototype(data_root, out, expected)
    require(source_before == report["local_package_control"]["package"] == artifact(source),
            "partição mudou durante a execução")
    if a.wfs or a.replay_wfs:
        w = report["wfs"] = {"mode": "live" if a.wfs else "replay", "requests": []}
        try:
            start = time.perf_counter()
            if a.wfs:
                path, n_hits, hit_ts, acquisition_ms = fetch_wfs(out, w["requests"])
                w.update(hits=n_hits, hits_timestamp=hit_ts, preflight_download_save_ms=acquisition_ms)
            else:
                path, n_hits = a.replay_wfs, None
            other, wfs_cohort, stats = filter_wfs(path, out, n_hits, start)
            c, d = set(expected), set(other)
            w.update(stats, ids_compared_to_local={
                "shared": len(c & d), "local_only": len(c - d), "wfs_only": len(d - c), "equal": c == d,
                "municipality_ids_shared": len(local_cohort.keys() & wfs_cohort.keys()),
                "local_only_failed_wfs": cohort_differences(c, d, wfs_cohort),
                "wfs_only_failed_local": cohort_differences(d, c, local_cohort),
            })
        except (ValueError, ET.ParseError, httpx.HTTPError, KeyError, TypeError) as exc:
            # Não grave mensagens que podem incluir registros/corpos de terceiros.
            w.update(outcome="not_measured", error_type=type(exc).__name__,
                     reason=str(exc) if type(exc) is ValueError else None)
    (out / "relatorio.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(out / "relatorio.json")
    if report.get("wfs", {}).get("outcome") == "not_measured":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
