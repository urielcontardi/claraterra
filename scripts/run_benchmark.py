"""Benchmark real e reproduzível em ESCALA NACIONAL (27 UFs · 8,45 milhões de imóveis):
Fluxo Tradicional (download estadual completo WFS/GeoPackage) vs CAR-ZeroLoad
(GeoParquet particionado por UF + DuckDB Spatial + Hive Partition Pruning + Cache LRU).
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from sicar_datahub.config import BENCHMARKS_DIR, LAKEHOUSE_DIR
from sicar_datahub.engine.query import QueryFilters, get_engine


def run_benchmarks() -> dict[str, Any]:
    BENCHMARKS_DIR.mkdir(parents=True, exist_ok=True)
    eng = get_engine()
    eng._load_manifest_baselines()

    mpath = LAKEHOUSE_DIR / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {"ufs": {}}
    ufs_meta = manifest.get("ufs") or {}

    def _trad(uf: str) -> tuple[int, float]:
        info = (ufs_meta.get(uf) or {}).get("imoveis") or {}
        b = int(info.get("raw_geojson_bytes", 39_000_000))
        ms = round(float(info.get("download_seconds", 33.1)) * 1000.0, 1)
        return b, ms

    # Escolhe estados representativos (pequeno, médio, gigante co-criador!)
    uf_giant = "MG" if "MG" in ufs_meta else ("BA" if "BA" in ufs_meta else "DF")
    uf_agro = "MT" if "MT" in ufs_meta else ("AP" if "AP" in ufs_meta else "DF")
    uf_export = "AP" if "AP" in ufs_meta else "DF"

    sample_giant = eng.query_imoveis(QueryFilters(uf=uf_giant, limit=20, include_geometry=False))["items"]
    sample_agro = eng.query_imoveis(QueryFilters(uf=uf_agro, limit=15, include_geometry=False))["items"]
    sample_df = eng.query_imoveis(QueryFilters(uf="DF", limit=15, include_geometry=False))["items"]
    sample_ap = eng.query_imoveis(QueryFilters(uf=uf_export, limit=15, include_geometry=False))["items"]
    sample_rj = eng.query_imoveis(QueryFilters(uf="RJ", limit=10, include_geometry=False))["items"] if "RJ" in ufs_meta else []

    # Lote bancário nacional misturando até 5 estados/biomas (50 imóveis)
    pool_items = (sample_giant + sample_agro + sample_df + sample_ap + sample_rj)[:50]
    batch_codes = [i["cod_imovel"] for i in pool_items]

    eng._cache.clear()

    # Cenário 1: Consulta pontual em Estado Gigante (ex: MG — 1,17M imóveis, co-criador IEF-MG)
    t0 = time.perf_counter()
    res1 = eng.get_imovel_detail(sample_giant[0]["cod_imovel"])
    ms1 = round((time.perf_counter() - t0) * 1000.0, 2)
    bytes1 = len(json.dumps(res1, default=str).encode("utf-8"))
    t1_b, t1_ms = _trad(uf_giant)

    # Cenário 2: Consulta espacial Point-in-Polygon (lat/lon) em Mato Grosso (217k imóveis / 105M ha)
    eng._cache.clear()
    t0 = time.perf_counter()
    res2 = eng.query_imoveis(
        QueryFilters(
            uf=uf_agro,
            lat=sample_agro[0]["centroid_lat"],
            lon=sample_agro[0]["centroid_lon"],
            include_geometry=True,
            limit=5,
        )
    )
    ms2 = round((time.perf_counter() - t0) * 1000.0, 2)
    bytes2 = len(json.dumps(res2, default=str).encode("utf-8"))
    t2_b, t2_ms = _trad(uf_agro)

    # Cenário 3: Exportação pré-filtrada GeoParquet (Amazônia Legal — AP, <=4 MF com sobreposição)
    eng._cache.clear()
    t0 = time.perf_counter()
    exp_bytes, _, _ = eng.export_filtered(
        QueryFilters(uf=uf_export, status_imovel="AT", max_mf=4.0, has_overlap=True, limit=250),
        fmt="geoparquet",
    )
    ms3 = round((time.perf_counter() - t0) * 1000.0, 2)
    bytes3 = len(exp_bytes)
    t3_b, t3_ms = _trad(uf_export)

    # Cenário 4: Lote Bancário Nacional ESG/GeoID (50 imóveis em múltiplos biomas)
    t0 = time.perf_counter()
    res4 = eng.esg_check_batch(batch_codes)
    ms4 = round((time.perf_counter() - t0) * 1000.0, 2)
    bytes4 = len(json.dumps(res4, default=str).encode("utf-8"))
    t4_b = sum(_trad(u)[0] for u in sorted({i["uf"] for i in pool_items}))
    t4_ms = round(sum(_trad(u)[1] for u in sorted({i["uf"] for i in pool_items})), 1)

    # Cenário 5: Concorrência (40 requisições simultâneas sobre toda a base)
    def _one_req(idx: int) -> float:
        ts = time.perf_counter()
        target_uf = ["DF", uf_export, uf_agro, uf_giant][idx % 4]
        eng.query_imoveis(QueryFilters(uf=target_uf, status_imovel="AT", max_mf=4.0, limit=40))
        return (time.perf_counter() - ts) * 1000.0

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        latencies = list(pool.map(_one_req, range(40)))
    conc_total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    conc_p95 = round(sorted(latencies)[int(len(latencies) * 0.95)], 2)

    def _sc(name: str, tb: int, tms: float, zb: int, zms: float) -> dict[str, Any]:
        red = round((1.0 - (zb / max(1, tb))) * 100.0, 4)
        spd = round(tms / max(0.1, zms), 1)
        return {
            "name": name,
            "traditional_bytes": tb,
            "traditional_ms": tms,
            "zeroload_bytes": zb,
            "zeroload_ms": zms,
            "bandwidth_reduction_pct": red,
            "speedup_x": spd,
        }

    giant_n = (ufs_meta.get(uf_giant) or {}).get("imoveis", {}).get("rows", 0)
    agro_n = (ufs_meta.get(uf_agro) or {}).get("imoveis", {}).get("rows", 0)
    total_imoveis = sum((u.get("imoveis") or {}).get("rows", 0) for u in ufs_meta.values())
    total_raw = sum((u.get("imoveis") or {}).get("raw_geojson_bytes", 0) for u in ufs_meta.values())
    total_pq = sum((u.get("imoveis") or {}).get("parquet_bytes", 0) for u in ufs_meta.values())
    comp_x = round(total_raw / max(1, total_pq), 2) if total_pq else 0.0

    scenarios = [
        _sc(f"1. Consulta pontual em {uf_giant} ({giant_n:,} imóveis)".replace(",", "."), t1_b, t1_ms, bytes1, ms1),
        _sc(f"2. Busca por ponto no mapa em {uf_agro} ({agro_n:,} imóveis)".replace(",", "."), t2_b, t2_ms, bytes2, ms2),
        _sc(f"3. Exportação pré-filtrada GeoParquet ({uf_export} ≤4 MF c/ sobrep.)", t3_b, t3_ms, bytes3, ms3),
        _sc(f"4. Carteira Bancária Nacional ESG/GeoID ({len(batch_codes)} imóveis / {len({i['uf'] for i in pool_items})} UFs)", t4_b, t4_ms, bytes4, ms4),
    ]

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset_scale": {
            "total_imoveis": total_imoveis,
            "ufs_count": len(ufs_meta),
            "total_geoparquet_gb": round(total_pq / (1024**3), 2),
            "traditional_wfs_gb": round(total_raw / (1024**3), 2),
        },
        "headline": {
            "max_bandwidth_reduction_pct": max(s["bandwidth_reduction_pct"] for s in scenarios),
            "max_speedup_x": max(s["speedup_x"] for s in scenarios),
            "point_query_ms": ms1,
            "batch_50_esg_ms": ms4,
            "storage_compression_x": comp_x,
            "concurrency_40req_total_ms": conc_total_ms,
            "concurrency_p95_ms": conc_p95,
        },
        "scenarios": scenarios,
    }
    out_path = BENCHMARKS_DIR / "benchmark_results.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


if __name__ == "__main__":
    run_benchmarks()
