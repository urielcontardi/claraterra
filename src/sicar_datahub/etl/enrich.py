"""Enriquecimento offline do lakehouse WFS para pré-triagem cadastral."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

from sicar_datahub.config import ENRICHED_DIR, LAKEHOUSE_DIR
from sicar_datahub.etl.spatial_screening import (
    add_cadastral, add_legacy_placeholders, add_pre_screening, add_quality_heuristic, geo_metadata,
    project_polygons, read_geoparquet_crs,
)

NOW_UTC = datetime.now(timezone.utc)


def _compute_geoid(geom_bytes: bytes | None, uf: str, cod_imovel: str) -> str:
    """Gera Passaporte GeoID determinístico (256-bit truncado em formato legível).

    Inspirado no padrão ONU/FAO GeoID e Linux Foundation AgStack Asset Registry:
    identifica o polígono territorial sem expor dados pessoais do titular (LGPD).
    """
    h = hashlib.sha256()
    if geom_bytes:
        h.update(geom_bytes)
    else:
        h.update(f"{uf}:{cod_imovel}".encode("utf-8"))
    digest = h.hexdigest().upper()
    return f"GEOID-BR-{uf}-{digest[:16]}"


def _parse_iso_days_ago(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (NOW_UTC - dt).total_seconds() / 86400.0)
    except Exception:
        return None


def enrich_lakehouse() -> dict[str, Any]:
    """Enriquece partições WFS sem gerar decisões de conformidade ou crédito."""
    ENRICHED_DIR.mkdir(parents=True, exist_ok=True)
    imoveis_root = LAKEHOUSE_DIR / "imoveis"
    uf_dirs = sorted(imoveis_root.glob("uf=*"))
    if not uf_dirs:
        raise FileNotFoundError(f"Nenhuma partição GeoParquet encontrada em {imoveis_root}")

    stats: list[dict[str, Any]] = []
    hist_counts: dict[str, int] = {}

    # Carrega contagem real de retificações da camada histórica por cod_imovel
    for h_file in sorted((LAKEHOUSE_DIR / "historico").glob("uf=*/data.parquet")):
        ht = pq.ParquetFile(h_file).read(columns=["cod_imovel"])
        vc = ht.to_pandas()["cod_imovel"].value_counts()
        for cod, cnt in vc.items():
            hist_counts[str(cod)] = hist_counts.get(str(cod), 0) + int(cnt)

    t0 = time.perf_counter()
    for uf_dir in uf_dirs:
        uf = uf_dir.name.split("=", 1)[1]
        pq_path = uf_dir / "data.parquet"
        print(f"\n=== Enriquecendo UF={uf} ({pq_path}) ===")
        table = pq.ParquetFile(pq_path).read()
        df = table.to_pandas()

        crs = read_geoparquet_crs(table.schema)
        wkbs = df["geometry"].tolist()
        projected = project_polygons(shapely.from_wkb(wkbs, on_invalid="ignore"), crs)
        df["geom_valid"] = ~shapely.is_missing(projected)
        add_cadastral(df, projected)
        del projected
        df["rectification_count"] = [hist_counts.get(str(c), 0) for c in df["cod_imovel"]]
        df["days_since_creation"] = [_parse_iso_days_ago(v) for v in df["dat_criacao"]]
        df["days_since_update"] = [_parse_iso_days_ago(v) for v in df["data_atualizacao"]]
        df["geoid"] = [
            _compute_geoid(g, uf, c) for g, c in zip(df["geometry"], df["cod_imovel"])
        ]

        add_quality_heuristic(df)
        add_pre_screening(df)
        add_legacy_placeholders(df)
        stats.append({
            "uf": uf, "rows": len(df),
            "iru_ate_4_mf_count": int(df["iru_ate_4_mf"].sum()),
            "overlap_any_count": int(df["overlap_count"].gt(0).sum()),
            "overlap_collective_count": int(df["overlap_iru_ast_pct_count"].gt(0).sum()),
        })

        out_path = ENRICHED_DIR / f"uf={uf}" / "data.parquet"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_table = pa.Table.from_pandas(df.sort_values("morton"), preserve_index=False)
        out_table = out_table.replace_schema_metadata({
            **(out_table.schema.metadata or {}), b"geo": geo_metadata(wkbs, crs)
        })
        pq.write_table(
            out_table,
            out_path,
            compression="zstd",
            compression_level=9,
            row_group_size=4096,
            use_dictionary=True,
            write_statistics=True,
        )
        print(f"  -> Gravado enriquecido {uf}: {len(df)} linhas")

    summary = {
        "total_imoveis": sum(item["rows"] for item in stats),
        "iru_ate_4_mf_count": sum(item["iru_ate_4_mf_count"] for item in stats),
        "ufs": [item["uf"] for item in stats],
        "by_uf": stats,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (ENRICHED_DIR / "enrichment_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nEnriquecimento concluído em {summary['elapsed_seconds']}s — {summary['total_imoveis']} imóveis.")
    return summary


if __name__ == "__main__":
    enrich_lakehouse()
