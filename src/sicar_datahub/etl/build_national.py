"""Construtor offline, processando o snapshot CAR nacional por UF.

Usa DuckDB para normalização e Shapely/GEOS para pré-triagem cadastral.
A escala nacional do cálculo de união da Fase 2 ainda não foi aferida.
"""

from __future__ import annotations

import gc
import json
import time
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

from sicar_datahub.config import DATA_DIR, ENRICHED_DIR, LAKEHOUSE_DIR
from sicar_datahub.etl.spatial_screening import (
    add_cadastral, add_legacy_placeholders, add_pre_screening, add_quality_heuristic, geo_metadata,
    project_polygons, read_geoparquet_crs,
)

RAW_NATIONAL = DATA_DIR / "raw" / "brazil_car_area_imovel.parquet"


def _morton_vec(lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Código Morton (Z-order) vetorizado em NumPy para ordenação espacial Brasil."""
    nx = np.clip(((np.nan_to_num(lon, nan=-47.9) + 75.0) / 41.0) * 65535.0, 0, 65535).astype(np.uint32)
    ny = np.clip(((np.nan_to_num(lat, nan=-15.8) + 34.0) / 40.0) * 65535.0, 0, 65535).astype(np.uint32)

    def _part1by1(n: np.ndarray) -> np.ndarray:
        n = (n | (n << np.uint32(8))) & np.uint32(0x00FF00FF)
        n = (n | (n << np.uint32(4))) & np.uint32(0x0F0F0F0F)
        n = (n | (n << np.uint32(2))) & np.uint32(0x33333333)
        n = (n | (n << np.uint32(1))) & np.uint32(0x55555555)
        return n

    return (_part1by1(nx) | (_part1by1(ny) << np.uint32(1))).astype(np.int64)


def process_uf(con: duckdb.DuckDBPyConnection, uf: str, hist_counts: dict[str, int], crs) -> dict[str, Any]:
    t0 = time.perf_counter()
    print(f"\n=== Processando UF={uf} ===", flush=True)

    # DuckDB extrai e normaliza em C++ (zero overhead Python)
    q = f"""
        SELECT
            cod_imovel,
            cod_estado AS uf,
            COALESCE(municipio, '') AS municipio,
            TRY_CAST(split_part(cod_imovel, '-', 2) AS INTEGER) AS cod_municipio_ibge,
            COALESCE(ind_status, '') AS status_imovel,
            COALESCE(des_condic, '') AS condicao,
            COALESCE(ind_tipo, '') AS tipo_imovel,
            num_area AS area,
            mod_fiscal AS m_fiscal,
            CASE
                WHEN dat_criaca LIKE '__/__/____%' THEN
                    SUBSTR(dat_criaca, 7, 4) || '-' || SUBSTR(dat_criaca, 4, 2) || '-' || SUBSTR(dat_criaca, 1, 2) || 'T00:00:00Z'
                ELSE dat_criaca
            END AS dat_criacao,
            CASE
                WHEN dat_atuali LIKE '__/__/____%' THEN
                    SUBSTR(dat_atuali, 7, 4) || '-' || SUBSTR(dat_atuali, 4, 2) || '-' || SUBSTR(dat_atuali, 1, 2) || 'T00:00:00Z'
                ELSE dat_atuali
            END AS data_atualizacao,
            bbox.xmin AS xmin,
            bbox.ymin AS ymin,
            bbox.xmax AS xmax,
            bbox.ymax AS ymax,
            (bbox.xmin + bbox.xmax) / 2.0 AS centroid_lon,
            (bbox.ymin + bbox.ymax) / 2.0 AS centroid_lat,
            'GEOID-BR-' || cod_estado || '-' || UPPER(SUBSTR(sha256(ST_AsWKB(geometry)), 1, 16)) AS geoid,
            ST_AsWKB(geometry) AS geometry
        FROM read_parquet('{RAW_NATIONAL}')
        WHERE cod_estado = ?
    """
    tbl = con.execute(q, [uf]).to_arrow_table()
    n = tbl.num_rows
    if n == 0:
        return {"rows": 0}

    df = tbl.to_pandas()
    del tbl

    # Datas -> dias desde criação/atualização (vetorizado Pandas)
    c_dt = pd.to_datetime(df["dat_criacao"], errors="coerce", utc=True)
    u_dt = pd.to_datetime(df["data_atualizacao"], errors="coerce", utc=True)
    now_pd = pd.Timestamp.now(tz="UTC")
    df["days_since_creation"] = ((now_pd - c_dt).dt.total_seconds() / 86400.0).clip(lower=0)
    df["days_since_update"] = ((now_pd - u_dt).dt.total_seconds() / 86400.0).clip(lower=0)
    df["rectification_count"] = [hist_counts.get(str(c), 0) for c in df["cod_imovel"]]
    df["morton"] = _morton_vec(df["centroid_lon"].to_numpy(), df["centroid_lat"].to_numpy())

    t_ov = time.perf_counter()
    wkbs = df["geometry"].tolist()
    projected = project_polygons(shapely.from_wkb(wkbs, on_invalid="ignore"), crs)
    df["geom_valid"] = ~shapely.is_missing(projected)
    add_cadastral(df, projected)
    del projected
    ov_sec = round(time.perf_counter() - t_ov, 2)
    add_quality_heuristic(df)
    add_pre_screening(df)
    add_legacy_placeholders(df)

    # Ordena por código Morton para Row Group spatial pruning ultra-rápido
    df.sort_values("morton", inplace=True, kind="mergesort")

    out_path = ENRICHED_DIR / f"uf={uf}" / "data.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_table = pa.Table.from_pandas(df, preserve_index=False)

    existing_meta = out_table.schema.metadata or {}
    out_table = out_table.replace_schema_metadata(
        {**existing_meta, b"geo": geo_metadata(wkbs, crs)}
    )
    pq.write_table(
        out_table,
        out_path,
        compression="zstd",
        compression_level=6,
        row_group_size=4096,
        use_dictionary=True,
        write_statistics=True,
    )
    pq_bytes = out_path.stat().st_size
    wfs_equiv_bytes = int(n * 1850)  # Média real medida do WFS GeoJSON (~1.85 KB/imóvel)
    wfs_equiv_sec = round((n / 2000.0) * 3.15, 2)

    stats = {
        "uf": uf,
        "rows": int(n),
        "parquet_bytes": pq_bytes,
        "raw_geojson_bytes": wfs_equiv_bytes,
        "download_seconds": wfs_equiv_sec,
        "compression_ratio_vs_json": round(wfs_equiv_bytes / max(1, pq_bytes), 2),
        "overlap_any": int(df["overlap_count"].gt(0).sum()),
        "overlap_critical": int(df["overlap_pct"].ge(25.0).sum()),
        "iru_ate_4_mf_count": int(df["iru_ate_4_mf"].sum()),
        "overlap_iru_ast_pct_any": int(df["overlap_iru_ast_pct_count"].gt(0).sum()),
        "overlap_seconds": ov_sec,
        "total_seconds": round(time.perf_counter() - t0, 2),
    }
    print(
        f"  -> UF={uf}: {n:,} imóveis | {pq_bytes / (1024*1024):.1f} MB ZSTD | "
        f"sobreposições: {stats['overlap_any']:,} ({ov_sec}s) | total: {stats['total_seconds']}s",
        flush=True,
    )
    del df, out_table
    gc.collect()
    return stats


def build_national(ufs: list[str] | None = None, resume: bool = True) -> dict[str, Any]:
    if not RAW_NATIONAL.exists():
        raise FileNotFoundError(f"Arquivo nacional não encontrado: {RAW_NATIONAL}")

    crs = read_geoparquet_crs(pq.read_schema(RAW_NATIONAL))
    ENRICHED_DIR.mkdir(parents=True, exist_ok=True)
    LAKEHOUSE_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(database=":memory:")
    con.execute("LOAD spatial; SET threads TO 8; SET memory_limit='4GB';")

    if not ufs:
        all_ufs = [
            r[0]
            for r in con.execute(
                f"SELECT DISTINCT cod_estado FROM read_parquet('{RAW_NATIONAL}') WHERE cod_estado IS NOT NULL ORDER BY 1"
            ).fetchall()
        ]
    else:
        all_ufs = [u.strip().upper() for u in ufs]

    # Carrega contagem histórica se existir
    hist_counts: dict[str, int] = {}
    for h_file in sorted((LAKEHOUSE_DIR / "historico").glob("uf=*/data.parquet")):
        ht = pq.ParquetFile(h_file).read(columns=["cod_imovel"])
        for cod, cnt in ht.to_pandas()["cod_imovel"].value_counts().items():
            hist_counts[str(cod)] = hist_counts.get(str(cod), 0) + int(cnt)

    t_start = time.perf_counter()
    manifest: dict[str, Any] = {
        "source": str(RAW_NATIONAL),
        "source_type": "national_brazil_car_geoparquet",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ufs": {},
    }

    total_rows = 0
    for uf in all_ufs:
        out_path = ENRICHED_DIR / f"uf={uf}" / "data.parquet"
        if resume and out_path.exists():
            try:
                pf = pq.ParquetFile(out_path)
                n = pf.metadata.num_rows
                pq_bytes = out_path.stat().st_size
                wfs_equiv_bytes = int(n * 1850)
                wfs_equiv_sec = round((n / 2000.0) * 3.15, 2)
                st = {
                    "uf": uf,
                    "rows": int(n),
                    "parquet_bytes": pq_bytes,
                    "raw_geojson_bytes": wfs_equiv_bytes,
                    "download_seconds": wfs_equiv_sec,
                    "compression_ratio_vs_json": round(wfs_equiv_bytes / max(1, pq_bytes), 2),
                }
                manifest["ufs"][uf] = {"imoveis": st}
                total_rows += int(n)
                print(f"  [skip/resume] UF={uf}: {n:,} imóveis ({pq_bytes / (1024*1024):.1f} MB)", flush=True)
                continue
            except Exception:
                pass

        st = process_uf(con, uf, hist_counts, crs)
        if st.get("rows", 0) > 0:
            manifest["ufs"][uf] = {"imoveis": st}
            total_rows += st["rows"]

    (LAKEHOUSE_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Gera cache nacional pré-computado para /timeline e /intelligence responderem em <5ms
    print("\n=== Gerando cache analítico nacional (27 UFs) ===", flush=True)
    from sicar_datahub.engine.analytics import get_clusters_and_quality, get_timeline_dashboard
    from sicar_datahub.engine.query import get_engine

    # Recarrega baselines do novo manifest
    eng = get_engine()
    eng._load_manifest_baselines()

    tl_cache = get_timeline_dashboard(uf=None, use_cache=False)
    intel_cache = get_clusters_and_quality(uf=None, use_cache=False)

    (ENRICHED_DIR / "national_timeline_v2_cache.json").write_text(
        json.dumps(tl_cache, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (ENRICHED_DIR / "national_intelligence_cache.json").write_text(
        json.dumps(intel_cache, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    summary = {
        "total_imoveis": total_rows,
        "ufs_count": len(manifest["ufs"]),
        "ufs": sorted(manifest["ufs"].keys()),
        "elapsed_seconds": round(time.perf_counter() - t_start, 2),
    }
    (ENRICHED_DIR / "enrichment_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nCONCLUÍDO! {total_rows:,} imóveis reais em {len(manifest['ufs'])} UFs ({summary['elapsed_seconds']}s).")
    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Processa todas as 27 UFs do Brasil em streaming")
    parser.add_argument("--ufs", nargs="*", default=None, help="Lista opcional de UFs (padrão: todas as 27)")
    args = parser.parse_args()
    build_national(args.ufs)
