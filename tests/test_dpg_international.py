"""Testes automatizados da prova internacional UN DPGA (Colômbia — GeoParquet 1.1 + DuckDB + YAML)."""

from __future__ import annotations

import hashlib
import json
import statistics
import time
from pathlib import Path

import pyarrow.parquet as pq
import pytest
import yaml

from sicar_datahub.engine.storage import DuckDBPool

ROOT = Path(__file__).resolve().parents[1]
DPG_DIR = ROOT / "data" / "dpg_international"
MANIFEST_PATH = DPG_DIR / "manifest.json"
RESULTS_PATH = DPG_DIR / "demo_results.json"
RULES_PATH = ROOT / "rules" / "international_eudr_demo.yaml"
PROOF_DOC_PATH = ROOT / "docs" / "dpg_international_proof.md"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def test_dpg_artifacts_and_manifest_integrity() -> None:
    assert MANIFEST_PATH.is_file(), "manifest.json ausente em data/dpg_international/"
    assert RESULTS_PATH.is_file(), "demo_results.json ausente em data/dpg_international/"
    assert RULES_PATH.is_file(), "rules/international_eudr_demo.yaml ausente"
    assert PROOF_DOC_PATH.is_file(), "docs/dpg_international_proof.md ausente"

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["country"] == "Colombia"
    assert manifest["country_iso2"] == "CO"
    assert manifest["storage_crs"] == "EPSG:4326"
    assert manifest["area_crs"] == "EPSG:6933"
    assert manifest["total_parquet_bytes"] < 100 * 1024 * 1024  # < 100 MiB

    datasets = manifest["datasets"]
    assert {"parcels", "protected_areas", "indigenous_reserves"} <= set(datasets.keys())

    for key, info in datasets.items():
        pq_path = DPG_DIR / info["filename"]
        assert pq_path.is_file(), f"Parquet ausente para {key}: {pq_path}"
        assert pq_path.stat().st_size == info["parquet_bytes"]
        assert _sha256(pq_path) == info["sha256"], f"SHA-256 divergente em {pq_path.name}"
        assert info["license"] == "CC BY-SA 4.0"
        assert info["official_endpoint_url"].startswith("https://")
        assert info["geoparquet_version"] == "1.1.0"
        assert info["crs"] == "EPSG:4326"
        assert info["compression"] == "ZSTD"

        # Validate GeoParquet 1.1 metadata and ZSTD compression directly from Parquet footer
        pf = pq.ParquetFile(pq_path)
        assert pf.metadata.num_rows == info["valid_features"]
        assert pf.metadata.row_group(0).column(0).compression.upper() == "ZSTD"
        raw_geo = (pf.schema_arrow.metadata or {}).get(b"geo")
        assert raw_geo is not None, f"Metadado GeoParquet b'geo' ausente em {pq_path.name}"
        geo_meta = json.loads(raw_geo)
        assert geo_meta["version"] == "1.1.0"
        assert geo_meta["primary_column"] == "geometry"
        col_meta = geo_meta["columns"]["geometry"]
        assert col_meta["encoding"] == "WKB"
        assert col_meta["crs"]["id"] == {"authority": "EPSG", "code": 4326}

    assert datasets["parcels"]["valid_features"] >= 500
    assert datasets["protected_areas"]["valid_features"] >= 1000
    assert datasets["indigenous_reserves"]["valid_features"] >= 500


def test_international_eudr_yaml_contract() -> None:
    rules = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))

    assert rules["rule_id"] == "CO_EUDR_DPG_DEMO"
    assert rules["jurisdiction"] == "CO-EUDR"
    assert rules["country_iso2"] == "CO"
    assert rules["cutoff_date"] == "2020-12-31"
    assert rules["spatial_config"]["storage_crs"] == "EPSG:4326"
    assert rules["spatial_config"]["area_crs"] == "EPSG:6933"

    sliver = rules["border_sliver_threshold"]
    assert sliver["max_area_ha"] == pytest.approx(0.5)
    assert sliver["max_pct"] == pytest.approx(1.0)
    assert sliver["operator"] == "and"

    traces = rules["traces_nt_geometry_rules"]
    assert traces["required_crs"] == "EPSG:4326"
    assert traces["min_coordinate_decimals"] >= 6
    assert traces["default_producer_country"] == "CO"

    assert results["rules_sha256"] == _sha256(RULES_PATH)
    assert results["engine"]["engine_code_lines_changed"] == 0
    summary = results["eudr_screening_summary"]
    total = results["dataset_counts"]["parcels_analyzed"]
    assert (
        summary["elegivel_pre_triagem_eudr"]
        + summary["alerta_borda_revisao"]
        + summary["impedimento_material"]
        == total
    )
    assert summary["elegivel_pre_triagem_eudr"] > 0
    assert summary["impedimento_material"] > 0
    assert summary["alerta_borda_revisao"] > 0


def test_duckdb_spatial_international_query_under_100ms() -> None:
    """Executa query espacial real em DuckDB Spatial (EPSG:6933) sobre a Colômbia em < 100 ms."""
    rules = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))

    parcels_path = DPG_DIR / rules["datasets"]["parcels"]["file"]
    runap_path = DPG_DIR / rules["datasets"]["impediment_sources"]["runap_protected_areas"]["file"]
    resg_path = DPG_DIR / rules["datasets"]["impediment_sources"]["ant_indigenous_reserves"]["file"]
    probe_parcel = results["latency_benchmarks_ms"]["single_parcel_eudr_check_epsg6933"]["parcel_id"]

    sql = f"""
        WITH target AS (
            SELECT parcel_id, departamento, municipio, area_ha, xmin, ymin, xmax, ymax, geometry
            FROM read_parquet('{parcels_path}')
            WHERE parcel_id = ?
        )
        SELECT
            t.parcel_id,
            t.departamento,
            t.area_ha,
            COALESCE((
                SELECT SUM(
                    ST_Area(ST_Transform(ST_Intersection(t.geometry, r.geometry), 'EPSG:4326', 'EPSG:6933', always_xy := true))
                ) / 10000.0
                FROM read_parquet('{runap_path}') r
                WHERE t.xmax >= r.xmin AND t.xmin <= r.xmax
                  AND t.ymax >= r.ymin AND t.ymin <= r.ymax
                  AND ST_Intersects(t.geometry, r.geometry)
            ), 0.0) AS runap_overlap_ha,
            COALESCE((
                SELECT SUM(
                    ST_Area(ST_Transform(ST_Intersection(t.geometry, i.geometry), 'EPSG:4326', 'EPSG:6933', always_xy := true))
                ) / 10000.0
                FROM read_parquet('{resg_path}') i
                WHERE t.xmax >= i.xmin AND t.xmin <= i.xmax
                  AND t.ymax >= i.ymin AND t.ymin <= i.ymax
                  AND ST_Intersects(t.geometry, i.geometry)
            ), 0.0) AS indigenous_overlap_ha
        FROM target t
    """

    pool = DuckDBPool(remote=None, size=1, threads=4)
    try:
        with pool.connection() as con:
            # Warmup query (loads Parquet metadata / DuckDB Spatial)
            warm = con.execute(sql, [probe_parcel]).fetchone()
            assert warm is not None
            assert warm[0] == probe_parcel
            assert warm[1] == "Amazonas"
            assert float(warm[2]) > 0.0
            assert float(warm[3]) > 0.0  # Real RUNAP intersection in Leticia, Amazonas
            assert float(warm[4]) > 0.0  # Real Indigenous Reserve intersection in Leticia, Amazonas

            timings_ms: list[float] = []
            for _ in range(5):
                t0 = time.perf_counter()
                row = con.execute(sql, [probe_parcel]).fetchone()
                timings_ms.append((time.perf_counter() - t0) * 1000.0)
                assert row == warm
    finally:
        pool.close()

    median_ms = statistics.median(timings_ms)
    assert median_ms < 100.0, f"Consulta espacial DuckDB (EPSG:6933) excedeu 100 ms: p50={median_ms:.2f} ms"
