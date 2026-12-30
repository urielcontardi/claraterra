#!/usr/bin/env python3
"""Compila as 7 bases oficiais federais em um único PMTiles vetorial (`data/tiles/camadas_oficiais.pmtiles`).

Pipeline reproduzível, memória-segura (DuckDB `memory_limit='2GB'`, `threads=4`) e incremental:
- Lê `data/assessment_v2/sources/*.parquet` em streaming para GeoJSONSeq (`\x1e{...}\n`) -> Felt `tippecanoe`.
- Gera um `.pmtiles` por camada em `data/tiles/official_layers/<layer>.pmtiles` e mescla os 7
  com `tile-join` em arquivo temporário (`camadas_oficiais.pmtiles.tmp`) + `os.replace` atômico.
- Preserva atributos leves (ex.: `label`, `year`, `biome`, `area_ha`, `category`, `status`, `uf`)
  para tooltips instantâneos no MapLibre GL JS (60 FPS WebGL, `< 20 ms`).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from sicar_datahub.config import (
    DATA_DIR,
    OFFICIAL_LAYERS,
    OFFICIAL_PMTILES_FILENAME,
    TILES_DIR,
)
from sicar_datahub.engine.storage import sql_string

DEFAULT_SOURCES_DIR = DATA_DIR / "assessment_v2" / "sources"
DEFAULT_LAYERS_CACHE_DIR = TILES_DIR / "official_layers"
DEFAULT_LABELS_CACHE_PATH = TILES_DIR / "official_labels_cache.json"

# Arredonda coordenadas GeoJSON com >= 6 casas decimais para 5 casas (~1.1 m no Equador)
_COORD_RE = re.compile(r"-?\d+\.\d{6,}")

BIOME_LABELS: dict[str, str] = {
    "amazonia": "Amazônia",
    "cerrado": "Cerrado",
    "caatinga": "Caatinga",
    "mata_atlantica": "Mata Atlântica",
    "pampa": "Pampa",
    "pantanal": "Pantanal",
}

LAYER_SPECS: dict[str, dict[str, Any]] = {
    "inpe_prodes": {
        "parquet": "inpe_prodes.parquet",
        "min_zoom": 4,
        "max_zoom": 12,
        "simplification": 6,
        "max_tile_bytes": 400000,
        "drop_densest": True,
        "extend_zooms": True,
        "detect_shared_borders": False,
        "no_feature_limit": False,
    },
    "ibama_embargo": {
        "parquet": "ibama_embargo.parquet",
        "min_zoom": 4,
        "max_zoom": 12,
        "simplification": 4,
        "max_tile_bytes": 400000,
        "drop_densest": True,
        "extend_zooms": True,
        "detect_shared_borders": False,
        "no_feature_limit": False,
    },
    "openasv_sinaflor": {
        "parquet": "openasv_sinaflor.parquet",
        "min_zoom": 4,
        "max_zoom": 12,
        "simplification": 6,
        "max_tile_bytes": 400000,
        "drop_densest": True,
        "extend_zooms": True,
        "detect_shared_borders": False,
        "no_feature_limit": False,
    },
    "icmbio_uc": {
        "parquet": "icmbio_uc.parquet",
        "min_zoom": 3,
        "max_zoom": 12,
        "simplification": 6,
        "max_tile_bytes": 400000,
        "drop_densest": False,
        "extend_zooms": False,
        "detect_shared_borders": False,
        "no_feature_limit": True,
    },
    "funai_ti": {
        "parquet": "funai_ti.parquet",
        "min_zoom": 3,
        "max_zoom": 12,
        "simplification": 6,
        "max_tile_bytes": 400000,
        "drop_densest": False,
        "extend_zooms": False,
        "detect_shared_borders": False,
        "no_feature_limit": True,
    },
    "incra_quilombola": {
        "parquet": "incra_quilombola.parquet",
        "min_zoom": 3,
        "max_zoom": 12,
        "simplification": 4,
        "max_tile_bytes": 400000,
        "drop_densest": False,
        "extend_zooms": False,
        "detect_shared_borders": False,
        "no_feature_limit": True,
    },
    "sfb_cnfp_b": {
        "parquet": "sfb_cnfp_b.parquet",
        "min_zoom": 3,
        "max_zoom": 12,
        "simplification": 8,
        "max_tile_bytes": 400000,
        "drop_densest": False,
        "extend_zooms": True,
        "detect_shared_borders": False,
        "no_feature_limit": False,
    },
}


def _round_coord_match(match: re.Match[str]) -> str:
    return f"{float(match.group(0)):.5f}"


def _round_geojson_coords(geom_json: str) -> str:
    return _COORD_RE.sub(_round_coord_match, geom_json)


def _find_binary(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    local_candidate = Path.home() / ".local" / "bin" / name
    if local_candidate.is_file() and os.access(local_candidate, os.X_OK):
        return str(local_candidate)
    raise FileNotFoundError(
        f"Binário '{name}' não encontrado no PATH nem em ~/.local/bin/{name}."
    )


def _is_valid_pmtiles(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 127:
        return False
    try:
        with path.open("rb") as fh:
            magic = fh.read(8)
        return magic.startswith(b"PMTiles")
    except OSError:
        return False


def _clean_text(val: Any, max_len: int = 96) -> str | None:
    if val is None:
        return None
    txt = " ".join(str(val).strip().split())
    if not txt or txt.lower() in {"none", "null", "nan", "-"}:
        return None
    return txt[:max_len]


def _clean_float(val: Any, decimals: int = 1) -> float | None:
    if val is None:
        return None
    try:
        f = float(val)
        if not math.isfinite(f) or f < 0:
            return None
        return round(f, decimals)
    except (TypeError, ValueError):
        return None


def fetch_public_labels_cache(cache_path: Path) -> dict[str, dict[str, dict[str, str]]]:
    """Busca apenas metadados públicos (sem geometria, sem PII) para as 4 bases nomeadas pequenas.

    Falhas de rede são toleradas e preservam o cache existente se disponível.
    """
    existing: dict[str, dict[str, dict[str, str]]] = {}
    if cache_path.is_file():
        try:
            existing = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    updated = {k: dict(v) for k, v in existing.items() if isinstance(v, dict)}

    arcgis_attr_jobs = [
        (
            "funai_ti",
            "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_terra_indigena_a/MapServer/12/query",
            "1=1",
            "objectid,terrai_nom,fase_ti,uf_sigla",
            "objectid",
            lambda p: {
                "label": _clean_text(p.get("terrai_nom")),
                "status": _clean_text(p.get("fase_ti")),
                "uf": _clean_text(p.get("uf_sigla"), 16),
            },
        ),
        (
            "incra_quilombola",
            "https://pamgia.ibama.gov.br/server/rest/services/BasesSincronizadas/lim_quilombos_incra_a/MapServer/0/query",
            "1=1",
            "objectid,nm_comunid,nm_municip,cd_uf,st_titulad",
            "objectid",
            lambda p: {
                "label": _clean_text(p.get("nm_comunid")),
                "status": _clean_text(p.get("st_titulad")),
                "municipio": _clean_text(p.get("nm_municip")),
                "uf": _clean_text(p.get("cd_uf"), 16),
            },
        ),
        (
            "sfb_cnfp_b",
            "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_area_nao_destinada_a/MapServer/6/query",
            "tipo='TIPO B'",
            "objectid_1,nome,classe,estagio,uf",
            "objectid_1",
            lambda p: {
                "label": _clean_text(p.get("nome")),
                "category": _clean_text(p.get("classe")),
                "status": _clean_text(p.get("estagio")),
                "uf": _clean_text(p.get("uf"), 16),
            },
        ),
    ]

    with httpx.Client(timeout=httpx.Timeout(25.0, connect=10.0), follow_redirects=True) as client:
        for layer, endpoint, where, out_fields, id_field, mapper in arcgis_attr_jobs:
            try:
                layer_map: dict[str, dict[str, str]] = {}
                offset = 0
                while True:
                    resp = client.get(
                        endpoint,
                        params={
                            "where": where,
                            "outFields": out_fields,
                            "returnGeometry": "false",
                            "resultOffset": str(offset),
                            "resultRecordCount": "1000",
                            "f": "json",
                        },
                    )
                    resp.raise_for_status()
                    payload = resp.json()
                    feats = payload.get("features") or []
                    if not feats:
                        break
                    for f in feats:
                        attrs = f.get("attributes") or {}
                        fid = attrs.get(id_field)
                        if fid is None:
                            continue
                        rec = {k: v for k, v in mapper(attrs).items() if v}
                        if rec:
                            layer_map[str(fid)] = rec
                    if not payload.get("exceededTransferLimit") and len(feats) < 1000:
                        break
                    offset += len(feats)
                if layer_map:
                    updated[layer] = layer_map
                    print(f"[labels:{layer}] {len(layer_map):,} registros públicos carregados", flush=True)
            except Exception as exc:
                print(f"[labels:{layer}] Aviso: falha ao buscar rótulos ({exc}); mantendo cache anterior.", flush=True)

        # ICMBio UCs Federais via INDE GeoServer WFS (sem geometria — apenas propriedades)
        try:
            resp = client.get(
                "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows",
                params={
                    "service": "WFS",
                    "version": "2.0.0",
                    "request": "GetFeature",
                    "typeNames": "ICMBio:limiteucsfederais_a",
                    "propertyName": "nome_uc,categoria,grupo,uf",
                    "outputFormat": "application/json",
                },
            )
            resp.raise_for_status()
            payload = resp.json()
            uc_map: dict[str, dict[str, str]] = {}
            for f in payload.get("features") or []:
                fid = _clean_text(f.get("id"))
                props = f.get("properties") or {}
                if not fid:
                    continue
                rec = {
                    k: v
                    for k, v in {
                        "label": _clean_text(props.get("nome_uc")),
                        "category": _clean_text(props.get("categoria")),
                        "status": _clean_text(props.get("grupo")),
                        "uf": _clean_text(props.get("uf"), 16),
                    }.items()
                    if v
                }
                if rec:
                    uc_map[fid] = rec
            if uc_map:
                updated["icmbio_uc"] = uc_map
                print(f"[labels:icmbio_uc] {len(uc_map):,} UCs federais carregadas", flush=True)
        except Exception as exc:
            print(f"[labels:icmbio_uc] Aviso: falha ao buscar rótulos ({exc}); mantendo cache anterior.", flush=True)

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_cache = cache_path.with_suffix(".json.tmp")
    tmp_cache.write_text(json.dumps(updated, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_cache, cache_path)
    return updated


def load_labels_cache(cache_path: Path) -> dict[str, dict[str, dict[str, str]]]:
    if not cache_path.is_file():
        return {}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def build_single_layer_pmtiles(
    layer: str,
    parquet_path: Path,
    out_path: Path,
    tmp_dir: Path,
    tippecanoe_bin: str,
    *,
    labels_lookup: dict[str, dict[str, str]] | None = None,
    force: bool = False,
    memory_limit: str = "2GB",
    threads: int = 4,
) -> dict[str, Any]:
    """Compila 1 camada oficial de Parquet -> GeoJSONSeq streaming -> tippecanoe `.pmtiles`."""
    spec = LAYER_SPECS[layer]
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Parquet não encontrado para camada {layer}: {parquet_path}")

    if (
        not force
        and _is_valid_pmtiles(out_path)
        and out_path.stat().st_mtime >= parquet_path.stat().st_mtime
    ):
        sz = out_path.stat().st_size
        print(
            f"[{layer}] Reutilizando cache atualizado ({out_path.name}, {sz / (1024 * 1024):.2f} MiB)",
            flush=True,
        )
        return {
            "layer": layer,
            "skipped": True,
            "size_bytes": sz,
            "emitted": None,
        }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    layer_tmp_dir = tmp_dir / layer
    layer_tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.with_name(f"{out_path.stem}.tmp.pmtiles")
    if tmp_out.exists():
        tmp_out.unlink()

    t0 = time.perf_counter()
    con = duckdb.connect(":memory:")
    try:
        con.execute(f"SET memory_limit='{memory_limit}';")
        con.execute(f"SET threads={int(threads)};")
        con.execute("SET preserve_insertion_order=false;")
        con.execute("LOAD spatial;")

        desc = con.execute(
            f"DESCRIBE SELECT * FROM read_parquet({sql_string(str(parquet_path))})"
        ).fetchall()
        available_cols = {str(r[0]) for r in desc}

        optional_cols = ["year", "biome", "label", "name", "category", "status", "uf", "municipio"]
        present_opt = [c for c in optional_cols if c in available_cols]

        select_parts = [
            "CAST(source_feature_id AS VARCHAR) AS fid",
            (
                "ROUND(GREATEST(ST_Area(geometry) * 1237121.424 * "
                "COS(RADIANS((ymin + ymax) / 2.0)), 0.0), 1) AS area_ha"
            ),
            "ST_AsGeoJSON(geometry) AS geom_json",
        ] + [f'"{c}"' for c in present_opt]

        # Filtra geometrias válidas dentro da envoltória generosa do território + ilhas oceânicas do Brasil
        query = f"""
        SELECT {', '.join(select_parts)}
        FROM read_parquet({sql_string(str(parquet_path))})
        WHERE geometry IS NOT NULL
          AND NOT ST_IsEmpty(geometry)
          AND xmin >= -76.0 AND xmax <= -28.0
          AND ymin >= -36.0 AND ymax <= 7.0
        """

        cmd = [
            tippecanoe_bin,
            "-o", str(tmp_out),
            "-l", layer,
            "-P",
            "-Z", str(spec["min_zoom"]),
            "-z", str(spec["max_zoom"]),
            "--coalesce-densest-as-needed",
            f"--simplification={spec['simplification']}",
            f"--maximum-tile-bytes={spec['max_tile_bytes']}",
            f"--temporary-directory={layer_tmp_dir}",
            "--force",
            "--quiet",
        ]
        if spec["drop_densest"]:
            cmd.append("--drop-densest-as-needed")
        if spec["extend_zooms"]:
            cmd.append("--extend-zooms-if-still-dropping")
        if spec["detect_shared_borders"]:
            cmd.append("--detect-shared-borders")
        if spec["no_feature_limit"]:
            cmd.append("--no-feature-limit")

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=1024 * 1024,
        )
        assert proc.stdin is not None
        assert proc.stderr is not None

        cursor = con.execute(query)
        emitted = 0
        batch_size = 4096
        write_buf: list[bytes] = []
        lookup = labels_lookup or {}

        try:
            while True:
                rows = cursor.fetchmany(batch_size)
                if not rows:
                    break
                for row in rows:
                    fid = row[0]
                    area_ha = row[1]
                    geom_json = row[2]
                    if not geom_json:
                        continue
                    props: dict[str, Any] = {}
                    if fid is not None:
                        props["fid"] = str(fid)
                    clean_area = _clean_float(area_ha, 1)
                    if clean_area is not None:
                        props["area_ha"] = clean_area

                    # Atributos opcionais vindos do próprio Parquet
                    for idx, col_name in enumerate(present_opt, start=3):
                        raw_val = row[idx]
                        if raw_val is None:
                            continue
                        if col_name == "year":
                            try:
                                props["year"] = int(raw_val)
                            except (TypeError, ValueError):
                                pass
                        elif col_name == "biome":
                            b_key = str(raw_val).strip().lower()
                            props["biome"] = BIOME_LABELS.get(b_key, _clean_text(raw_val, 40) or b_key)
                        elif col_name in ("label", "name"):
                            txt = _clean_text(raw_val)
                            if txt and "label" not in props:
                                props["label"] = txt
                        else:
                            txt = _clean_text(raw_val, 64)
                            if txt:
                                props[col_name] = txt

                    # Enriquecimento leve de rótulos públicos (se não presentes no Parquet)
                    if fid is not None and str(fid) in lookup:
                        for lk, lv in lookup[str(fid)].items():
                            if lk not in props and lv:
                                props[lk] = lv

                    props_str = json.dumps(props, ensure_ascii=False, separators=(",", ":"))
                    rounded_geom = _round_geojson_coords(geom_json)
                    line = f'\x1e{{"type":"Feature","properties":{props_str},"geometry":{rounded_geom}}}\n'
                    write_buf.append(line.encode("utf-8"))
                    emitted += 1

                if write_buf:
                    proc.stdin.write(b"".join(write_buf))
                    write_buf.clear()

            proc.stdin.flush()
            proc.stdin.close()
        except BrokenPipeError:
            pass

        stderr_bytes = proc.stderr.read()
        ret = proc.wait()
        if ret != 0:
            err_text = stderr_bytes.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"tippecanoe falhou para {layer} (exit {ret}): {err_text}")

        if not _is_valid_pmtiles(tmp_out):
            raise RuntimeError(f"Arquivo PMTiles inválido gerado para {layer}: {tmp_out}")

        os.replace(tmp_out, out_path)
    finally:
        con.close()
        shutil.rmtree(layer_tmp_dir, ignore_errors=True)

    elapsed = time.perf_counter() - t0
    size_bytes = out_path.stat().st_size
    print(
        f"[{layer}] OK: {emitted:,} polígonos | {size_bytes / (1024 * 1024):.2f} MiB | {elapsed:.1f}s",
        flush=True,
    )
    return {
        "layer": layer,
        "skipped": False,
        "emitted": emitted,
        "size_bytes": size_bytes,
        "elapsed_seconds": round(elapsed, 2),
    }


def merge_official_layers(
    layer_files: list[Path],
    output_path: Path,
    tile_join_bin: str,
) -> dict[str, Any]:
    """Mescla os `.pmtiles` das 7 camadas oficiais em `camadas_oficiais.pmtiles` com replace atômico."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # tile-join exige extensão .pmtiles para gravar no formato PMTiles v3 (caso contrário grava MBTiles SQLite)
    tmp_output = output_path.with_name(f"{output_path.stem}.tmp.pmtiles")
    if tmp_output.exists():
        tmp_output.unlink()

    t0 = time.perf_counter()
    cmd = [
        tile_join_bin,
        "--force",
        "--no-tile-size-limit",
        "-n", "Claraterra Camadas Oficiais Federais",
        "-N", "7 bases geoespaciais oficiais: INPE PRODES, IBAMA Embargos, SINAFLOR ASV, ICMBio UC, FUNAI TI, INCRA Quilombola e SFB CNFP Tipo B",
        "-A", "INPE, IBAMA, ICMBio, FUNAI, INCRA, SFB — Claraterra (GPL-3.0)",
        "-o", str(tmp_output),
        *[str(p) for p in layer_files],
    ]
    print(f"[MERGE] tile-join ({len(layer_files)} camadas) -> {output_path} ...", flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tmp_output.unlink(missing_ok=True)
        raise RuntimeError(f"tile-join falhou (exit {proc.returncode}): {proc.stderr.strip()}")

    if not _is_valid_pmtiles(tmp_output):
        tmp_output.unlink(missing_ok=True)
        raise RuntimeError(f"PMTiles mesclado inválido: {tmp_output}")

    os.replace(tmp_output, output_path)
    elapsed = time.perf_counter() - t0
    size_bytes = output_path.stat().st_size
    print(
        f"[MERGE] OK: {output_path} ({size_bytes / (1024 * 1024):.2f} MiB) em {elapsed:.1f}s",
        flush=True,
    )
    return {"size_bytes": size_bytes, "elapsed_seconds": round(elapsed, 2)}


def build_official_pmtiles(
    *,
    sources_dir: Path = DEFAULT_SOURCES_DIR,
    layers_cache_dir: Path = DEFAULT_LAYERS_CACHE_DIR,
    output_path: Path = TILES_DIR / OFFICIAL_PMTILES_FILENAME,
    labels_cache_path: Path = DEFAULT_LABELS_CACHE_PATH,
    tmp_dir: Path = Path("/tmp/tippecanoe_official_work"),
    target_layers: list[str] | None = None,
    force: bool = False,
    fetch_labels: bool = False,
    memory_limit: str = "2GB",
    threads: int = 4,
) -> dict[str, Any]:
    """Orquestra a compilação de todas (ou subconjunto) das 7 camadas e o merge final atômico."""
    t_total = time.perf_counter()
    tippecanoe_bin = _find_binary("tippecanoe")
    tile_join_bin = _find_binary("tile-join")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    layers_to_build = list(target_layers) if target_layers else list(OFFICIAL_LAYERS)
    unknown = [l for l in layers_to_build if l not in LAYER_SPECS]
    if unknown:
        raise ValueError(f"Camadas desconhecidas: {unknown}. Válidas: {list(OFFICIAL_LAYERS)}")

    labels_cache = (
        fetch_public_labels_cache(labels_cache_path)
        if fetch_labels
        else load_labels_cache(labels_cache_path)
    )

    print(
        f"=== Claraterra Camadas Oficiais PMTiles ===\n"
        f"Fontes: {sources_dir}\n"
        f"Camadas alvo: {', '.join(layers_to_build)}\n"
        f"DuckDB: memory_limit={memory_limit}, threads={threads}\n"
        f"tippecanoe: {tippecanoe_bin}\n"
        f"tile-join:  {tile_join_bin}",
        flush=True,
    )

    per_layer_results: list[dict[str, Any]] = []
    for layer in layers_to_build:
        parquet_path = sources_dir / LAYER_SPECS[layer]["parquet"]
        layer_out = layers_cache_dir / f"{layer}.pmtiles"
        res = build_single_layer_pmtiles(
            layer=layer,
            parquet_path=parquet_path,
            out_path=layer_out,
            tmp_dir=tmp_dir,
            tippecanoe_bin=tippecanoe_bin,
            labels_lookup=labels_cache.get(layer),
            force=force,
            memory_limit=memory_limit,
            threads=threads,
        )
        per_layer_results.append(res)

    # Para o merge final, incluir todas as camadas disponíveis no cache (todas as 7 em produção)
    merge_files: list[Path] = []
    included_layers: list[str] = []
    for layer in OFFICIAL_LAYERS:
        candidate = layers_cache_dir / f"{layer}.pmtiles"
        if _is_valid_pmtiles(candidate):
            merge_files.append(candidate)
            included_layers.append(layer)
        else:
            # Se não estava em layers_to_build mas o parquet existe, compila agora
            parquet_path = sources_dir / LAYER_SPECS[layer]["parquet"]
            if parquet_path.is_file():
                res = build_single_layer_pmtiles(
                    layer=layer,
                    parquet_path=parquet_path,
                    out_path=candidate,
                    tmp_dir=tmp_dir,
                    tippecanoe_bin=tippecanoe_bin,
                    labels_lookup=labels_cache.get(layer),
                    force=False,
                    memory_limit=memory_limit,
                    threads=threads,
                )
                per_layer_results.append(res)
                merge_files.append(candidate)
                included_layers.append(layer)

    if not merge_files:
        raise RuntimeError("Nenhuma camada oficial válida disponível para tile-join.")

    merge_info = merge_official_layers(merge_files, output_path, tile_join_bin)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    total_elapsed = time.perf_counter() - t_total
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "output": str(output_path),
        "included_layers": included_layers,
        "layers_count": len(included_layers),
        "merge": merge_info,
        "total_elapsed_seconds": round(total_elapsed, 2),
        "per_layer": per_layer_results,
    }
    summary_path = output_path.parent / "official_layers_summary.json"
    tmp_summary = summary_path.with_suffix(".json.tmp")
    tmp_summary.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp_summary, summary_path)
    print(f"=== Concluído em {total_elapsed:.1f}s (resumo em {summary_path}) ===", flush=True)
    return summary


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compila as 7 bases oficiais federais em data/tiles/camadas_oficiais.pmtiles."
    )
    parser.add_argument(
        "--layers",
        default="",
        help="Lista opcional de camadas separada por vírgula (ex: ibama_embargo,openasv_sinaflor). Vazio = todas as 7.",
    )
    parser.add_argument(
        "--sources-dir",
        default=str(DEFAULT_SOURCES_DIR),
        help="Diretório contendo os 7 arquivos .parquet das bases oficiais.",
    )
    parser.add_argument(
        "--layers-cache-dir",
        default=str(DEFAULT_LAYERS_CACHE_DIR),
        help="Diretório intermediário de cache por camada (.pmtiles).",
    )
    parser.add_argument(
        "--output",
        default=str(TILES_DIR / OFFICIAL_PMTILES_FILENAME),
        help="Caminho do arquivo PMTiles final mesclado.",
    )
    parser.add_argument(
        "--tmp-dir",
        default="/tmp/tippecanoe_official_work",
        help="Diretório temporário do tippecanoe (removido ao final).",
    )
    parser.add_argument(
        "--memory-limit",
        default="2GB",
        help="Limite de RAM do DuckDB (padrão: 2GB).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=4,
        help="Threads do DuckDB (padrão: 4).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Força recompilação das camadas alvo mesmo quando o cache já está atualizado.",
    )
    parser.add_argument(
        "--fetch-labels",
        action="store_true",
        help="Busca rótulos públicos (sem geometria, sem PII) para UC, TI, Quilombo e Floresta Pública.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    target = [s.strip() for s in args.layers.split(",") if s.strip()] or None
    build_official_pmtiles(
        sources_dir=Path(args.sources_dir),
        layers_cache_dir=Path(args.layers_cache_dir),
        output_path=Path(args.output),
        tmp_dir=Path(args.tmp_dir),
        target_layers=target,
        force=args.force,
        fetch_labels=args.fetch_labels,
        memory_limit=args.memory_limit,
        threads=args.threads,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
