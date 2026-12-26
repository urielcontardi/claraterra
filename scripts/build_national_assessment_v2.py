#!/usr/bin/env python3
"""National Sidecar Assessment v2 (CAR-ZeroLoad C1 v2 — Frente 2).

Ingests 7 official federal geospatial layers (100% public endpoints, zero WAF/CAPTCHA bypass,
full SHA-256 + UTC provenance in manifest_v2.json) and performs streaming Pass-A spatial
screening in EPSG:6933 (equal-area) across all 27 Brazilian UFs (8,453,552 CAR properties).

Layers:
  1. ibama_embargo    (IBAMA PAMGIA/SISCOM public MapServer)
  2. funai_ti         (FUNAI Terras Indigenas via IBAMA PAMGIA official mirror)
  3. icmbio_uc        (ICMBio UCs Federais via INDE GeoServer WFS)
  4. incra_quilombola (INCRA Territorios Quilombolas via IBAMA PAMGIA)
  5. sfb_cnfp_b       (SFB CNFP Florestas Publicas Nao Destinadas Tipo B via IBAMA PAMGIA)
  6. inpe_prodes      (INPE/TerraBrasilis PRODES yearly_deforestation >= 2019, all 6 biomes)
  7. openasv_sinaflor (IBAMA PAMGIA/SINAFLOR published ASV/UAS polygons — Camada 7)
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
import gc
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import time
import zipfile

import duckdb
import httpx
import numpy as np
import orjson
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
from pyproj import CRS, Transformer
import shapely
from shapely.errors import GEOSException
from shapely.geometry import shape
from shapely.strtree import STRtree

ROOT_DIR = Path(__file__).resolve().parent.parent
ENRICHED_DIR = ROOT_DIR / "data" / "enriched"
OUT_DIR = ROOT_DIR / "data" / "assessment_v2"
SOURCES_DIR = OUT_DIR / "sources"
SOURCES_MANIFEST_PATH = SOURCES_DIR / "sources_manifest.json"
MANIFEST_PATH = OUT_DIR / "manifest_v2.json"

AREA_CRS = CRS.from_epsg(6933)
GEO_CRS = "OGC:CRS84"
BOX_CRS = "urn:ogc:def:crs:OGC::CRS84"
MIN_AREA_M2 = 1e-6
BATCH_SIZE = 10_000
ASV_FULL_COVERAGE_THRESHOLD = 0.85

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

THEME_TO_SOURCE = {
    "ibama": "ibama_embargo",
    "funai_ti": "funai_ti",
    "icmbio_uc": "icmbio_uc",
    "quilombola": "incra_quilombola",
    "cnfp_b": "sfb_cnfp_b",
    "prodes_2019": "inpe_prodes",
    "prodes_2021": "inpe_prodes",
    "sinaflor_asv": "openasv_sinaflor",
}

PRODES_BIOME_URLS = {
    "amazonia": "https://terrabrasilis.dpi.inpe.br/download/dataset/amz-prodes/vector/yearly_deforestation_biome_amazonia_v20261119.zip",
    "cerrado": "https://terrabrasilis.dpi.inpe.br/download/dataset/cerrado-prodes/vector/yearly_deforestation_biome_cerrado_v20261016.zip",
    "caatinga": "https://terrabrasilis.dpi.inpe.br/download/dataset/caatinga-prodes/vector/yearly_deforestation_biome_caatinga_v20260805.zip",
    "mata_atlantica": "https://terrabrasilis.dpi.inpe.br/download/dataset/mata-atlantica-prodes/vector/yearly_deforestation_biome_mata_atlantica_v20260806.zip",
    "pampa": "https://terrabrasilis.dpi.inpe.br/download/dataset/pampa-prodes/vector/yearly_deforestation_biome_pampa_v20260807.zip",
    "pantanal": "https://terrabrasilis.dpi.inpe.br/download/dataset/pantanal-prodes/vector/yearly_deforestation_biome_pantanal_v20260717.zip",
}

SINAFLOR_WHERE = (
    "status_autorizacao IN ('Autorização Emitida','Autorização Retificada') "
    "AND tipo_atividade IN ('Uso Alternativo do Solo','Autorização de Supressão de Vegetação - ASV')"
)

ARCGIS_SOURCES = {
    "ibama_embargo": {
        "official_catalog": "https://dadosabertos.ibama.gov.br/pt_BR/dataset/termos-de-embargo",
        "endpoint": "https://pamgia.ibama.gov.br/server/rest/services/SISCOM/publico/MapServer/3/query",
        "layer": "ibama_embargos_a",
        "where": "1=1",
        "out_fields": "objectid",
        "id_field": "objectid",
        "chunk_size": 1000,
        "workers": 8,
    },
    "funai_ti": {
        "official_catalog": "https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas/geprocessamento",
        "endpoint": "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_terra_indigena_a/MapServer/12/query",
        "layer": "Terra Indígena - FUNAI",
        "where": "1=1",
        "out_fields": "objectid,terrai_cod",
        "id_field": "objectid",
        "chunk_size": 250,
        "workers": 4,
    },
    "incra_quilombola": {
        "official_catalog": "https://certificacao.incra.gov.br/csv_shp/export_shp.py",
        "endpoint": "https://pamgia.ibama.gov.br/server/rest/services/BasesSincronizadas/lim_quilombos_incra_a/MapServer/0/query",
        "layer": "lim_quilombos_incra_a",
        "where": "1=1",
        "out_fields": "objectid,cd_quilomb",
        "id_field": "objectid",
        "chunk_size": 250,
        "workers": 4,
    },
    "sfb_cnfp_b": {
        "official_catalog": "https://snif.florestal.gov.br/pt-br/florestas-publicas",
        "endpoint": "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_area_nao_destinada_a/MapServer/6/query",
        "layer": "Terras Públicas não destinadas - SFB (CNFP Tipo B)",
        "where": "tipo='TIPO B'",
        "out_fields": "objectid_1,codigo,tipo",
        "id_field": "objectid_1",
        "chunk_size": 500,
        "workers": 4,
    },
    "openasv_sinaflor": {
        "official_catalog": "https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/6",
        "endpoint": "https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/6/query",
        "layer": "sinaflor_proj_externo_merge_a",
        "where": SINAFLOR_WHERE,
        "out_fields": "objectid",
        "id_field": "objectid",
        "chunk_size": 150,
        "workers": 8,
    },
}

ICMBIO_WFS = {
    "official_catalog": "https://www.gov.br/icmbio/pt-br/dados-icmbio/dados_geoespaciais/dados_geoespaciais",
    "endpoint": "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows",
    "layer": "ICMBio:limiteucsfederais_a",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def repair_polygonal(geom) -> tuple[shapely.Geometry | None, bool]:
    """Ensure a valid non-empty 2D polygonal geometry using fast O(N log N) structure repair."""
    if geom is None or geom.is_empty:
        return None, False
    geom = shapely.force_2d(geom)
    if geom.geom_type in ("Polygon", "MultiPolygon") and geom.is_valid:
        return geom, False
    try:
        repaired = shapely.make_valid(geom, method="structure", keep_collapsed=False)
    except GEOSException:
        try:
            repaired = geom.buffer(0)
        except GEOSException:
            return None, False
    if repaired is None or repaired.is_empty:
        return None, False
    if repaired.geom_type in ("Polygon", "MultiPolygon") and repaired.is_valid:
        return repaired, True
    parts = [p for p in shapely.get_parts(repaired) if p.geom_type in ("Polygon", "MultiPolygon") and not p.is_empty]
    if not parts:
        return None, False
    merged = parts[0] if len(parts) == 1 else shapely.union_all(parts)
    if merged is None or merged.is_empty or merged.geom_type not in ("Polygon", "MultiPolygon"):
        return None, False
    return merged, True


def repair_polygonal_batch(geoms: np.ndarray) -> tuple[list[int], list[shapely.Geometry], int, int]:
    """Vectorized validation of polygonal geometries; only runs make_valid on invalid ones."""
    n = len(geoms)
    if n == 0:
        return [], [], 0, 0
    geoms = shapely.force_2d(geoms)
    not_null = ~shapely.is_missing(geoms) & ~shapely.is_empty(geoms)
    type_ids = np.where(not_null, shapely.get_type_id(geoms), -1)
    is_poly = (type_ids == 3) | (type_ids == 6)
    valid_poly = np.zeros(n, dtype=bool)
    poly_idx = np.flatnonzero(is_poly)
    if len(poly_idx) > 0:
        valid_poly[poly_idx] = shapely.is_valid(geoms[poly_idx])

    keep_indices: list[int] = []
    keep_geoms: list[shapely.Geometry] = []
    repaired = 0
    dropped = 0
    for i in range(n):
        if valid_poly[i]:
            keep_indices.append(i)
            keep_geoms.append(geoms[i])
        elif not_null[i]:
            rg, was_rep = repair_polygonal(geoms[i])
            if rg is not None:
                keep_indices.append(i)
                keep_geoms.append(rg)
                repaired += int(was_rep)
            else:
                dropped += 1
        else:
            dropped += 1
    return keep_indices, keep_geoms, repaired, dropped


def write_source_geoparquet(
    out_path: Path,
    ids: list[str],
    geoms: list[shapely.Geometry],
    crs_str: str = GEO_CRS,
    extra_cols: dict[str, pa.Array] | None = None,
) -> dict:
    """Write normalized source GeoParquet with bbox covering columns for fast UF filtering."""
    arr = np.asarray(geoms, dtype=object)
    bounds = shapely.bounds(arr)
    wkbs = shapely.to_wkb(arr, output_dimension=2)
    data: dict[str, pa.Array] = {
        "source_feature_id": pa.array(ids, type=pa.string()),
        "xmin": pa.array(bounds[:, 0], type=pa.float64()),
        "ymin": pa.array(bounds[:, 1], type=pa.float64()),
        "xmax": pa.array(bounds[:, 2], type=pa.float64()),
        "ymax": pa.array(bounds[:, 3], type=pa.float64()),
    }
    if extra_cols:
        data.update(extra_cols)
    data["geometry"] = pa.array(wkbs, type=pa.binary())

    types = sorted(
        {"Polygon" if t == 3 else "MultiPolygon" for t in shapely.get_type_id(arr) if t in (3, 6)}
    )
    geo_meta = {
        "version": "1.1.0",
        "primary_column": "geometry",
        "columns": {
            "geometry": {
                "encoding": "WKB",
                "geometry_types": types,
                "crs": CRS.from_user_input(crs_str).to_json_dict(),
                "covering": {
                    "bbox": {
                        "xmin": ["xmin"],
                        "ymin": ["ymin"],
                        "xmax": ["xmax"],
                        "ymax": ["ymax"],
                    }
                },
            }
        },
    }
    table = pa.table(data).replace_schema_metadata({b"geo": json.dumps(geo_meta).encode()})
    tmp_path = out_path.with_suffix(".parquet.tmp")
    pq.write_table(table, tmp_path, compression="zstd")
    tmp_path.replace(out_path)
    return {
        "file": out_path.name,
        "bytes": out_path.stat().st_size,
        "sha256": file_sha256(out_path),
        "features": len(ids),
        "crs": crs_str,
    }


def _geo_schema_metadata(crs_str: str = GEO_CRS, geometry_types: list[str] | None = None) -> dict[bytes, bytes]:
    geo_meta = {
        "version": "1.1.0",
        "primary_column": "geometry",
        "columns": {
            "geometry": {
                "encoding": "WKB",
                "geometry_types": geometry_types or ["Polygon", "MultiPolygon"],
                "crs": CRS.from_user_input(crs_str).to_json_dict(),
                "covering": {
                    "bbox": {
                        "xmin": ["xmin"],
                        "ymin": ["ymin"],
                        "xmax": ["xmax"],
                        "ymax": ["ymax"],
                    }
                },
            }
        },
    }
    return {b"geo": json.dumps(geo_meta).encode()}


def _fetch_arcgis_chunk(
    client: httpx.Client,
    endpoint: str,
    oids: list[int],
    out_fields: str,
    id_field: str,
    retries: int = 2,
) -> tuple[list[str], list[bytes], list[tuple[float, float, float, float]], int, int]:
    """Fetch a batch of objectIds via POST, immediately parse/repair to compact WKB+bbox (low RAM)."""
    for attempt in range(retries):
        try:
            resp = client.post(
                endpoint,
                data={
                    "objectIds": ",".join(map(str, oids)),
                    "outFields": out_fields,
                    "outSR": "4326",
                    "geometryPrecision": "6",
                    "returnGeometry": "true",
                    "f": "geojson",
                },
            )
            resp.raise_for_status()
            payload = orjson.loads(resp.content)
            if "error" in payload:
                # Deterministic server-side query error (e.g. corrupt geometry OID): bisect immediately without retry/sleep
                break
            feats = payload.get("features")
            if not isinstance(feats, list):
                raise ValueError("Missing features list in ArcGIS response")
            if len(feats) < len(oids) and len(oids) > 1 and payload.get("exceededTransferLimit"):
                break
            raw_ids: list[str] = []
            raw_json: list[bytes] = []
            for f in feats:
                geom = f.get("geometry")
                if not geom:
                    continue
                props = f.get("properties") or {}
                fid = props.get(id_field) or f.get("id")
                raw_ids.append(str(fid))
                raw_json.append(orjson.dumps(geom))
            del payload, feats
            if not raw_json:
                return [], [], [], 0, 0
            parsed = shapely.from_geojson(raw_json, on_invalid="ignore")
            del raw_json
            keep_idx, geoms, repaired, dropped = repair_polygonal_batch(parsed)
            del parsed
            if not keep_idx:
                return [], [], [], repaired, dropped
            arr = np.asarray(geoms, dtype=object)
            bounds = shapely.bounds(arr)
            wkbs = shapely.to_wkb(arr, output_dimension=2).tolist()
            ids = [raw_ids[i] for i in keep_idx]
            bboxes = [(float(b[0]), float(b[1]), float(b[2]), float(b[3])) for b in bounds]
            del arr, geoms, bounds
            return ids, wkbs, bboxes, repaired, dropped
        except Exception:
            time.sleep(0.3 * (attempt + 1))

    if len(oids) > 1:
        mid = len(oids) // 2
        l_ids, l_wkbs, l_bb, l_rep, l_drop = _fetch_arcgis_chunk(
            client, endpoint, oids[:mid], out_fields, id_field, retries=retries
        )
        r_ids, r_wkbs, r_bb, r_rep, r_drop = _fetch_arcgis_chunk(
            client, endpoint, oids[mid:], out_fields, id_field, retries=retries
        )
        return l_ids + r_ids, l_wkbs + r_wkbs, l_bb + r_bb, l_rep + r_rep, l_drop + r_drop
    # Single unfetchable feature (e.g. corrupt server geometry): skip rather than aborting whole source
    return [], [], [], 0, 1


def ingest_arcgis_source(name: str, cfg: dict, skip_existing: bool = False) -> dict:
    out_path = SOURCES_DIR / f"{name}.parquet"
    tmp_path = out_path.with_suffix(".parquet.tmp")
    t0 = time.monotonic()
    info = {
        "name": name,
        "coverage": "nao_coberto",
        "official_catalog": cfg["official_catalog"],
        "endpoint": cfg["endpoint"],
        "layer": cfg["layer"],
        "filter_where": cfg["where"],
        "retrieved_at_utc": utc_now(),
    }
    schema = pa.schema(
        [
            pa.field("source_feature_id", pa.string()),
            pa.field("xmin", pa.float64()),
            pa.field("ymin", pa.float64()),
            pa.field("xmax", pa.float64()),
            pa.field("ymax", pa.float64()),
            pa.field("geometry", pa.binary()),
        ],
        metadata=_geo_schema_metadata(GEO_CRS),
    )
    writer: pq.ParquetWriter | None = None
    try:
        with httpx.Client(
            timeout=httpx.Timeout(35.0, connect=15.0),
            limits=httpx.Limits(max_connections=cfg["workers"] + 2, max_keepalive_connections=cfg["workers"]),
            follow_redirects=True,
        ) as client:
            r_ids = client.post(
                cfg["endpoint"],
                data={"where": cfg["where"], "returnIdsOnly": "true", "f": "json"},
            )
            r_ids.raise_for_status()
            d_ids = orjson.loads(r_ids.content)
            if "error" in d_ids or not d_ids.get("objectIds"):
                raise ValueError(f"objectIds unavailable: {str(d_ids)[:200]}")
            oids = sorted(int(x) for x in d_ids["objectIds"])
            id_field = d_ids.get("objectIdFieldName") or cfg["id_field"]
            info["matched_object_ids"] = len(oids)

            chunk_size = cfg["chunk_size"]
            chunks = [oids[i : i + chunk_size] for i in range(0, len(oids), chunk_size)]
            print(
                f"[ingest:{name}] Streaming {len(oids):,} features in {len(chunks)} chunks "
                f"(chunk_size={chunk_size}, workers={cfg['workers']})...",
                flush=True,
            )

            writer = pq.ParquetWriter(tmp_path, schema, compression="zstd")
            seen: set[str] = set()
            buf_ids: list[str] = []
            buf_xmin: list[float] = []
            buf_ymin: list[float] = []
            buf_xmax: list[float] = []
            buf_ymax: list[float] = []
            buf_wkb: list[bytes] = []
            total_features = 0
            total_repaired = 0
            total_dropped = 0

            def _flush_buf() -> None:
                nonlocal total_features
                if not buf_ids:
                    return
                batch = pa.RecordBatch.from_arrays(
                    [
                        pa.array(buf_ids, type=pa.string()),
                        pa.array(buf_xmin, type=pa.float64()),
                        pa.array(buf_ymin, type=pa.float64()),
                        pa.array(buf_xmax, type=pa.float64()),
                        pa.array(buf_ymax, type=pa.float64()),
                        pa.array(buf_wkb, type=pa.binary()),
                    ],
                    schema=schema,
                )
                writer.write_batch(batch)
                total_features += len(buf_ids)
                buf_ids.clear()
                buf_xmin.clear()
                buf_ymin.clear()
                buf_xmax.clear()
                buf_ymax.clear()
                buf_wkb.clear()

            # Submit in bounded waves so in-flight HTTP buffers stay strictly tiny (< 50 MiB)
            wave_size = cfg["workers"] * 4
            done = 0
            with ThreadPoolExecutor(max_workers=cfg["workers"]) as pool:
                for w0 in range(0, len(chunks), wave_size):
                    wave = chunks[w0 : w0 + wave_size]
                    futs = [
                        pool.submit(_fetch_arcgis_chunk, client, cfg["endpoint"], ch, cfg["out_fields"], id_field)
                        for ch in wave
                    ]
                    for fut in as_completed(futs):
                        c_ids, c_wkbs, c_bbs, c_rep, c_drop = fut.result()
                        total_repaired += c_rep
                        total_dropped += c_drop
                        for fid, wkb, bb in zip(c_ids, c_wkbs, c_bbs):
                            if fid in seen:
                                continue
                            seen.add(fid)
                            buf_ids.append(fid)
                            buf_xmin.append(bb[0])
                            buf_ymin.append(bb[1])
                            buf_xmax.append(bb[2])
                            buf_ymax.append(bb[3])
                            buf_wkb.append(wkb)
                        done += 1
                        if len(buf_ids) >= 5_000:
                            _flush_buf()
                        if done % 25 == 0 or done == len(chunks):
                            print(
                                f"  [{name}] {done}/{len(chunks)} chunks "
                                f"({total_features + len(buf_ids):,} valid geoms, {time.monotonic()-t0:.1f}s)",
                                flush=True,
                            )
            _flush_buf()
            writer.close()
            writer = None

        if total_features == 0:
            tmp_path.unlink(missing_ok=True)
            raise ValueError("No valid polygonal geometries acquired")

        tmp_path.replace(out_path)
        sz = out_path.stat().st_size
        info.update(
            file=out_path.name,
            bytes=sz,
            sha256=file_sha256(out_path),
            features=total_features,
            crs=GEO_CRS,
            coverage="coberto",
            repaired_features=total_repaired,
            dropped_non_polygonal=total_dropped,
            elapsed_seconds=round(time.monotonic() - t0, 2),
        )
        print(
            f"[ingest:{name}] DONE: {total_features:,} valid polygons "
            f"(repaired={total_repaired}, dropped={total_dropped}) in {info['elapsed_seconds']}s -> {sz/1024/1024:.1f} MiB",
            flush=True,
        )
    except Exception as exc:
        if writer is not None:
            writer.close()
        tmp_path.unlink(missing_ok=True)
        info["failure"] = f"{type(exc).__name__}: {exc}"
        print(f"[ingest:{name}] FAILED: {info['failure']}", flush=True)
    finally:
        gc.collect()
    return info


def ingest_icmbio_wfs() -> dict:
    name = "icmbio_uc"
    out_path = SOURCES_DIR / f"{name}.parquet"
    t0 = time.monotonic()
    info = {
        "name": name,
        "coverage": "nao_coberto",
        "official_catalog": ICMBIO_WFS["official_catalog"],
        "endpoint": ICMBIO_WFS["endpoint"],
        "layer": ICMBIO_WFS["layer"],
        "retrieved_at_utc": utc_now(),
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(45.0, connect=15.0), follow_redirects=True) as client:
            print(f"[ingest:{name}] Downloading WFS {ICMBIO_WFS['layer']}...", flush=True)
            resp = client.get(
                ICMBIO_WFS["endpoint"],
                params={
                    "service": "WFS",
                    "version": "2.0.0",
                    "request": "GetFeature",
                    "typeNames": ICMBIO_WFS["layer"],
                    "srsName": BOX_CRS,
                    "outputFormat": "application/json",
                    "propertyName": "the_geom",
                },
            )
            resp.raise_for_status()
            payload = resp.json()
            feats = payload.get("features") or []
            info["matched_features"] = len(feats)

        ids: list[str] = []
        geoms: list[shapely.Geometry] = []
        repaired = 0
        dropped = 0
        for idx, f in enumerate(feats):
            gdict = f.get("geometry")
            if not gdict:
                dropped += 1
                continue
            rg, was_rep = repair_polygonal(shape(gdict))
            if rg is None:
                dropped += 1
                continue
            ids.append(str(f.get("id") or idx))
            geoms.append(rg)
            repaired += int(was_rep)

        meta = write_source_geoparquet(out_path, ids, geoms, GEO_CRS)
        info.update(meta)
        info.update(
            coverage="coberto",
            repaired_features=repaired,
            dropped_non_polygonal=dropped,
            elapsed_seconds=round(time.monotonic() - t0, 2),
        )
        print(f"[ingest:{name}] DONE: {len(ids):,} valid polygons (repaired={repaired}, dropped={dropped}) in {info['elapsed_seconds']}s -> {meta['bytes']/1024/1024:.1f} MiB", flush=True)
    except Exception as exc:
        info["failure"] = f"{type(exc).__name__}: {exc}"
        print(f"[ingest:{name}] FAILED: {info['failure']}", flush=True)
    return info


def _download_and_extract_prodes_biome(biome: str, url: str) -> dict:
    """Download one TerraBrasilis PRODES biome zip (with retries & strict timeout), save per-biome parquet."""
    t0 = time.monotonic()
    biome_pq = SOURCES_DIR / f"_prodes_{biome}.parquet"
    biome_meta_path = SOURCES_DIR / f"_prodes_{biome}.meta.json"
    if biome_pq.is_file() and biome_meta_path.is_file():
        cached = json.loads(biome_meta_path.read_text())
        if cached.get("state") == "disponivel" and file_sha256(biome_pq) == cached.get("biome_parquet_sha256"):
            print(f"  [prodes:{biome}] Reusing cached biome parquet ({cached['features_2019plus']:,} polygons)", flush=True)
            return cached

    rec = {"biome": biome, "url": url, "retrieved_at_utc": utc_now(), "state": "indisponivel"}
    with tempfile.TemporaryDirectory(prefix=f"prodes_{biome}_") as td:
        td_path = Path(td)
        zip_path = td_path / f"{biome}.zip"
        last_err: Exception | None = None
        for attempt in range(3):
            h = hashlib.sha256()
            total_bytes = 0
            try:
                with httpx.Client(timeout=httpx.Timeout(45.0, connect=15.0), follow_redirects=True) as client:
                    with client.stream("GET", url) as resp:
                        resp.raise_for_status()
                        rec["http_status"] = resp.status_code
                        with zip_path.open("wb") as f:
                            for chunk in resp.iter_bytes(1024 * 512):
                                f.write(chunk)
                                h.update(chunk)
                                total_bytes += len(chunk)
                rec["zip_bytes"] = total_bytes
                rec["zip_sha256"] = h.hexdigest()
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                print(f"  [prodes:{biome}] Attempt {attempt+1}/3 failed: {exc}; retrying...", flush=True)
                time.sleep(3.0 * (attempt + 1))
        if last_err is not None:
            raise last_err

        with zipfile.ZipFile(zip_path) as zf:
            shp_names = [n for n in zf.namelist() if n.lower().endswith(".shp")]
            if not shp_names:
                raise ValueError(f"No .shp found in {url}")
            zf.extractall(td_path)
            shp_path = td_path / shp_names[0]

        con = duckdb.connect()
        con.execute("LOAD spatial;")
        rows = con.execute(
            f"""
            SELECT
                COALESCE(CAST(uuid AS VARCHAR), CAST(OGC_FID AS VARCHAR)) AS fid,
                CAST(year AS INTEGER) AS yr,
                ST_AsWKB(geom) AS wkb
            FROM ST_Read('{shp_path.as_posix()}')
            WHERE year >= 2019 AND geom IS NOT NULL
            """
        ).fetchall()
        con.close()

        raw_fids = [f"{biome}:{fid}" for fid, _, _ in rows]
        raw_years = [int(yr) for _, yr, _ in rows]
        raw_geoms = shapely.from_wkb([bytes(wkb) for _, _, wkb in rows], on_invalid="ignore")
        del rows
        keep_idx, geoms, repaired, dropped = repair_polygonal_batch(raw_geoms)
        del raw_geoms
        ids = [raw_fids[i] for i in keep_idx]
        years = [raw_years[i] for i in keep_idx]

        bmeta = write_source_geoparquet(
            biome_pq,
            ids,
            geoms,
            crs_str="EPSG:4674",
            extra_cols={
                "year": pa.array(years, type=pa.int16()),
                "biome": pa.array([biome] * len(ids), type=pa.string()),
            },
        )
        del geoms

        rec.update(
            state="disponivel",
            biome_parquet=biome_pq.name,
            biome_parquet_sha256=bmeta["sha256"],
            features_2019plus=len(ids),
            features_2021plus=sum(1 for y in years if y >= 2021),
            repaired_features=repaired,
            dropped_non_polygonal=dropped,
            elapsed_seconds=round(time.monotonic() - t0, 2),
        )
        biome_meta_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n")
        print(
            f"  [prodes:{biome}] {rec['zip_bytes']/1024/1024:.1f} MiB zip -> {len(ids):,} polygons >=2019 "
            f"({rec['features_2021plus']:,} >=2021, rep={repaired}, drop={dropped}) in {rec['elapsed_seconds']}s",
            flush=True,
        )
        gc.collect()
        return rec


def ingest_inpe_prodes() -> dict:
    name = "inpe_prodes"
    out_path = SOURCES_DIR / f"{name}.parquet"
    t0 = time.monotonic()
    info = {
        "name": name,
        "coverage": "nao_coberto",
        "official_catalog": "https://terrabrasilis.dpi.inpe.br/downloads/",
        "endpoint": "https://terrabrasilis.dpi.inpe.br/download/dataset/",
        "layer": "yearly_deforestation_all_6_biomes (year >= 2019)",
        "cutoffs": {
            "prodes_2019": "year >= 2019 (CMN 5.193 / 5.303 — pos-31/07/2019)",
            "prodes_2021": "year >= 2021 (EUDR — pos-31/12/2020)",
        },
        "retrieved_at_utc": utc_now(),
        "biomes": {},
    }
    try:
        print(f"[ingest:{name}] Downloading & filtering all 6 Brazilian biomes (year >= 2019)...", flush=True)
        # Process 2 biomes concurrently with per-biome disk cache and retry resilience
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = {
                pool.submit(_download_and_extract_prodes_biome, biome, url): biome
                for biome, url in PRODES_BIOME_URLS.items()
            }
            for fut in as_completed(futs):
                biome = futs[fut]
                try:
                    info["biomes"][biome] = fut.result()
                except Exception as exc:
                    info["biomes"][biome] = {
                        "biome": biome,
                        "url": PRODES_BIOME_URLS[biome],
                        "state": "indisponivel",
                        "failure": f"{type(exc).__name__}: {exc}",
                    }
                    print(f"  [prodes:{biome}] FAILED after retries: {exc}", flush=True)

        available_biomes = [b for b, m in sorted(info["biomes"].items()) if m.get("state") == "disponivel"]
        if not available_biomes:
            raise ValueError("No PRODES biome could be downloaded")

        # Streaming merge of per-biome parquets into unified inpe_prodes.parquet (low RAM)
        tmp_path = out_path.with_suffix(".parquet.tmp")
        writer: pq.ParquetWriter | None = None
        total_2019 = 0
        total_2021 = 0
        total_repaired = 0
        total_dropped = 0
        try:
            for biome in available_biomes:
                bpq = SOURCES_DIR / info["biomes"][biome]["biome_parquet"]
                pf = pq.ParquetFile(bpq)
                if writer is None:
                    writer = pq.ParquetWriter(tmp_path, pf.schema_arrow, compression="zstd")
                for batch in pf.iter_batches(batch_size=100_000):
                    writer.write_batch(batch)
                total_2019 += info["biomes"][biome]["features_2019plus"]
                total_2021 += info["biomes"][biome]["features_2021plus"]
                total_repaired += info["biomes"][biome]["repaired_features"]
                total_dropped += info["biomes"][biome]["dropped_non_polygonal"]
        finally:
            if writer is not None:
                writer.close()

        tmp_path.replace(out_path)
        # Clean up temporary per-biome cache files now that unified file is complete
        for biome in available_biomes:
            (SOURCES_DIR / f"_prodes_{biome}.parquet").unlink(missing_ok=True)
            (SOURCES_DIR / f"_prodes_{biome}.meta.json").unlink(missing_ok=True)

        info.update(
            file=out_path.name,
            bytes=out_path.stat().st_size,
            sha256=file_sha256(out_path),
            features=total_2019,
            crs="EPSG:4674",
            coverage="coberto",
            biomes_covered=available_biomes,
            features_2019plus=total_2019,
            features_2021plus=total_2021,
            repaired_features=total_repaired,
            dropped_non_polygonal=total_dropped,
            elapsed_seconds=round(time.monotonic() - t0, 2),
        )
        print(
            f"[ingest:{name}] DONE: {total_2019:,} total PRODES >=2019 polygons "
            f"({total_2021:,} >=2021, biomes={len(available_biomes)}/6) in {info['elapsed_seconds']}s -> {info['bytes']/1024/1024:.1f} MiB",
            flush=True,
        )
    except Exception as exc:
        info["failure"] = f"{type(exc).__name__}: {exc}"
        print(f"[ingest:{name}] FAILED: {info['failure']}", flush=True)
    return info


def _recover_existing_prodes_meta(existing_rec: dict | None) -> dict | None:
    """Verify an already-written inpe_prodes.parquet on disk and build full manifest metadata without redownloading."""
    out_path = SOURCES_DIR / "inpe_prodes.parquet"
    if not out_path.is_file():
        return None
    try:
        pf = pq.ParquetFile(out_path)
        cols = set(pf.schema_arrow.names)
        if not {"source_feature_id", "xmin", "ymin", "xmax", "ymax", "year", "biome", "geometry"} <= cols:
            return None
        con = duckdb.connect()
        biome_rows = con.execute(
            f"""
            SELECT biome, COUNT(*) AS n19, COUNT(*) FILTER (WHERE year >= 2021) AS n21
            FROM read_parquet('{out_path.as_posix()}')
            GROUP BY biome ORDER BY biome
            """
        ).fetchall()
        con.close()
        if not biome_rows:
            return None
        prev_biomes = (existing_rec or {}).get("biomes") or {}
        biomes_meta: dict[str, dict] = {}
        total_19 = 0
        total_21 = 0
        for biome, n19, n21 in biome_rows:
            total_19 += int(n19)
            total_21 += int(n21)
            prev_b = prev_biomes.get(biome, {})
            biomes_meta[biome] = {
                "biome": biome,
                "url": PRODES_BIOME_URLS.get(biome, prev_b.get("url", "")),
                "state": "disponivel",
                "features_2019plus": int(n19),
                "features_2021plus": int(n21),
                **({k: prev_b[k] for k in ("retrieved_at_utc", "http_status", "zip_bytes", "zip_sha256") if k in prev_b}),
            }
        sha = file_sha256(out_path)
        sz = out_path.stat().st_size
        return {
            "name": "inpe_prodes",
            "coverage": "coberto",
            "official_catalog": "https://terrabrasilis.dpi.inpe.br/downloads/",
            "endpoint": "https://terrabrasilis.dpi.inpe.br/download/dataset/",
            "layer": "yearly_deforestation_all_6_biomes (year >= 2019)",
            "cutoffs": {
                "prodes_2019": "year >= 2019 (CMN 5.193 / 5.303 — pos-31/07/2019)",
                "prodes_2021": "year >= 2021 (EUDR — pos-31/12/2020)",
            },
            "retrieved_at_utc": (existing_rec or {}).get("retrieved_at_utc") or utc_now(),
            "file": out_path.name,
            "bytes": sz,
            "sha256": sha,
            "features": total_19,
            "crs": "EPSG:4674",
            "biomes_covered": sorted(biomes_meta.keys()),
            "features_2019plus": total_19,
            "features_2021plus": total_21,
            "biomes": biomes_meta,
        }
    except Exception:
        return None


def run_ingest(skip_existing: bool = False) -> dict[str, dict]:
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    existing: dict[str, dict] = {}
    if SOURCES_MANIFEST_PATH.is_file():
        existing = json.loads(SOURCES_MANIFEST_PATH.read_text())

    results: dict[str, dict] = {}

    def _can_skip(key: str) -> bool:
        if not skip_existing:
            return False
        rec = existing.get(key)
        p = SOURCES_DIR / f"{key}.parquet"
        return bool(rec and rec.get("coverage") == "coberto" and p.is_file() and file_sha256(p) == rec.get("sha256"))

    def _save(key: str, meta: dict) -> None:
        results[key] = meta
        tmp_manifest = SOURCES_MANIFEST_PATH.with_suffix(".json.tmp")
        tmp_manifest.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
        tmp_manifest.replace(SOURCES_MANIFEST_PATH)

    # First register already-verified sources so manifest is always complete
    pending_arcgis: list[tuple[str, dict]] = []
    for key, cfg in ARCGIS_SOURCES.items():
        if _can_skip(key):
            print(f"[ingest:{key}] Skipping (already verified SHA-256)", flush=True)
            results[key] = existing[key]
        else:
            pending_arcgis.append((key, cfg))

    need_icmbio = not _can_skip("icmbio_uc")
    if not need_icmbio:
        print("[ingest:icmbio_uc] Skipping (already verified SHA-256)", flush=True)
        results["icmbio_uc"] = existing["icmbio_uc"]

    need_prodes = not _can_skip("inpe_prodes")
    if not need_prodes:
        print("[ingest:inpe_prodes] Skipping (already verified SHA-256)", flush=True)
        results["inpe_prodes"] = existing["inpe_prodes"]
    elif skip_existing:
        recovered = _recover_existing_prodes_meta(existing.get("inpe_prodes"))
        if recovered is not None:
            print(
                f"[ingest:inpe_prodes] Recovered valid on-disk parquet "
                f"({recovered['features_2019plus']:,} >=2019, {recovered['features_2021plus']:,} >=2021, "
                f"biomes={len(recovered['biomes_covered'])}/6, sha256={recovered['sha256'][:12]}...)",
                flush=True,
            )
            _save("inpe_prodes", recovered)
            need_prodes = False

    # Run any remaining ingestions sequentially to keep RAM strictly bounded (< 500 MiB)
    for key, cfg in pending_arcgis:
        _save(key, ingest_arcgis_source(key, cfg))
    if need_icmbio:
        _save("icmbio_uc", ingest_icmbio_wfs())
    if need_prodes:
        _save("inpe_prodes", ingest_inpe_prodes())

    # Persist final sources manifest atomically
    tmp_manifest = SOURCES_MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_manifest.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    tmp_manifest.replace(SOURCES_MANIFEST_PATH)
    return results


# ---------------------------------------------------------------------------
# Stage 2: Streaming Spatial Screening in EPSG:6933 across all 27 UFs
# ---------------------------------------------------------------------------

def _make_projector(src_crs: str = "EPSG:4674"):
    tr = Transformer.from_crs(CRS.from_user_input(src_crs), AREA_CRS, always_xy=True)

    def _xy(coords: np.ndarray) -> np.ndarray:
        x, y = tr.transform(coords[:, 0], coords[:, 1])
        return np.column_stack((x, y))

    return _xy


@dataclass
class LayerIndex:
    covered: bool
    geoms: np.ndarray | None = None
    ids: np.ndarray | None = None
    tree: STRtree | None = None
    years: np.ndarray | None = None


def _load_uf_layer(source_path: Path, uf_bbox: tuple[float, float, float, float], projector, read_year: bool = False) -> LayerIndex:
    """Read source Parquet row-group by row-group (single-threaded, low RAM), explode MultiPolygons, build STRtree."""
    if not source_path.is_file():
        return LayerIndex(covered=False)
    x0, y0, x1, y1 = uf_bbox
    pad = 0.05
    pf = pq.ParquetFile(source_path)

    geom_chunks: list[np.ndarray] = []
    id_chunks: list[np.ndarray] = []
    year_chunks: list[np.ndarray] = []

    data_cols = ["source_feature_id", "geometry"] + (["year"] if read_year else [])
    for rg in range(pf.num_row_groups):
        # Read only lightweight bbox floats first to skip non-overlapping row groups with zero WKB decode
        bb_tab = pf.read_row_group(rg, columns=["xmin", "ymin", "xmax", "ymax"], use_threads=False)
        xmin = bb_tab.column("xmin").to_numpy(zero_copy_only=False)
        ymin = bb_tab.column("ymin").to_numpy(zero_copy_only=False)
        xmax = bb_tab.column("xmax").to_numpy(zero_copy_only=False)
        ymax = bb_tab.column("ymax").to_numpy(zero_copy_only=False)
        mask = (xmin <= x1 + pad) & (xmax >= x0 - pad) & (ymin <= y1 + pad) & (ymax >= y0 - pad)
        del bb_tab, xmin, ymin, xmax, ymax
        if not mask.any():
            continue

        tab = pf.read_row_group(rg, columns=data_cols, use_threads=False)
        tab = tab.filter(pa.array(mask))
        del mask
        if tab.num_rows == 0:
            del tab
            continue

        # Process in 25k sub-slices so WKB + projected arrays never spike RAM
        for start in range(0, tab.num_rows, 25_000):
            sl = tab.slice(start, 25_000)
            raw_geoms = shapely.from_wkb(sl.column("geometry").to_pylist(), on_invalid="ignore")
            proj = shapely.transform(raw_geoms, projector)
            del raw_geoms

            valid = (
                ~shapely.is_missing(proj)
                & ~shapely.is_empty(proj)
                & shapely.is_valid(proj)
                & (shapely.area(proj) > MIN_AREA_M2)
            )
            invalid_idx = np.flatnonzero(~valid & ~shapely.is_missing(proj))
            for i in invalid_idx:
                rg_geom, _ = repair_polygonal(proj[i])
                if rg_geom is not None and rg_geom.area > MIN_AREA_M2:
                    proj[i] = rg_geom
                    valid[i] = True

            if not valid.any():
                del proj, sl
                continue

            proj = proj[valid]
            ids_b = np.asarray(sl.column("source_feature_id").to_pylist(), dtype=object)[valid]
            years_b = sl.column("year").to_numpy(zero_copy_only=False)[valid].astype(np.int16) if read_year else None
            del sl

            # Explode MultiPolygons into constituent Polygons for tight STRtree bboxes (preserves source_feature_id)
            parts, part_idx = shapely.get_parts(proj, return_index=True)
            del proj
            if len(parts) == 0:
                continue
            part_ok = ~shapely.is_empty(parts) & (shapely.area(parts) > MIN_AREA_M2)
            if not part_ok.all():
                parts = parts[part_ok]
                part_idx = part_idx[part_ok]
            if len(parts) == 0:
                continue

            geom_chunks.append(parts)
            id_chunks.append(ids_b[part_idx])
            if read_year and years_b is not None:
                year_chunks.append(years_b[part_idx])
        del tab

    if not geom_chunks:
        return LayerIndex(
            covered=True,
            geoms=np.empty(0, dtype=object),
            ids=np.empty(0, dtype=object),
            tree=None,
            years=np.empty(0, dtype=np.int16) if read_year else None,
        )

    all_geoms = np.concatenate(geom_chunks)
    all_ids = np.concatenate(id_chunks)
    all_years = np.concatenate(year_chunks) if read_year else None
    del geom_chunks, id_chunks, year_chunks
    # Prepare large polygons (>100 coords) for O(log V) covers() fast-path
    if len(all_geoms) > 0:
        large_mask = shapely.get_num_coordinates(all_geoms) > 100
        if large_mask.any():
            shapely.prepare(all_geoms[large_mask])
    tree = STRtree(all_geoms) if len(all_geoms) else None
    return LayerIndex(covered=True, geoms=all_geoms, ids=all_ids, tree=tree, years=all_years)


def _screen_prodes_batch(
    layer: LayerIndex,
    valid_geoms: np.ndarray,
    valid_areas: np.ndarray,
    valid_positions: np.ndarray,
    n_batch: int,
) -> tuple[
    tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[int, shapely.Geometry]],
    tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, None],
]:
    """Single-pass screening for both prodes_2019 (year >= 2019) and prodes_2021 (year >= 2021) using one STRtree."""
    if not layer.covered:
        st19 = np.full(n_batch, "nao_avaliado", dtype=object)
        st21 = np.full(n_batch, "nao_avaliado", dtype=object)
        z_i = np.zeros(n_batch, dtype=np.int32)
        z_f = np.zeros(n_batch, dtype=np.float32)
        return (st19, z_i.copy(), z_f.copy(), z_f.copy(), {}), (st21, z_i.copy(), z_f.copy(), z_f.copy(), None)

    st19 = np.full(n_batch, "nao_avaliado", dtype=object)
    st19[valid_positions] = "sem_intersecao"
    cnt19 = np.zeros(n_batch, dtype=np.int32)
    aha19 = np.zeros(n_batch, dtype=np.float32)
    pct19 = np.zeros(n_batch, dtype=np.float32)
    unions19: dict[int, shapely.Geometry] = {}

    st21 = np.full(n_batch, "nao_avaliado", dtype=object)
    st21[valid_positions] = "sem_intersecao"
    cnt21 = np.zeros(n_batch, dtype=np.int32)
    aha21 = np.zeros(n_batch, dtype=np.float32)
    pct21 = np.zeros(n_batch, dtype=np.float32)

    if layer.tree is None or len(valid_geoms) == 0 or layer.years is None:
        return (st19, cnt19, aha19, pct19, unions19), (st21, cnt21, aha21, pct21, None)

    q_idx, t_idx = layer.tree.query(valid_geoms, predicate="intersects")
    if len(q_idx) == 0:
        return (st19, cnt19, aha19, pct19, unions19), (st21, cnt21, aha21, pct21, None)

    order = np.argsort(q_idx, kind="mergesort")
    q_sorted = q_idx[order]
    t_sorted = t_idx[order]
    uniq_q, start_idx = np.unique(q_sorted, return_index=True)
    splits = np.split(t_sorted, start_idx[1:])

    src_geoms = layer.geoms
    src_ids = layer.ids
    src_years = layer.years

    for qi, cand_indices in zip(uniq_q, splits):
        row_pos = int(valid_positions[qi])
        g = valid_geoms[qi]
        g_area = float(valid_areas[qi])
        try:
            parts = shapely.intersection(g, src_geoms[cand_indices])
            part_areas = shapely.area(parts)
            pos_mask = part_areas > MIN_AREA_M2
            if not pos_mask.any():
                continue

            pos_parts = parts[pos_mask]
            pos_cands = cand_indices[pos_mask]
            merged19 = pos_parts[0] if len(pos_parts) == 1 else shapely.union_all(pos_parts)
            area19 = float(shapely.area(merged19))
            if area19 > MIN_AREA_M2:
                st19[row_pos] = "intersecao"
                cnt19[row_pos] = len(set(src_ids[pos_cands].tolist()))
                aha19[row_pos] = np.float32(area19 / 10_000.0)
                pct19[row_pos] = np.float32(min(100.0, 100.0 * area19 / g_area))
                unions19[row_pos] = merged19

                # Subset >= 2021 without re-running STRtree or shapely.intersection!
                m21 = src_years[pos_cands] >= 2021
                if m21.any():
                    parts21 = pos_parts[m21]
                    merged21 = parts21[0] if len(parts21) == 1 else shapely.union_all(parts21)
                    area21 = float(shapely.area(merged21))
                    if area21 > MIN_AREA_M2:
                        st21[row_pos] = "intersecao"
                        cnt21[row_pos] = len(set(src_ids[pos_cands[m21]].tolist()))
                        aha21[row_pos] = np.float32(area21 / 10_000.0)
                        pct21[row_pos] = np.float32(min(100.0, 100.0 * area21 / g_area))
        except GEOSException:
            st19[row_pos] = "nao_avaliado"
            cnt19[row_pos] = 0
            aha19[row_pos] = np.float32(0.0)
            pct19[row_pos] = np.float32(0.0)
            st21[row_pos] = "nao_avaliado"
            cnt21[row_pos] = 0
            aha21[row_pos] = np.float32(0.0)
            pct21[row_pos] = np.float32(0.0)

    return (st19, cnt19, aha19, pct19, unions19), (st21, cnt21, aha21, pct21, None)


def _screen_layer_batch(
    layer: LayerIndex,
    valid_geoms: np.ndarray,
    valid_areas: np.ndarray,
    valid_positions: np.ndarray,
    n_batch: int,
    return_hit_unions: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[int, shapely.Geometry] | None]:
    """Vectorized STRtree + prepared intersects pruning, exact union_all intersection only on hits."""
    if not layer.covered:
        status = np.full(n_batch, "nao_avaliado", dtype=object)
        counts = np.zeros(n_batch, dtype=np.int32)
        areas_ha = np.zeros(n_batch, dtype=np.float32)
        pcts = np.zeros(n_batch, dtype=np.float32)
        return status, counts, areas_ha, pcts, ({} if return_hit_unions else None)

    status = np.full(n_batch, "nao_avaliado", dtype=object)
    status[valid_positions] = "sem_intersecao"
    counts = np.zeros(n_batch, dtype=np.int32)
    areas_ha = np.zeros(n_batch, dtype=np.float32)
    pcts = np.zeros(n_batch, dtype=np.float32)
    hit_unions: dict[int, shapely.Geometry] | None = {} if return_hit_unions else None

    if layer.tree is None or len(valid_geoms) == 0:
        return status, counts, areas_ha, pcts, hit_unions

    # C-level STRtree + GEOS PreparedGeometry intersects check!
    q_idx, t_idx = layer.tree.query(valid_geoms, predicate="intersects")
    if len(q_idx) == 0:
        return status, counts, areas_ha, pcts, hit_unions

    # Group candidate target indices per querying property
    order = np.argsort(q_idx, kind="mergesort")
    q_sorted = q_idx[order]
    t_sorted = t_idx[order]
    uniq_q, start_idx = np.unique(q_sorted, return_index=True)
    splits = np.split(t_sorted, start_idx[1:])

    src_geoms = layer.geoms
    src_ids = layer.ids

    for qi, cand_indices in zip(uniq_q, splits):
        row_pos = int(valid_positions[qi])
        g = valid_geoms[qi]
        g_area = float(valid_areas[qi])
        try:
            cand_geoms = src_geoms[cand_indices]
            # Fast-path: if any prepared source polygon completely covers g, union_area == g_area with zero GEOS overlay!
            cov_mask = shapely.covers(cand_geoms, g)
            if cov_mask.any():
                if cov_mask.all():
                    hit_ids = src_ids[cand_indices]
                else:
                    # Only compute exact positive-area test on non-covering candidates to get exact distinct feature count
                    rem_idx = cand_indices[~cov_mask]
                    rem_parts = shapely.intersection(g, src_geoms[rem_idx])
                    rem_pos = shapely.area(rem_parts) > MIN_AREA_M2
                    hit_ids = np.concatenate((src_ids[cand_indices[cov_mask]], src_ids[rem_idx[rem_pos]]))
                status[row_pos] = "intersecao"
                counts[row_pos] = len(set(hit_ids.tolist()))
                areas_ha[row_pos] = np.float32(g_area / 10_000.0)
                pcts[row_pos] = np.float32(100.0)
                if hit_unions is not None:
                    hit_unions[row_pos] = g
                continue

            parts = shapely.intersection(g, cand_geoms)
            part_areas = shapely.area(parts)
            pos_mask = part_areas > MIN_AREA_M2
            if not pos_mask.any():
                continue
            pos_parts = parts[pos_mask]
            merged = pos_parts[0] if len(pos_parts) == 1 else shapely.union_all(pos_parts)
            inter_area = float(shapely.area(merged))
            if inter_area <= MIN_AREA_M2:
                continue
            hit_ids = src_ids[cand_indices[pos_mask]]
            cnt = len(set(hit_ids.tolist()))
            status[row_pos] = "intersecao"
            counts[row_pos] = cnt
            areas_ha[row_pos] = np.float32(inter_area / 10_000.0)
            pcts[row_pos] = np.float32(min(100.0, 100.0 * inter_area / g_area))
            if hit_unions is not None:
                hit_unions[row_pos] = merged
        except GEOSException:
            status[row_pos] = "nao_avaliado"
            counts[row_pos] = 0
            areas_ha[row_pos] = np.float32(0.0)
            pcts[row_pos] = np.float32(0.0)

    return status, counts, areas_ha, pcts, hit_unions


def _expected_output_schema() -> pa.Schema:
    fields: list[pa.Field] = [
        pa.field("cod_imovel", pa.string()),
        pa.field("uf", pa.string()),
        pa.field("area_imovel_eq_ha", pa.float64()),
    ]
    for theme in THEMES:
        fields.extend([
            pa.field(f"{theme}_status", pa.string()),
            pa.field(f"{theme}_count", pa.int32()),
            pa.field(f"{theme}_area_ha", pa.float32()),
            pa.field(f"{theme}_pct", pa.float32()),
        ])
    fields.append(pa.field("asv_reconciliation_status", pa.string()))
    return pa.schema(fields)


def _duckdb_uf_stats(parquet_path: Path) -> tuple[dict[str, dict[str, int]], dict[str, int], int]:
    """Compute per-theme and ASV reconciliation status counts via DuckDB without loading table into Python RAM."""
    con = duckdb.connect()
    con.execute("SET memory_limit='512MB'; SET threads=2;")
    p = parquet_path.as_posix()
    uf_theme_counts: dict[str, dict[str, int]] = {}
    for theme in THEMES:
        rows = con.execute(
            f"SELECT {theme}_status, COUNT(*) FROM read_parquet('{p}') GROUP BY 1"
        ).fetchall()
        uf_theme_counts[theme] = {str(k): int(v) for k, v in rows}
    asv_rows = con.execute(
        f"SELECT asv_reconciliation_status, COUNT(*) FROM read_parquet('{p}') GROUP BY 1"
    ).fetchall()
    asv_reconc_counts = {str(k): int(v) for k, v in asv_rows}
    invalid_car = int(
        con.execute(
            f"SELECT COUNT(*) FROM read_parquet('{p}') WHERE area_imovel_eq_ha = 0.0"
        ).fetchone()[0]
    )
    con.close()
    return uf_theme_counts, asv_reconc_counts, invalid_car


def process_single_uf(uf: str, sources_coverage: dict[str, bool]) -> dict:
    """Stream one UF partition in 10k chunks, screen all 7 layers in EPSG:6933, write sorted ZSTD parquet atomically."""
    t0 = time.monotonic()
    in_path = ENRICHED_DIR / f"uf={uf}" / "data.parquet"
    out_uf_dir = OUT_DIR / f"uf={uf}"
    out_uf_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_uf_dir / "data.parquet"
    unsorted_tmp = out_uf_dir / "data.parquet.unsorted.tmp"
    sorted_tmp = out_uf_dir / "data.parquet.tmp"

    # Fast UF bounding box scan via DuckDB (clamped to valid Brazil domain to ignore corrupt coordinate outliers)
    con = duckdb.connect()
    con.execute("SET memory_limit='512MB'; SET threads=2;")
    bbox_row = con.execute(
        f"""
        SELECT MIN(xmin), MIN(ymin), MAX(xmax), MAX(ymax), COUNT(*)
        FROM read_parquet('{in_path.as_posix()}')
        WHERE xmin IS NOT NULL AND ymin IS NOT NULL AND xmax IS NOT NULL AND ymax IS NOT NULL
          AND xmin >= -75.0 AND xmax <= -28.0 AND ymin >= -35.0 AND ymax <= 6.5
        """
    ).fetchone()
    con.close()
    uf_bbox = (float(bbox_row[0]), float(bbox_row[1]), float(bbox_row[2]), float(bbox_row[3]))

    projector = _make_projector("EPSG:4674")

    # Load only source polygons intersecting this UF's bbox (exploded into individual polygons, single PRODES tree)
    layers: dict[str, LayerIndex] = {}
    for theme in ("ibama", "funai_ti", "icmbio_uc", "quilombola", "cnfp_b", "sinaflor_asv"):
        src_key = THEME_TO_SOURCE[theme]
        if sources_coverage.get(src_key, False):
            layers[theme] = _load_uf_layer(SOURCES_DIR / f"{src_key}.parquet", uf_bbox, projector, read_year=False)
        else:
            layers[theme] = LayerIndex(covered=False)

    if sources_coverage.get("inpe_prodes", False):
        layers["prodes_2019"] = _load_uf_layer(SOURCES_DIR / "inpe_prodes.parquet", uf_bbox, projector, read_year=True)
    else:
        layers["prodes_2019"] = LayerIndex(covered=False)

    uf_layers_loaded = {
        t: (len(layers[t].geoms) if layers[t].geoms is not None else 0)
        for t in ("ibama", "funai_ti", "icmbio_uc", "quilombola", "cnfp_b", "prodes_2019", "sinaflor_asv")
    }
    if layers["prodes_2019"].years is not None:
        uf_layers_loaded["prodes_2021"] = int((layers["prodes_2019"].years >= 2021).sum())
    else:
        uf_layers_loaded["prodes_2021"] = 0

    out_schema = _expected_output_schema()
    pf = pq.ParquetFile(in_path)
    total_rows = 0
    invalid_car_geoms = 0
    prodes_covered = layers["prodes_2019"].covered
    sinaflor_covered = layers["sinaflor_asv"].covered

    unsorted_tmp.unlink(missing_ok=True)
    sorted_tmp.unlink(missing_ok=True)
    writer = pq.ParquetWriter(unsorted_tmp, out_schema, compression="zstd", use_dictionary=True)
    try:
        for rb in pf.iter_batches(batch_size=BATCH_SIZE, columns=["cod_imovel", "uf", "geometry"]):
            n = rb.num_rows
            total_rows += n
            cod_arr = rb.column("cod_imovel")
            uf_arr = rb.column("uf")

            raw_geoms = shapely.from_wkb(rb.column("geometry").to_pylist(), on_invalid="ignore")
            raw_bounds = shapely.bounds(raw_geoms)
            ok = (
                ~shapely.is_missing(raw_geoms)
                & np.isin(shapely.get_type_id(raw_geoms), [3, 6])
                & ~shapely.is_empty(raw_geoms)
                & np.isfinite(raw_bounds).all(axis=1)
                & (raw_bounds[:, 0] >= -180.0)
                & (raw_bounds[:, 2] <= 180.0)
                & (raw_bounds[:, 1] >= -86.0)
                & (raw_bounds[:, 3] <= 86.0)
                & shapely.is_valid(raw_geoms)
            )
            ok_pos = np.flatnonzero(ok)

            area_eq_ha = np.zeros(n, dtype=np.float64)
            if len(ok_pos) > 0:
                proj_ok = shapely.transform(raw_geoms[ok_pos], projector)
                proj_areas = shapely.area(proj_ok)
                proj_valid = (
                    np.isfinite(proj_areas)
                    & (proj_areas > MIN_AREA_M2)
                    & shapely.is_valid(proj_ok)
                )
                valid_positions = ok_pos[proj_valid]
                valid_geoms = proj_ok[proj_valid]
                valid_areas = proj_areas[proj_valid]
                area_eq_ha[valid_positions] = valid_areas / 10_000.0
                del proj_ok
            else:
                valid_positions = np.empty(0, dtype=np.int64)
                valid_geoms = np.empty(0, dtype=object)
                valid_areas = np.empty(0, dtype=np.float64)
            del raw_geoms, raw_bounds

            invalid_car_geoms += n - len(valid_positions)

            cols_dict: dict[str, pa.Array] = {
                "cod_imovel": pc.cast(cod_arr, pa.string()),
                "uf": pc.cast(uf_arr, pa.string()),
                "area_imovel_eq_ha": pa.array(area_eq_ha, type=pa.float64()),
            }

            theme_results: dict[str, tuple] = {}
            for theme in ("ibama", "funai_ti", "icmbio_uc", "quilombola", "cnfp_b", "sinaflor_asv"):
                need_unions = theme == "sinaflor_asv"
                theme_results[theme] = _screen_layer_batch(
                    layers[theme], valid_geoms, valid_areas, valid_positions, n, return_hit_unions=need_unions
                )

            p19_res, p21_res = _screen_prodes_batch(
                layers["prodes_2019"], valid_geoms, valid_areas, valid_positions, n
            )
            theme_results["prodes_2019"] = p19_res
            theme_results["prodes_2021"] = p21_res

            for theme in THEMES:
                st, cnt, aha, pct, _ = theme_results[theme]
                cols_dict[f"{theme}_status"] = pa.array(st.tolist(), type=pa.string())
                cols_dict[f"{theme}_count"] = pa.array(cnt, type=pa.int32())
                cols_dict[f"{theme}_area_ha"] = pa.array(aha, type=pa.float32())
                cols_dict[f"{theme}_pct"] = pa.array(pct, type=pa.float32())

            # Layer 7 neutral ASV reconciliation status (Do No Harm)
            p19_st, _, _, _, p19_unions = theme_results["prodes_2019"]
            asv_st, _, _, _, asv_unions = theme_results["sinaflor_asv"]
            reconc = np.full(n, "nao_aplicavel", dtype=object)
            if not prodes_covered or not sinaflor_covered:
                reconc[:] = "nao_avaliado"
            else:
                for idx in range(n):
                    ps = p19_st[idx]
                    as_ = asv_st[idx]
                    if ps == "nao_avaliado" or as_ == "nao_avaliado":
                        reconc[idx] = "nao_avaliado"
                    elif ps == "sem_intersecao":
                        reconc[idx] = "nao_aplicavel"
                    elif as_ == "sem_intersecao":
                        reconc[idx] = "sem_poligono_federal_conferencia_estadual"
                    else:
                        pg = p19_unions.get(idx) if p19_unions is not None else None
                        ag = asv_unions.get(idx) if asv_unions is not None else None
                        if pg is None or ag is None:
                            reconc[idx] = "sobreposicao_parcial_revisao_humana"
                        else:
                            try:
                                p_area = float(shapely.area(pg))
                                cov_area = float(shapely.area(shapely.intersection(pg, ag)))
                                ratio = cov_area / p_area if p_area > MIN_AREA_M2 else 0.0
                                if ratio >= ASV_FULL_COVERAGE_THRESHOLD:
                                    reconc[idx] = "asv_federal_publicada"
                                else:
                                    reconc[idx] = "sobreposicao_parcial_revisao_humana"
                            except GEOSException:
                                reconc[idx] = "sobreposicao_parcial_revisao_humana"

            cols_dict["asv_reconciliation_status"] = pa.array(reconc.tolist(), type=pa.string())
            writer.write_batch(pa.RecordBatch.from_pydict(cols_dict, schema=out_schema))

            del valid_geoms, valid_areas, valid_positions, theme_results, cols_dict
    finally:
        writer.close()

    # Release spatial indices before external sort to keep peak RAM strictly low
    del layers, pf
    gc.collect()

    # Bounded-memory DuckDB sort by cod_imovel ASC -> atomic write
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'; SET threads=2; SET preserve_insertion_order=false;")
    con.execute(
        f"""
        COPY (
            SELECT * FROM read_parquet('{unsorted_tmp.as_posix()}')
            ORDER BY cod_imovel ASC
        ) TO '{sorted_tmp.as_posix()}'
        (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 50000)
        """
    )
    con.close()
    unsorted_tmp.unlink(missing_ok=True)
    sorted_tmp.replace(out_path)

    uf_theme_counts, asv_reconc_counts, _ = _duckdb_uf_stats(out_path)
    elapsed = round(time.monotonic() - t0, 2)
    sz = out_path.stat().st_size
    gc.collect()

    print(
        f"[screen:{uf}] {total_rows:>9,} rows | {sz/1024/1024:5.1f} MiB | {elapsed:5.1f}s | "
        f"ibama={uf_theme_counts['ibama'].get('intersecao',0):,} "
        f"ti={uf_theme_counts['funai_ti'].get('intersecao',0):,} "
        f"uc={uf_theme_counts['icmbio_uc'].get('intersecao',0):,} "
        f"quil={uf_theme_counts['quilombola'].get('intersecao',0):,} "
        f"cnfp={uf_theme_counts['cnfp_b'].get('intersecao',0):,} "
        f"p19={uf_theme_counts['prodes_2019'].get('intersecao',0):,} "
        f"p21={uf_theme_counts['prodes_2021'].get('intersecao',0):,} "
        f"asv={uf_theme_counts['sinaflor_asv'].get('intersecao',0):,}",
        flush=True,
    )
    return {
        "uf": uf,
        "rows": total_rows,
        "invalid_car_geoms": invalid_car_geoms,
        "file": f"uf={uf}/data.parquet",
        "bytes": sz,
        "sha256": file_sha256(out_path),
        "elapsed_seconds": elapsed,
        "uf_bbox_epsg4674": [round(v, 5) for v in uf_bbox],
        "source_polygons_in_uf_bbox": uf_layers_loaded,
        "theme_counts": uf_theme_counts,
        "asv_reconciliation_counts": asv_reconc_counts,
    }


def _summarize_existing_uf(uf: str) -> dict | None:
    """If uf=<UF>/data.parquet already exists with exact expected rows and schema, reuse without recomputing."""
    in_path = ENRICHED_DIR / f"uf={uf}" / "data.parquet"
    out_path = OUT_DIR / f"uf={uf}" / "data.parquet"
    if not out_path.is_file():
        return None
    expected_rows = pq.ParquetFile(in_path).metadata.num_rows
    expected_cols = _expected_output_schema().names
    try:
        pf = pq.ParquetFile(out_path)
        if pf.metadata.num_rows != expected_rows or pf.schema_arrow.names != expected_cols:
            return None
        uf_theme_counts, asv_reconc_counts, invalid_car = _duckdb_uf_stats(out_path)
    except Exception:
        return None
    print(f"[screen:{uf}] Reusing existing verified parquet ({expected_rows:,} rows)", flush=True)
    return {
        "uf": uf,
        "rows": expected_rows,
        "invalid_car_geoms": invalid_car,
        "file": f"uf={uf}/data.parquet",
        "bytes": out_path.stat().st_size,
        "sha256": file_sha256(out_path),
        "elapsed_seconds": 0.0,
        "theme_counts": uf_theme_counts,
        "asv_reconciliation_counts": asv_reconc_counts,
    }


def run_screen(sources_meta: dict[str, dict], ufs: list[str], workers: int, skip_existing_ufs: bool = False) -> dict[str, dict]:
    sources_coverage = {k: (v.get("coverage") == "coberto") for k, v in sources_meta.items()}
    uf_summaries: dict[str, dict] = {}
    remaining: list[str] = []
    for u in ufs:
        if skip_existing_ufs:
            existing = _summarize_existing_uf(u)
            if existing is not None:
                uf_summaries[u] = existing
                continue
        remaining.append(u)

    # Cap workers at 2 to prevent memory spikes from concurrent spatial indices
    eff_workers = max(1, min(workers, 2))
    # Sort ascending by size in single-worker mode (fast UFs complete first for early checkpoints), descending for 2 workers
    ufs_ordered = sorted(
        remaining,
        key=lambda u: (ENRICHED_DIR / f"uf={u}" / "data.parquet").stat().st_size,
        reverse=(eff_workers > 1),
    )
    print(f"[screen] Running {len(ufs_ordered)} remaining UFs (skipped={len(uf_summaries)}) with workers={eff_workers} (batch_size={BATCH_SIZE:,})...", flush=True)
    if eff_workers <= 1:
        for u in ufs_ordered:
            uf_summaries[u] = process_single_uf(u, sources_coverage)
            gc.collect()
    elif ufs_ordered:
        with ProcessPoolExecutor(max_workers=eff_workers) as pool:
            futs = {pool.submit(process_single_uf, u, sources_coverage): u for u in ufs_ordered}
            for fut in as_completed(futs):
                u = futs[fut]
                uf_summaries[u] = fut.result()
    return dict(sorted(uf_summaries.items()))


def write_manifest(sources_meta: dict[str, dict], uf_summaries: dict[str, dict], total_elapsed: float) -> dict:
    total_rows = sum(v["rows"] for v in uf_summaries.values())
    total_invalid = sum(v["invalid_car_geoms"] for v in uf_summaries.values())
    parquets_bytes = sum(v["bytes"] for v in uf_summaries.values())
    sources_bytes = sum(
        p.stat().st_size for p in SOURCES_DIR.glob("*") if p.is_file()
    ) if SOURCES_DIR.is_dir() else 0

    national_theme_counts: dict[str, dict[str, int]] = {}
    for theme in THEMES:
        agg: dict[str, int] = {"intersecao": 0, "sem_intersecao": 0, "nao_avaliado": 0}
        for uinfo in uf_summaries.values():
            for st, c in uinfo["theme_counts"].get(theme, {}).items():
                agg[st] = agg.get(st, 0) + int(c)
        national_theme_counts[theme] = agg

    national_asv_reconc: dict[str, int] = {
        "nao_aplicavel": 0,
        "asv_federal_publicada": 0,
        "sobreposicao_parcial_revisao_humana": 0,
        "sem_poligono_federal_conferencia_estadual": 0,
        "nao_avaliado": 0,
    }
    for uinfo in uf_summaries.values():
        for st, c in uinfo["asv_reconciliation_counts"].items():
            national_asv_reconc[st] = national_asv_reconc.get(st, 0) + int(c)

    manifest = {
        "schema_version": 2,
        "generated_at_utc": utc_now(),
        "pass": "A (federal spatial screening only — no national IRU x IRU self-join)",
        "area_crs": AREA_CRS.to_string(),
        "min_intersection_area_m2": MIN_AREA_M2,
        "asv_full_coverage_threshold": ASV_FULL_COVERAGE_THRESHOLD,
        "batch_size": BATCH_SIZE,
        "ufs_count": len(uf_summaries),
        "total_imoveis": total_rows,
        "total_invalid_car_geoms": total_invalid,
        "total_elapsed_seconds": round(total_elapsed, 2),
        "size_summary": {
            "uf_parquets_bytes": parquets_bytes,
            "uf_parquets_mib": round(parquets_bytes / 1024 / 1024, 2),
            "sources_bytes": sources_bytes,
            "sources_mib": round(sources_bytes / 1024 / 1024, 2),
            "total_assessment_v2_bytes": parquets_bytes + sources_bytes,
            "total_assessment_v2_mib": round((parquets_bytes + sources_bytes) / 1024 / 1024, 2),
        },
        "coverage_by_source": {k: v.get("coverage", "nao_coberto") for k, v in sources_meta.items()},
        "coverage_by_theme": {
            t: sources_meta.get(THEME_TO_SOURCE[t], {}).get("coverage", "nao_coberto") for t in THEMES
        },
        "national_theme_counts": national_theme_counts,
        "national_asv_reconciliation_counts": national_asv_reconc,
        "sources": sources_meta,
        "ufs": uf_summaries,
    }
    tmp_manifest = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    tmp_manifest.replace(MANIFEST_PATH)
    return manifest


def discover_ufs() -> list[str]:
    return sorted(
        p.name.split("=", 1)[1]
        for p in ENRICHED_DIR.glob("uf=*")
        if p.is_dir() and (p / "data.parquet").is_file()
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["ingest", "screen", "all"], default="all")
    parser.add_argument("--workers", type=int, default=1, help="Parallel UF workers (default 1, max 2 for strict <1.5 GiB RAM)")
    parser.add_argument("--ufs", nargs="*", help="Optional subset of UFs (default: all 27 UFs)")
    parser.add_argument("--skip-existing-sources", action="store_true", help="Reuse verified source GeoParquets")
    parser.add_argument("--skip-existing-ufs", action="store_true", help="Reuse verified UF output Parquets")
    args = parser.parse_args()

    t_start = time.monotonic()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)

    if args.stage in ("ingest", "all"):
        sources_meta = run_ingest(skip_existing=args.skip_existing_sources)
    else:
        if not SOURCES_MANIFEST_PATH.is_file():
            raise FileNotFoundError(f"Missing {SOURCES_MANIFEST_PATH}; run --stage ingest first")
        sources_meta = json.loads(SOURCES_MANIFEST_PATH.read_text())

    if args.stage in ("screen", "all"):
        ufs = [u.upper() for u in args.ufs] if args.ufs else discover_ufs()
        uf_summaries = run_screen(sources_meta, ufs, workers=args.workers, skip_existing_ufs=args.skip_existing_ufs)
        manifest = write_manifest(sources_meta, uf_summaries, total_elapsed=time.monotonic() - t_start)
        print("\n=== NATIONAL ASSESSMENT V2 COMPLETE ===", flush=True)
        print(json.dumps({
            "ufs_count": manifest["ufs_count"],
            "total_imoveis": manifest["total_imoveis"],
            "size_summary": manifest["size_summary"],
            "total_elapsed_seconds": manifest["total_elapsed_seconds"],
            "coverage_by_source": manifest["coverage_by_source"],
            "national_theme_counts": manifest["national_theme_counts"],
            "national_asv_reconciliation_counts": manifest["national_asv_reconciliation_counts"],
        }, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
