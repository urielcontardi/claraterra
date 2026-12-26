"""Automated validation suite for National Sidecar Assessment v2 (27 UFs x 7 federal layers)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

import duckdb
import pyarrow.parquet as pq
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSESSMENT_DIR = ROOT_DIR / "data" / "assessment_v2"
SOURCES_DIR = ASSESSMENT_DIR / "sources"
MANIFEST_PATH = ASSESSMENT_DIR / "manifest_v2.json"

EXPECTED_UFS = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO",
    "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
    "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
]
EXPECTED_TOTAL_IMOVEIS = 8_453_552

THEMES = (
    "ibama",
    "funai_ti",
    "icmbio_uc",
    "quilombola",
    "cnfp_b",
    "prodes_2019",
    "prodes_2021",
    "sinaflor_asv",
)

VALID_THEME_STATUSES = {"intersecao", "sem_intersecao", "nao_avaliado"}
VALID_ASV_STATUSES = {
    "nao_aplicavel",
    "asv_federal_publicada",
    "sobreposicao_parcial_revisao_humana",
    "sem_poligono_federal_conferencia_estadual",
    "nao_avaliado",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@pytest.fixture(scope="module")
def manifest() -> dict:
    assert MANIFEST_PATH.is_file(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text())


def test_all_27_ufs_exist_and_total_exact_8453552_rows(manifest: dict) -> None:
    found_ufs = sorted(
        p.name.split("=", 1)[1]
        for p in ASSESSMENT_DIR.glob("uf=*")
        if p.is_dir() and (p / "data.parquet").is_file()
    )
    assert found_ufs == EXPECTED_UFS

    total_rows = 0
    for uf in EXPECTED_UFS:
        pf = pq.ParquetFile(ASSESSMENT_DIR / f"uf={uf}" / "data.parquet")
        n = pf.metadata.num_rows
        assert n == manifest["ufs"][uf]["rows"], f"Row count mismatch in manifest for {uf}"
        total_rows += n

    assert total_rows == EXPECTED_TOTAL_IMOVEIS
    assert manifest["total_imoveis"] == EXPECTED_TOTAL_IMOVEIS
    assert manifest["ufs_count"] == 27


def test_manifest_provenance_and_sha256_integrity(manifest: dict) -> None:
    assert manifest["schema_version"] == 2
    assert manifest["area_crs"] == "EPSG:6933"
    assert "generated_at_utc" in manifest
    assert manifest["total_elapsed_seconds"] > 0

    sources = manifest["sources"]
    assert len(sources) == 7
    covered_sources = [k for k, v in sources.items() if v.get("coverage") == "coberto"]
    # Minimum mandatory layers must be covered
    for req in ("ibama_embargo", "funai_ti", "icmbio_uc", "inpe_prodes"):
        assert req in covered_sources, f"Required federal source {req} not covered"

    for name, meta in sources.items():
        assert meta["coverage"] in {"coberto", "nao_coberto"}
        assert "retrieved_at_utc" in meta
        if meta["coverage"] == "coberto":
            src_file = SOURCES_DIR / meta["file"]
            assert src_file.is_file(), f"Missing source GeoParquet: {src_file}"
            assert len(meta["sha256"]) == 64
            assert _sha256(src_file) == meta["sha256"], f"SHA-256 mismatch for source {name}"
            assert meta["features"] > 0

    # Verify a sample of UF partition SHA-256 checksums (DF, MT, RR)
    for uf in ("DF", "MT", "RR"):
        uf_file = ASSESSMENT_DIR / f"uf={uf}" / "data.parquet"
        assert _sha256(uf_file) == manifest["ufs"][uf]["sha256"]


def test_schema_no_geometry_and_sorted_by_cod_imovel() -> None:
    expected_cols = ["cod_imovel", "uf", "area_imovel_eq_ha"]
    for t in THEMES:
        expected_cols.extend([f"{t}_status", f"{t}_count", f"{t}_area_ha", f"{t}_pct"])
    expected_cols.append("asv_reconciliation_status")

    for uf in EXPECTED_UFS:
        pf = pq.ParquetFile(ASSESSMENT_DIR / f"uf={uf}" / "data.parquet")
        cols = pf.schema_arrow.names
        assert cols == expected_cols, f"Schema mismatch for {uf}"
        assert "geometry" not in cols

    # Verify strict ascending sort by cod_imovel in representative UFs
    con = duckdb.connect()
    for uf in ("AC", "DF", "MT", "SP"):
        path = (ASSESSMENT_DIR / f"uf={uf}" / "data.parquet").as_posix()
        unordered = con.execute(
            f"""
            SELECT COUNT(*) FROM (
                SELECT cod_imovel, LAG(cod_imovel) OVER () AS prev_cod
                FROM read_parquet('{path}')
            ) WHERE prev_cod IS NOT NULL AND cod_imovel < prev_cod
            """
        ).fetchone()[0]
        assert unordered == 0, f"UF {uf} is not sorted by cod_imovel"
    con.close()


def test_no_improper_nulls_and_value_invariants(manifest: dict) -> None:
    glob_path = (ASSESSMENT_DIR / "uf=*" / "data.parquet").as_posix()
    con = duckdb.connect()

    # Check zero nulls across all 8.45M rows in every column
    null_checks = [
        "COUNT(*) FILTER (WHERE cod_imovel IS NULL OR cod_imovel = '')",
        "COUNT(*) FILTER (WHERE uf IS NULL OR uf = '')",
        "COUNT(*) FILTER (WHERE area_imovel_eq_ha IS NULL OR area_imovel_eq_ha < 0)",
        "COUNT(*) FILTER (WHERE asv_reconciliation_status IS NULL)",
    ]
    for t in THEMES:
        null_checks.extend([
            f"COUNT(*) FILTER (WHERE {t}_status IS NULL)",
            f"COUNT(*) FILTER (WHERE {t}_count IS NULL OR {t}_count < 0)",
            f"COUNT(*) FILTER (WHERE {t}_area_ha IS NULL OR {t}_area_ha < 0)",
            f"COUNT(*) FILTER (WHERE {t}_pct IS NULL OR {t}_pct < 0 OR {t}_pct > 100.001)",
            f"COUNT(*) FILTER (WHERE {t}_status = 'intersecao' AND ({t}_count <= 0 OR {t}_area_ha <= 0 OR {t}_pct <= 0))",
            f"COUNT(*) FILTER (WHERE {t}_status = 'sem_intersecao' AND ({t}_count != 0 OR {t}_area_ha != 0 OR {t}_pct != 0))",
        ])

    row = con.execute(f"SELECT {', '.join(null_checks)} FROM read_parquet('{glob_path}')").fetchone()
    assert all(v == 0 for v in row), f"Invariant violations found: {row}"

    # Check allowed status enums & Do No Harm neutrality on asv_reconciliation_status
    for t in THEMES:
        vals = {
            r[0]
            for r in con.execute(f"SELECT DISTINCT {t}_status FROM read_parquet('{glob_path}')").fetchall()
        }
        assert vals <= VALID_THEME_STATUSES, f"Unexpected {t}_status values: {vals}"

    asv_vals = {
        r[0]
        for r in con.execute(
            f"SELECT DISTINCT asv_reconciliation_status FROM read_parquet('{glob_path}')"
        ).fetchall()
    }
    assert asv_vals <= VALID_ASV_STATUSES, f"Unexpected asv_reconciliation_status values: {asv_vals}"
    for v in asv_vals:
        assert "washing" not in v.lower() and "ilegal" not in v.lower() and "fraude" not in v.lower()

    # Monotonicity: PRODES >= 2021 intersections must be <= PRODES >= 2019 intersections
    p19 = manifest["national_theme_counts"]["prodes_2019"]["intersecao"]
    p21 = manifest["national_theme_counts"]["prodes_2021"]["intersecao"]
    assert p21 <= p19

    # Real positive national intersections for core layers
    assert manifest["national_theme_counts"]["ibama"]["intersecao"] > 10_000
    assert manifest["national_theme_counts"]["funai_ti"]["intersecao"] > 1_000
    assert manifest["national_theme_counts"]["icmbio_uc"]["intersecao"] > 1_000
    assert p19 > 10_000
    con.close()


def test_duckdb_point_query_latency_under_50ms() -> None:
    """Point lookup by cod_imovel inside a partitioned UF parquet must complete in < 50 ms."""
    con = duckdb.connect()
    mt_path = (ASSESSMENT_DIR / "uf=MT" / "data.parquet").as_posix()
    ba_path = (ASSESSMENT_DIR / "uf=BA" / "data.parquet").as_posix()

    # Fetch two real cod_imovel values from middle of MT and BA (largest UF, 1.3M rows)
    mt_cod = con.execute(f"SELECT cod_imovel FROM read_parquet('{mt_path}') OFFSET 100000 LIMIT 1").fetchone()[0]
    ba_cod = con.execute(f"SELECT cod_imovel FROM read_parquet('{ba_path}') OFFSET 600000 LIMIT 1").fetchone()[0]

    # Warm DuckDB metadata cache once
    con.execute(f"SELECT * FROM read_parquet('{mt_path}') WHERE cod_imovel = ?", [mt_cod]).fetchall()

    for label, path, cod in [("MT", mt_path, mt_cod), ("BA", ba_path, ba_cod)]:
        timings_ms = []
        for _ in range(5):
            t0 = time.perf_counter()
            rows = con.execute(f"SELECT * FROM read_parquet('{path}') WHERE cod_imovel = ?", [cod]).fetchall()
            dt_ms = (time.perf_counter() - t0) * 1000.0
            assert len(rows) >= 1
            timings_ms.append(dt_ms)
        median_ms = sorted(timings_ms)[len(timings_ms) // 2]
        assert median_ms < 50.0, f"Point query on {label} took {median_ms:.2f} ms (limit < 50 ms)"
    con.close()
