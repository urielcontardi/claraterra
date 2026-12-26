#!/usr/bin/env python3
"""Prova internacional UN DPGA — Ingestão REAL (Colômbia), GeoParquet 1.1 e DuckDB Spatial.

Baixa dados geoespaciais públicos oficiais e abertos (CC BY-SA 4.0) da República da
Colômbia diretamente das APIs REST sancionadas do governo colombiano:
  1. Agencia Nacional de Tierras (ANT) — Unidades Agrícolas Familiares (UAF)
  2. Parques Nacionales Naturales de Colombia (PNN) — RUNAP (Áreas Protegidas)
  3. Agencia Nacional de Tierras (ANT) — Resguardos Indígenas Formalizados

Converte todas as camadas para GeoParquet 1.1 (EPSG:4326, WKB, compressão ZSTD),
registra hashes SHA-256 e proveniência em data/dpg_international/manifest.json e
executa o cruzamento espacial real em DuckDB Spatial (projeção área equivalente
EPSG:6933) avaliado pelas regras declarativas de rules/international_eudr_demo.yaml,
utilizando o mesmo DuckDBPool do CAR-ZeroLoad (zero linhas alteradas em src/).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import shapely
import yaml
from pyproj import CRS, Transformer
from shapely import make_valid, to_wkb
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry

from sicar_datahub.engine.storage import DuckDBPool

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT_DIR = ROOT / "data" / "dpg_international"
DEFAULT_RULES_PATH = ROOT / "rules" / "international_eudr_demo.yaml"

WGS84_CRS = CRS.from_epsg(4326)
AREA_CRS = CRS.from_epsg(6933)
_TO_AREA = Transformer.from_crs(WGS84_CRS, AREA_CRS, always_xy=True)


@dataclass(frozen=True)
class SourceSpec:
    key: str
    filename: str
    title: str
    institution: str
    country: str
    license_name: str
    license_url: str
    catalog_url: str
    endpoint_url: str
    page_size: int
    max_allowable_offset: float
    geometry_precision: int = 6


COLOMBIA_SOURCES: tuple[SourceSpec, ...] = (
    SourceSpec(
        key="parcels",
        filename="colombia_parcels.parquet",
        title="Unidad Agrícola Familiar (UAF) — Unidades Físicas Homogêneas Rurais",
        institution="Agencia Nacional de Tierras (ANT — Gobierno de Colombia)",
        country="Colombia",
        license_name="CC BY-SA 4.0",
        license_url="https://creativecommons.org/licenses/by-sa/4.0/",
        catalog_url="https://www.arcgis.com/home/item.html?id=e69b4c3567704b7e8c80301ad36da98b",
        endpoint_url=(
            "https://utility.arcgis.com/usrsvcs/servers/e69b4c3567704b7e8c80301ad36da98b/"
            "rest/services/DatosAbiertos/Unidad_Agricola_Familiar/FeatureServer/0"
        ),
        page_size=2000,
        max_allowable_offset=0.0001,  # ~11 m generalization in WGS84 degrees
    ),
    SourceSpec(
        key="protected_areas",
        filename="colombia_protected_areas.parquet",
        title="RUNAP — Registro Único Nacional de Áreas Protegidas",
        institution="Parques Nacionales Naturales de Colombia (PNN) / MADS",
        country="Colombia",
        license_name="CC BY-SA 4.0",
        license_url="https://creativecommons.org/licenses/by-sa/4.0/",
        catalog_url="https://www.arcgis.com/home/item.html?id=620037873af947a591aec16b40eb027a",
        endpoint_url="https://mapas.parquesnacionales.gov.co/arcgis/rest/services/pnn/runap/FeatureServer/0",
        page_size=1000,
        max_allowable_offset=0.0002,  # ~22 m generalization in WGS84 degrees
    ),
    SourceSpec(
        key="indigenous_reserves",
        filename="colombia_indigenous_reserves.parquet",
        title="Resguardo Indígena Formalizado",
        institution="Agencia Nacional de Tierras (ANT — Gobierno de Colombia)",
        country="Colombia",
        license_name="CC BY-SA 4.0",
        license_url="https://creativecommons.org/licenses/by-sa/4.0/",
        catalog_url="https://www.arcgis.com/home/item.html?id=8944116ccfd34a7189c4bc44b8e19186",
        endpoint_url=(
            "https://utility.arcgis.com/usrsvcs/servers/8944116ccfd34a7189c4bc44b8e19186/"
            "rest/services/DatosAbiertos/Resguardo_Indigena_Formalizado/FeatureServer/0"
        ),
        page_size=2500,
        max_allowable_offset=0.0001,  # ~11 m generalization in WGS84 degrees
    ),
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_polygonal(geom: BaseGeometry) -> BaseGeometry | None:
    if geom is None or geom.is_empty:
        return None
    if not geom.is_valid:
        geom = make_valid(geom)
    if geom.geom_type in {"Polygon", "MultiPolygon"}:
        return geom
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type in {"Polygon", "MultiPolygon"} and not g.is_empty]
        if not polys:
            return None
        merged = shapely.union_all(polys)
        if merged.geom_type in {"Polygon", "MultiPolygon"} and not merged.is_empty:
            return merged
    return None


def _area_ha_epsg6933(geom: BaseGeometry) -> float:
    def _transform_coords(coords: np.ndarray) -> np.ndarray:
        x, y = _TO_AREA.transform(coords[:, 0], coords[:, 1])
        return np.column_stack((x, y))

    projected = shapely.transform(geom, _transform_coords)
    area_m2 = float(shapely.area(projected))
    if not np.isfinite(area_m2) or area_m2 <= 0:
        return 0.0
    return area_m2 / 10_000.0


def _morton_code(lon: float, lat: float) -> int:
    """Interleave quantized lon/lat bits for Parquet spatial locality (BBOX pushdown)."""
    nx = int(max(0, min(65535, round((lon + 180.0) / 360.0 * 65535.0))))
    ny = int(max(0, min(65535, round((lat + 90.0) / 180.0 * 65535.0))))
    code = 0
    for bit in range(16):
        code |= ((nx >> bit) & 1) << (2 * bit)
        code |= ((ny >> bit) & 1) << (2 * bit + 1)
    return code


def fetch_arcgis_geojson(spec: SourceSpec, client: httpx.Client) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    t0 = time.perf_counter()
    count_resp = client.get(
        f"{spec.endpoint_url}/query",
        params={"where": "1=1", "returnCountOnly": "true", "f": "json"},
        timeout=30.0,
    )
    count_resp.raise_for_status()
    expected_count = int(count_resp.json()["count"])

    features: list[dict[str, Any]] = []
    total_bytes = len(count_resp.content)
    pages = 0
    offset = 0

    while offset < expected_count:
        params = {
            "where": "1=1",
            "outFields": "*",
            "outSR": "4326",
            "geometryPrecision": str(spec.geometry_precision),
            "maxAllowableOffset": str(spec.max_allowable_offset),
            "resultOffset": str(offset),
            "resultRecordCount": str(spec.page_size),
            "f": "geojson",
        }
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                resp = client.get(f"{spec.endpoint_url}/query", params=params, timeout=90.0)
                resp.raise_for_status()
                payload = resp.json()
                break
            except Exception as exc:
                last_err = exc
                time.sleep(1.5 * (attempt + 1))
        else:
            raise RuntimeError(f"Failed fetching {spec.key} at offset {offset}: {last_err}")

        batch = payload.get("features") or []
        total_bytes += len(resp.content)
        pages += 1
        if not batch:
            break
        features.extend(batch)
        offset += len(batch)
        if len(batch) < spec.page_size:
            break

    elapsed_s = round(time.perf_counter() - t0, 2)
    stats = {
        "expected_server_count": expected_count,
        "fetched_features": len(features),
        "http_pages": pages,
        "http_bytes_transferred": total_bytes,
        "download_seconds": elapsed_s,
        "query_params": {
            "outSR": 4326,
            "geometryPrecision": spec.geometry_precision,
            "maxAllowableOffset": spec.max_allowable_offset,
        },
    }
    return features, stats


def _safe_str(val: Any) -> str:
    if val is None:
        return ""
    return str(val).strip()


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        out = float(val)
        return out if np.isfinite(out) else None
    except (TypeError, ValueError):
        return None


def _epoch_ms_to_iso(val: Any) -> str:
    if val is None or val == "":
        return ""
    try:
        ms = float(val)
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return _safe_str(val)


def write_geoparquet_11(rows: list[dict[str, Any]], out_path: Path, row_group_size: int = 1024) -> dict[str, Any]:
    """Sort spatially by Morton code and write GeoParquet 1.1 (EPSG:4326, WKB, ZSTD)."""
    if not rows:
        raise ValueError(f"No valid geometries to write for {out_path.name}")

    rows.sort(key=lambda r: r["morton"])

    # Compute dataset-wide bbox and geometry types for GeoParquet 1.1 metadata
    geom_types: set[str] = set()
    min_x = min(r["xmin"] for r in rows)
    min_y = min(r["ymin"] for r in rows)
    max_x = max(r["xmax"] for r in rows)
    max_y = max(r["ymax"] for r in rows)

    for r in rows:
        geom_types.add(r.pop("_geom_type"))

    columns: dict[str, list[Any]] = {k: [r[k] for r in rows] for k in rows[0].keys()}
    table = pa.table(columns)
    geo_meta = {
        "version": "1.1.0",
        "primary_column": "geometry",
        "columns": {
            "geometry": {
                "encoding": "WKB",
                "geometry_types": sorted(geom_types),
                "crs": WGS84_CRS.to_json_dict(),
                "bbox": [round(min_x, 6), round(min_y, 6), round(max_x, 6), round(max_y, 6)],
                "edges": "planar",
            }
        },
    }
    existing_meta = dict(table.schema.metadata or {})
    existing_meta[b"geo"] = json.dumps(geo_meta, ensure_ascii=False).encode("utf-8")
    table = table.replace_schema_metadata(existing_meta)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        table,
        out_path,
        compression="zstd",
        row_group_size=row_group_size,
        write_statistics=True,
    )
    return {
        "valid_features": len(rows),
        "parquet_bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "bbox_wgs84": [round(min_x, 6), round(min_y, 6), round(max_x, 6), round(max_y, 6)],
        "geometry_types": sorted(geom_types),
        "geoparquet_version": "1.1.0",
        "crs": "EPSG:4326",
        "compression": "ZSTD",
    }


def normalize_features(spec: SourceSpec, features: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int, int]:
    rows: list[dict[str, Any]] = []
    repaired = 0
    dropped = 0

    for idx, feat in enumerate(features, start=1):
        raw_geom = feat.get("geometry")
        props = feat.get("properties") or {}
        if not raw_geom:
            dropped += 1
            continue
        try:
            geom = shape(raw_geom)
        except Exception:
            dropped += 1
            continue

        was_valid = bool(geom.is_valid)
        clean = _extract_polygonal(geom)
        if clean is None or clean.is_empty:
            dropped += 1
            continue
        if not was_valid:
            repaired += 1

        minx, miny, maxx, maxy = clean.bounds
        if not all(np.isfinite([minx, miny, maxx, maxy])):
            dropped += 1
            continue
        area_ha = _area_ha_epsg6933(clean)
        if area_ha <= 1e-6:
            dropped += 1
            continue

        centroid = clean.representative_point()
        clon, clat = float(centroid.x), float(centroid.y)
        base = {
            "country_iso2": "CO",
            "area_ha": round(area_ha, 4),
            "xmin": round(float(minx), 6),
            "ymin": round(float(miny), 6),
            "xmax": round(float(maxx), 6),
            "ymax": round(float(maxy), 6),
            "centroid_lon": round(clon, 6),
            "centroid_lat": round(clat, 6),
            "morton": _morton_code(clon, clat),
            "geom_valid": True,
            "geometry": to_wkb(clean, output_dimension=2),
            "_geom_type": clean.geom_type,
        }

        if spec.key == "parcels":
            oid = props.get("OBJECTID") or feat.get("id") or idx
            cod_dane = _safe_str(props.get("Cod_Dane"))
            simb = _safe_str(props.get("simb_final"))
            row = {
                "parcel_id": f"CO-ANT-UAF-{oid}",
                "cod_dane": cod_dane,
                "departamento": _safe_str(props.get("Departamento")),
                "municipio": _safe_str(props.get("Municipio")),
                "uaf_min_ha": _safe_float(props.get("UAF_Min")),
                "uaf_max_ha": _safe_float(props.get("UAF_Max")),
                "calculo_uaf": _safe_str(props.get("Calculo_UAF")),
                "acto_administrativo": _safe_str(props.get("Acto_Administrativo")),
                "simb_final": simb,
                **base,
            }
        elif spec.key == "protected_areas":
            ap_id = props.get("ap_id") or props.get("objectid") or feat.get("id") or idx
            row = {
                "layer_id": f"CO-PNN-RUNAP-{ap_id}",
                "area_name": _safe_str(props.get("ap_nombre")),
                "category": _safe_str(props.get("ap_categoria")),
                "condicion": _safe_str(props.get("condicion")),
                "organizacion": _safe_str(props.get("organizacion")),
                "territorial": _safe_str(props.get("territorial")),
                "fecha_registro": _epoch_ms_to_iso(props.get("fecha_registro")),
                **base,
            }
        elif spec.key == "indigenous_reserves":
            rid = props.get("ID") or props.get("OBJECTID") or feat.get("id") or idx
            row = {
                "layer_id": f"CO-ANT-RESG-{rid}",
                "codigo_dane": _safe_str(props.get("CODIGO_DANE")),
                "reserve_name": _safe_str(props.get("NOMBRE")),
                "pueblo": _safe_str(props.get("PUEBLO")),
                "departamento_cod": _safe_str(props.get("DEPARTAMENTO")),
                "municipio_cod": _safe_str(props.get("MUNICIPIO")),
                "fecha_acto": _epoch_ms_to_iso(props.get("ULTIMA_FECHA_ACTO_ADMIN")),
                **base,
            }
        else:
            raise ValueError(f"Unknown source key: {spec.key}")

        rows.append(row)

    return rows, repaired, dropped


def run_duckdb_eudr_screening(out_dir: Path, rules_path: Path) -> dict[str, Any]:
    """Executa cruzamento espacial real em DuckDB Spatial (EPSG:6933) guiado pelo YAML."""
    rules = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    rules_sha256 = sha256_file(rules_path)

    parcels_path = out_dir / rules["datasets"]["parcels"]["file"]
    runap_path = out_dir / rules["datasets"]["impediment_sources"]["runap_protected_areas"]["file"]
    resg_path = out_dir / rules["datasets"]["impediment_sources"]["ant_indigenous_reserves"]["file"]

    sliver_cfg = rules["border_sliver_threshold"]
    sliver_max_ha = float(sliver_cfg["max_area_ha"])
    sliver_max_pct = float(sliver_cfg["max_pct"])
    min_area_m2 = float(rules["spatial_config"]["min_intersection_area_m2"])
    storage_crs = str(rules["spatial_config"]["storage_crs"])
    area_crs = str(rules["spatial_config"]["area_crs"])

    # Reutiliza exatamente o mesmo DuckDBPool do CAR-ZeroLoad (zero linhas alteradas em src/!)
    pool = DuckDBPool(remote=None, size=2, threads=4)
    try:
        with pool.connection() as con:
            total_parcels = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{parcels_path}')").fetchone()[0])
            total_runap = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{runap_path}')").fetchone()[0])
            total_resg = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{resg_path}')").fetchone()[0])
            total_area_ha = float(
                con.execute(f"SELECT ROUND(SUM(area_ha), 2) FROM read_parquet('{parcels_path}')").fetchone()[0]
            )

            # 1. Full national spatial crossing in DuckDB Spatial (EPSG:6933)
            # Uses BBOX pre-filter on Parquet min/max columns + ST_Intersects + ST_Intersection + ST_Transform(EPSG:6933)
            t_full_0 = time.perf_counter()
            layer_results: dict[str, dict[str, tuple[int, float, float]]] = {}

            for layer_key, layer_path in (
                ("runap_protected_areas", runap_path),
                ("ant_indigenous_reserves", resg_path),
            ):
                sql_layer = f"""
                    WITH candidates AS (
                        SELECT
                            p.parcel_id,
                            p.area_ha AS parcel_area_ha,
                            l.layer_id,
                            ST_Intersection(p.geometry, l.geometry) AS inter_geom
                        FROM read_parquet('{parcels_path}') p
                        JOIN read_parquet('{layer_path}') l
                          ON p.xmax >= l.xmin
                         AND p.xmin <= l.xmax
                         AND p.ymax >= l.ymin
                         AND p.ymin <= l.ymax
                         AND ST_Intersects(p.geometry, l.geometry)
                    ),
                    measured AS (
                        SELECT
                            parcel_id,
                            parcel_area_ha,
                            layer_id,
                            ST_Area(
                                ST_Transform(inter_geom, '{storage_crs}', '{area_crs}', always_xy := true)
                            ) AS inter_m2
                        FROM candidates
                        WHERE NOT ST_IsEmpty(inter_geom)
                    )
                    SELECT
                        parcel_id,
                        COUNT(DISTINCT layer_id) AS hit_count,
                        ROUND(SUM(inter_m2) / 10000.0, 6) AS inter_ha,
                        LEAST(100.0, ROUND(100.0 * (SUM(inter_m2) / 10000.0) / NULLIF(MAX(parcel_area_ha), 0), 6)) AS inter_pct
                    FROM measured
                    WHERE inter_m2 > {min_area_m2}
                    GROUP BY parcel_id
                """
                rows = con.execute(sql_layer).fetchall()
                layer_results[layer_key] = {
                    str(r[0]): (int(r[1]), float(r[2]), float(r[3])) for r in rows
                }

            full_national_ms = round((time.perf_counter() - t_full_0) * 1000.0, 2)

            # Evaluate every parcel deterministically against YAML Rule-as-Code thresholds
            parcel_meta_rows = con.execute(
                f"SELECT parcel_id, departamento, municipio, area_ha, geom_valid FROM read_parquet('{parcels_path}')"
            ).fetchall()

            def _classify_layer(inter_ha: float, inter_pct: float) -> str:
                if inter_ha < sliver_max_ha and inter_pct < sliver_max_pct:
                    return str(sliver_cfg["sliver_classification"])
                return str(sliver_cfg["material_classification"])

            counts = {
                "elegivel_pre_triagem_eudr": 0,
                "alerta_borda_revisao": 0,
                "impedimento_material": 0,
            }
            layer_summary = {
                "runap_protected_areas": {"total_hits": 0, "material_hits": 0, "sliver_hits": 0, "overlap_area_ha": 0.0},
                "ant_indigenous_reserves": {"total_hits": 0, "material_hits": 0, "sliver_hits": 0, "overlap_area_ha": 0.0},
            }
            dept_stats: dict[str, dict[str, int]] = {}
            sample_material: list[dict[str, Any]] = []
            sample_clean: list[dict[str, Any]] = []
            sample_sliver: list[dict[str, Any]] = []

            for parcel_id, depto, muni, area_ha, geom_valid in parcel_meta_rows:
                pid = str(parcel_id)
                d_key = str(depto or "Desconhecido")
                d_entry = dept_stats.setdefault(
                    d_key, {"total": 0, "elegivel_pre_triagem_eudr": 0, "alerta_borda_revisao": 0, "impedimento_material": 0}
                )
                d_entry["total"] += 1

                r_hit = layer_results["runap_protected_areas"].get(pid)
                i_hit = layer_results["ant_indigenous_reserves"].get(pid)

                statuses: list[str] = []
                if r_hit is not None:
                    c = _classify_layer(r_hit[1], r_hit[2])
                    statuses.append(c)
                    layer_summary["runap_protected_areas"]["total_hits"] += 1
                    layer_summary["runap_protected_areas"]["overlap_area_ha"] += r_hit[1]
                    if c == sliver_cfg["material_classification"]:
                        layer_summary["runap_protected_areas"]["material_hits"] += 1
                    else:
                        layer_summary["runap_protected_areas"]["sliver_hits"] += 1

                if i_hit is not None:
                    c = _classify_layer(i_hit[1], i_hit[2])
                    statuses.append(c)
                    layer_summary["ant_indigenous_reserves"]["total_hits"] += 1
                    layer_summary["ant_indigenous_reserves"]["overlap_area_ha"] += i_hit[1]
                    if c == sliver_cfg["material_classification"]:
                        layer_summary["ant_indigenous_reserves"]["material_hits"] += 1
                    else:
                        layer_summary["ant_indigenous_reserves"]["sliver_hits"] += 1

                if not geom_valid or sliver_cfg["material_classification"] in statuses:
                    final_status = "impedimento_material"
                    if len(sample_material) < 5:
                        sample_material.append({
                            "parcel_id": pid,
                            "departamento": d_key,
                            "municipio": str(muni),
                            "area_ha": float(area_ha),
                            "runap_overlap_ha": r_hit[1] if r_hit else 0.0,
                            "runap_overlap_pct": r_hit[2] if r_hit else 0.0,
                            "indigenous_overlap_ha": i_hit[1] if i_hit else 0.0,
                            "indigenous_overlap_pct": i_hit[2] if i_hit else 0.0,
                            "classification": final_status,
                        })
                elif sliver_cfg["sliver_classification"] in statuses:
                    final_status = "alerta_borda_revisao"
                    if len(sample_sliver) < 5:
                        sample_sliver.append({
                            "parcel_id": pid,
                            "departamento": d_key,
                            "municipio": str(muni),
                            "area_ha": float(area_ha),
                            "runap_overlap_ha": r_hit[1] if r_hit else 0.0,
                            "indigenous_overlap_ha": i_hit[1] if i_hit else 0.0,
                            "classification": final_status,
                        })
                else:
                    final_status = "elegivel_pre_triagem_eudr"
                    if len(sample_clean) < 5:
                        sample_clean.append({
                            "parcel_id": pid,
                            "departamento": d_key,
                            "municipio": str(muni),
                            "area_ha": float(area_ha),
                            "classification": final_status,
                        })

                counts[final_status] += 1
                d_entry[final_status] += 1

            for k in layer_summary:
                layer_summary[k]["overlap_area_ha"] = round(layer_summary[k]["overlap_area_ha"], 2)

            # 2. Real-time DuckDB Spatial latency benchmarks (< 100 ms):
            # Benchmark A: Regional BBOX + ST_Intersects screening (Caquetá Amazonian arc: -76.0, 0.5, -74.5, 2.0)
            bbox_query = f"""
                SELECT
                    p.parcel_id,
                    p.departamento,
                    p.municipio,
                    p.area_ha,
                    COUNT(DISTINCT r.layer_id) AS runap_hits
                FROM read_parquet('{parcels_path}') p
                LEFT JOIN read_parquet('{runap_path}') r
                  ON p.xmax >= r.xmin AND p.xmin <= r.xmax
                 AND p.ymax >= r.ymin AND p.ymin <= r.ymax
                 AND ST_Intersects(p.geometry, r.geometry)
                WHERE p.xmax >= -76.0 AND p.xmin <= -74.5
                  AND p.ymax >= 0.5   AND p.ymin <= 2.0
                GROUP BY p.parcel_id, p.departamento, p.municipio, p.area_ha
            """
            # Warmup 1 run, then measure 10 runs
            bbox_rows = con.execute(bbox_query).fetchall()
            bbox_times_ms: list[float] = []
            for _ in range(10):
                t0 = time.perf_counter()
                con.execute(bbox_query).fetchall()
                bbox_times_ms.append((time.perf_counter() - t0) * 1000.0)

            # Benchmark B: Single-parcel real-time EUDR compliance check (EPSG:6933 exact overlap area)
            probe_parcel = sample_material[0]["parcel_id"] if sample_material else parcel_meta_rows[0][0]
            single_query = f"""
                WITH target AS (
                    SELECT parcel_id, departamento, municipio, area_ha, xmin, ymin, xmax, ymax, geometry
                    FROM read_parquet('{parcels_path}')
                    WHERE parcel_id = ?
                )
                SELECT
                    t.parcel_id,
                    t.area_ha,
                    COALESCE((
                        SELECT SUM(ST_Area(ST_Transform(ST_Intersection(t.geometry, r.geometry), '{storage_crs}', '{area_crs}', always_xy := true))) / 10000.0
                        FROM read_parquet('{runap_path}') r
                        WHERE t.xmax >= r.xmin AND t.xmin <= r.xmax
                          AND t.ymax >= r.ymin AND t.ymin <= r.ymax
                          AND ST_Intersects(t.geometry, r.geometry)
                    ), 0.0) AS runap_overlap_ha,
                    COALESCE((
                        SELECT SUM(ST_Area(ST_Transform(ST_Intersection(t.geometry, i.geometry), '{storage_crs}', '{area_crs}', always_xy := true))) / 10000.0
                        FROM read_parquet('{resg_path}') i
                        WHERE t.xmax >= i.xmin AND t.xmin <= i.xmax
                          AND t.ymax >= i.ymin AND t.ymin <= i.ymax
                          AND ST_Intersects(t.geometry, i.geometry)
                    ), 0.0) AS indigenous_overlap_ha
                FROM target t
            """
            single_res = con.execute(single_query, [probe_parcel]).fetchone()
            single_times_ms: list[float] = []
            for _ in range(10):
                t0 = time.perf_counter()
                con.execute(single_query, [probe_parcel]).fetchone()
                single_times_ms.append((time.perf_counter() - t0) * 1000.0)

            # Benchmark C: Point-in-polygon lookup + simultaneous RUNAP & Resguardo check (EPSG:4326 -> EPSG:6933)
            probe_coord = con.execute(
                f"SELECT centroid_lon, centroid_lat FROM read_parquet('{parcels_path}') WHERE parcel_id = ?",
                [probe_parcel],
            ).fetchone()
            probe_lon, probe_lat = float(probe_coord[0]), float(probe_coord[1])
            pip_query = f"""
                WITH hit AS (
                    SELECT parcel_id, departamento, municipio, area_ha, xmin, ymin, xmax, ymax, geometry
                    FROM read_parquet('{parcels_path}')
                    WHERE xmin <= ? AND xmax >= ? AND ymin <= ? AND ymax >= ?
                      AND ST_Contains(geometry, ST_Point(?, ?))
                    LIMIT 1
                )
                SELECT
                    h.parcel_id,
                    h.departamento,
                    h.municipio,
                    h.area_ha,
                    (SELECT COUNT(*) FROM read_parquet('{runap_path}') r
                     WHERE h.xmax >= r.xmin AND h.xmin <= r.xmax
                       AND h.ymax >= r.ymin AND h.ymin <= r.ymax
                       AND ST_Intersects(h.geometry, r.geometry)) AS runap_hits,
                    (SELECT COUNT(*) FROM read_parquet('{resg_path}') i
                     WHERE h.xmax >= i.xmin AND h.xmin <= i.xmax
                       AND h.ymax >= i.ymin AND h.ymin <= i.ymax
                       AND ST_Intersects(h.geometry, i.geometry)) AS indigenous_hits
                FROM hit h
            """
            pip_params = [probe_lon, probe_lon, probe_lat, probe_lat, probe_lon, probe_lat]
            pip_res = con.execute(pip_query, pip_params).fetchone()
            pip_times_ms: list[float] = []
            for _ in range(10):
                t0 = time.perf_counter()
                con.execute(pip_query, pip_params).fetchone()
                pip_times_ms.append((time.perf_counter() - t0) * 1000.0)

    finally:
        pool.close()

    top_depts = sorted(
        [{"departamento": k, **v} for k, v in dept_stats.items()],
        key=lambda x: -x["total"],
    )[:12]

    return {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "country": "Colombia",
        "country_iso2": "CO",
        "rule_id": rules["rule_id"],
        "rule_version": rules["version"],
        "jurisdiction": rules["jurisdiction"],
        "cutoff_date": rules["cutoff_date"],
        "rules_file": str(rules_path.relative_to(ROOT)),
        "rules_sha256": rules_sha256,
        "engine": {
            "query_engine": "sicar_datahub.engine.storage.DuckDBPool (unchanged)",
            "engine_code_lines_changed": 0,
            "storage_format": "GeoParquet 1.1 (EPSG:4326, WKB, ZSTD)",
            "area_projection": area_crs,
        },
        "dataset_counts": {
            "parcels_analyzed": total_parcels,
            "parcels_total_area_ha": total_area_ha,
            "protected_areas_runap": total_runap,
            "indigenous_reserves_ant": total_resg,
        },
        "eudr_screening_summary": {
            **counts,
            "elegivel_pct": round(100.0 * counts["elegivel_pre_triagem_eudr"] / max(1, total_parcels), 2),
            "alerta_borda_pct": round(100.0 * counts["alerta_borda_revisao"] / max(1, total_parcels), 2),
            "impedimento_material_pct": round(100.0 * counts["impedimento_material"] / max(1, total_parcels), 2),
            "layers": layer_summary,
        },
        "latency_benchmarks_ms": {
            "full_national_crossing_ms": full_national_ms,
            "regional_bbox_caqueta_spatial_join": {
                "bbox_wgs84": [-76.0, 0.5, -74.5, 2.0],
                "matched_parcels": len(bbox_rows),
                "runs": len(bbox_times_ms),
                "p50_ms": round(statistics.median(bbox_times_ms), 2),
                "min_ms": round(min(bbox_times_ms), 2),
                "max_ms": round(max(bbox_times_ms), 2),
            },
            "single_parcel_eudr_check_epsg6933": {
                "parcel_id": str(probe_parcel),
                "runap_overlap_ha": round(float(single_res[2]), 6) if single_res else 0.0,
                "indigenous_overlap_ha": round(float(single_res[3]), 6) if single_res else 0.0,
                "runs": len(single_times_ms),
                "p50_ms": round(statistics.median(single_times_ms), 2),
                "min_ms": round(min(single_times_ms), 2),
                "max_ms": round(max(single_times_ms), 2),
            },
            "point_in_polygon_eudr_check": {
                "lon": probe_lon,
                "lat": probe_lat,
                "matched_parcel_id": str(pip_res[0]) if pip_res else None,
                "runap_hits": int(pip_res[4]) if pip_res else 0,
                "indigenous_hits": int(pip_res[5]) if pip_res else 0,
                "runs": len(pip_times_ms),
                "p50_ms": round(statistics.median(pip_times_ms), 2),
                "min_ms": round(min(pip_times_ms), 2),
                "max_ms": round(max(pip_times_ms), 2),
            },
        },
        "top_departments": top_depts,
        "samples": {
            "impedimento_material": sample_material,
            "alerta_borda_revisao": sample_sliver,
            "elegivel_pre_triagem_eudr": sample_clean,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="UN DPGA International Proof (Colombia) — Fetch & DuckDB EUDR Screening")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES_PATH)
    parser.add_argument("--offline", action="store_true", help="Skip download and re-run DuckDB spatial screening on local GeoParquet")
    args = parser.parse_args()

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    if not args.offline:
        manifest_datasets: dict[str, Any] = {}
        with httpx.Client(follow_redirects=True, headers={"User-Agent": "CAR-ZeroLoad-DPG-Proof/1.0"}) as client:
            for spec in COLOMBIA_SOURCES:
                print(f"[FETCH] {spec.key}: {spec.title} ({spec.institution}) ...")
                features, fetch_stats = fetch_arcgis_geojson(spec, client)
                rows, repaired, dropped = normalize_features(spec, features)
                out_path = out_dir / spec.filename
                pq_stats = write_geoparquet_11(rows, out_path)
                print(
                    f"  -> {spec.filename}: {pq_stats['valid_features']} valid polygons "
                    f"({repaired} repaired, {dropped} dropped), "
                    f"{pq_stats['parquet_bytes'] / (1024 * 1024):.2f} MiB ZSTD, "
                    f"sha256={pq_stats['sha256'][:12]}..."
                )
                manifest_datasets[spec.key] = {
                    "filename": spec.filename,
                    "title": spec.title,
                    "institution": spec.institution,
                    "country": spec.country,
                    "license": spec.license_name,
                    "license_url": spec.license_url,
                    "catalog_url": spec.catalog_url,
                    "official_endpoint_url": spec.endpoint_url,
                    "repaired_geometries": repaired,
                    "dropped_geometries": dropped,
                    **fetch_stats,
                    **pq_stats,
                }

        total_parquet_bytes = sum(d["parquet_bytes"] for d in manifest_datasets.values())
        manifest = {
            "schema_version": "1.0.0",
            "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "country": "Colombia",
            "country_iso2": "CO",
            "dpg_purpose": "Provar portabilidade internacional UN DPGA do motor CAR-ZeroLoad (GeoParquet 1.1 + DuckDB Spatial + Rule-as-Code) fora do Brasil sem alteração de código.",
            "area_crs": "EPSG:6933",
            "storage_crs": "EPSG:4326",
            "total_parquet_bytes": total_parquet_bytes,
            "total_parquet_mib": round(total_parquet_bytes / (1024 * 1024), 2),
            "datasets": manifest_datasets,
        }
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[MANIFEST] Saved {out_dir / 'manifest.json'} (total {manifest['total_parquet_mib']} MiB)")

    print("[SCREENING] Running DuckDB Spatial (EPSG:6933) EUDR screening with Rule-as-Code YAML ...")
    results = run_duckdb_eudr_screening(out_dir, args.rules)
    (out_dir / "demo_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[DONE] Saved {out_dir / 'demo_results.json'}")
    print(json.dumps({
        "dataset_counts": results["dataset_counts"],
        "eudr_screening_summary": results["eudr_screening_summary"],
        "latency_benchmarks_ms": results["latency_benchmarks_ms"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
