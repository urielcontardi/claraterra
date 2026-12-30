#!/usr/bin/env python3
"""Pipeline streaming UF-por-UF para gerar `data/tiles/car_brasil.pmtiles` (8,45M imóveis).

Características:
- Memória segura para hosts de 15 GiB RAM: processa 1 UF por vez com DuckDB `memory_limit='2GB'`,
  exportando GeoJSONSeq (`\x1e{...}\n`) em streaming direto para `stdin` do `tippecanoe`.
- Resiliência: gera `data/tiles/by_uf/<UF>.pmtiles` e pula UFs já geradas e válidas (a menos que
  `--force-uf` seja passado).
- Fidelidade de veredito: calcula `verdict_level` (`ok` | `warn` | `danger`) usando exatamente a
  mesma regra de `sicar_datahub.engine.assessment:compute_unified_verdict` (com verificação
  automática de paridade por amostragem).
- União nacional via `tile-join` em `data/tiles/car_brasil.pmtiles`.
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
from pathlib import Path
from typing import Any

import duckdb

# Garante que o pacote local seja importável mesmo quando executado via `python scripts/build_pmtiles.py`
REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from sicar_datahub.config import DATA_DIR, ENRICHED_DIR, PMTILES_FILENAME, TILES_DIR, resolve_assessment_v2_dir
from sicar_datahub.engine.assessment import (
    FEDERAL_ASV_REVIEW_STATUSES,
    HARD_RESTRICTIVE_THEMES,
    HIGH_CAR_OVERLAP_PCT_THRESHOLD,
    PRODES_THEMES,
    SLIVER_AREA_HA_THRESHOLD,
    SLIVER_PCT_THRESHOLD,
    V2_RESTRICTIVE_THEME_SPECS,
    compute_unified_verdict,
)
from sicar_datahub.engine.storage import partition_paths, sql_string

ALL_UFS: tuple[str, ...] = (
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO",
    "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
    "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
)

# Arredonda coordenadas GeoJSON com >= 6 casas decimais para 5 casas decimais (~1.1 m no Equador)
_COORD_RE = re.compile(r"-?\d+\.\d{6,}")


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


def _load_v2_coverage(v2_dir: Path | None) -> dict[str, str]:
    if v2_dir is None:
        return {}
    manifest_path = v2_dir / "manifest_v2.json"
    if not manifest_path.is_file():
        return {}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        return dict(manifest.get("coverage_by_theme") or {})
    except Exception:
        return {}


def _build_verdict_sql(coverage_by_theme: dict[str, str], has_v2: bool) -> str:
    """Gera expressão SQL 100% equivalente a `compute_unified_verdict`."""
    status_expr = "UPPER(TRIM(COALESCE(e.status_imovel, '')))"
    overlap_expr = (
        "COALESCE(CASE WHEN e.overlap_pct IS NOT NULL AND NOT isnan(e.overlap_pct) "
        "AND NOT isinf(e.overlap_pct) THEN CAST(e.overlap_pct AS DOUBLE) ELSE 0.0 END, 0.0)"
    )

    if not has_v2:
        return f"""
        CASE
            WHEN {status_expr} IN ('CA', 'SU') THEN 'danger'
            WHEN {status_expr} = 'PE' OR {overlap_expr} >= {HIGH_CAR_OVERLAP_PCT_THRESHOLD} THEN 'warn'
            ELSE 'ok'
        END
        """

    def _safe_num(col: str) -> str:
        return (
            f"COALESCE(CASE WHEN {col} IS NOT NULL AND NOT isnan({col}) AND NOT isinf({col}) "
            f"THEN CAST({col} AS DOUBLE) ELSE 0.0 END, 0.0)"
        )

    def _material_expr(prefix: str) -> str:
        if coverage_by_theme.get(prefix, "coberto") != "coberto":
            return "FALSE"
        return (
            f"(v.{prefix}_status = 'intersecao' AND ("
            f"{_safe_num(f'v.{prefix}_area_ha')} >= {SLIVER_AREA_HA_THRESHOLD} OR "
            f"{_safe_num(f'v.{prefix}_pct')} >= {SLIVER_PCT_THRESHOLD}))"
        )

    def _sliver_expr(prefix: str) -> str:
        if coverage_by_theme.get(prefix, "coberto") != "coberto":
            return "FALSE"
        return (
            f"(v.{prefix}_status = 'intersecao' AND NOT ("
            f"{_safe_num(f'v.{prefix}_area_ha')} >= {SLIVER_AREA_HA_THRESHOLD} OR "
            f"{_safe_num(f'v.{prefix}_pct')} >= {SLIVER_PCT_THRESHOLD}))"
        )

    hard_prefixes = [p for p, c in V2_RESTRICTIVE_THEME_SPECS if c in HARD_RESTRICTIVE_THEMES]
    prodes_prefixes = [p for p, c in V2_RESTRICTIVE_THEME_SPECS if c in PRODES_THEMES]

    hard_material = " OR ".join(_material_expr(p) for p in hard_prefixes)
    hard_sliver = " OR ".join(_sliver_expr(p) for p in hard_prefixes)
    prodes_material = " OR ".join(_material_expr(p) for p in prodes_prefixes)
    prodes_sliver = " OR ".join(_sliver_expr(p) for p in prodes_prefixes)
    asv_in_sql = ", ".join(sql_string(s) for s in sorted(FEDERAL_ASV_REVIEW_STATUSES))
    has_federal_asv = f"(TRIM(COALESCE(v.asv_reconciliation_status, 'nao_avaliado')) IN ({asv_in_sql}))"

    return f"""
    CASE
        WHEN {status_expr} IN ('CA', 'SU') THEN 'danger'
        WHEN v.cod_imovel IS NOT NULL AND ({hard_material}) THEN 'danger'
        WHEN v.cod_imovel IS NOT NULL AND ({prodes_material}) AND NOT {has_federal_asv} THEN 'danger'
        WHEN {status_expr} = 'PE'
             OR {overlap_expr} >= {HIGH_CAR_OVERLAP_PCT_THRESHOLD}
             OR (v.cod_imovel IS NOT NULL AND ({hard_sliver}))
             OR (v.cod_imovel IS NOT NULL AND ({prodes_material}) AND {has_federal_asv})
             OR (v.cod_imovel IS NOT NULL AND NOT ({prodes_material}) AND ({prodes_sliver}))
        THEN 'warn'
        ELSE 'ok'
    END
    """


def _verify_verdict_parity(
    con: duckdb.DuckDBPyConnection,
    enriched_path: str,
    v2_path: str | None,
    coverage_by_theme: dict[str, str],
    verdict_sql: str,
    sample_size: int = 500,
) -> None:
    """Confirma em uma amostra real que o SQL de veredito é 100% idêntico a `compute_unified_verdict`."""
    if not v2_path:
        return
    v2_cols_sql = ", ".join(
        ["v.cod_imovel AS v2_matched", "v.asv_reconciliation_status"]
        + [
            f"v.{p}_{m}"
            for p, _ in V2_RESTRICTIVE_THEME_SPECS
            for m in ("status", "area_ha", "pct")
        ]
    )
    rows = con.execute(
        f"""
        SELECT
            e.cod_imovel,
            e.status_imovel,
            e.overlap_pct,
            {verdict_sql} AS sql_verdict,
            {v2_cols_sql}
        FROM read_parquet({sql_string(enriched_path)}) AS e
        LEFT JOIN read_parquet({sql_string(v2_path)}) AS v
          ON e.cod_imovel = v.cod_imovel
        LIMIT {int(sample_size)}
        """
    ).fetchall()

    for r in rows:
        row_dict = {"cod_imovel": r[0], "status_imovel": r[1], "overlap_pct": r[2]}
        sql_verdict = r[3]
        v2_matched = r[4] is not None
        if v2_matched:
            themes: dict[str, dict[str, Any]] = {}
            idx = 6
            for prefix, canonical in V2_RESTRICTIVE_THEME_SPECS:
                st = str(r[idx])
                area_ha = r[idx + 1]
                pct = r[idx + 2]
                idx += 3
                if st == "intersecao" and coverage_by_theme.get(prefix, "coberto") == "coberto":
                    themes[canonical] = {"status": "intersecao", "area_ha": area_ha, "pct": pct}
                else:
                    themes[canonical] = {"status": st, "area_ha": 0.0, "pct": 0.0}
            v2_payload: dict[str, Any] | None = {
                "matched": True,
                "asv_reconciliation_status": str(r[5] or "nao_avaliado"),
                "themes": themes,
            }
        else:
            v2_payload = None

        py_verdict = compute_unified_verdict(row_dict, v2_payload)["verdict_level"]
        if py_verdict != sql_verdict:
            raise AssertionError(
                f"Divergência de verdict_level em {r[0]}: SQL={sql_verdict!r} vs Python={py_verdict!r}"
            )


def _clean_float(value: Any, decimals: int) -> float:
    if value is None:
        return 0.0
    try:
        v = float(value)
        if not math.isfinite(v):
            return 0.0
        return round(v, decimals)
    except (TypeError, ValueError):
        return 0.0


def build_uf_pmtiles(
    uf: str,
    enriched_path: str,
    v2_path: str | None,
    coverage_by_theme: dict[str, str],
    out_path: Path,
    tmp_dir: Path,
    tippecanoe_bin: str,
    *,
    force: bool = False,
    verify_parity: bool = False,
    memory_limit: str = "2GB",
    threads: int = 2,
) -> dict[str, Any]:
    """Gera `data/tiles/by_uf/<UF>.pmtiles` via streaming DuckDB -> GeoJSONSeq -> tippecanoe."""
    if not force and _is_valid_pmtiles(out_path):
        size_mb = out_path.stat().st_size / (1024 * 1024)
        print(f"[{uf}] Pulando (já existe e válido: {out_path.name}, {size_mb:.2f} MiB)", flush=True)
        return {"uf": uf, "skipped": True, "size_bytes": out_path.stat().st_size, "emitted": None}

    out_path.parent.mkdir(parents=True, exist_ok=True)
    uf_tmp_dir = tmp_dir / uf
    uf_tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_out_path = out_path.with_name(f"{out_path.stem}.tmp.pmtiles")
    if tmp_out_path.exists():
        tmp_out_path.unlink()

    t0 = time.perf_counter()
    con = duckdb.connect(":memory:")
    try:
        con.execute(f"SET memory_limit='{memory_limit}';")
        con.execute(f"SET threads={int(threads)};")
        con.execute("SET preserve_insertion_order=false;")
        con.execute("LOAD spatial;")

        has_v2 = bool(v2_path and Path(v2_path).is_file())
        verdict_sql = _build_verdict_sql(coverage_by_theme, has_v2=has_v2)

        if verify_parity and has_v2:
            _verify_verdict_parity(con, enriched_path, v2_path, coverage_by_theme, verdict_sql)

        join_clause = (
            f"LEFT JOIN read_parquet({sql_string(v2_path)}) AS v ON e.cod_imovel = v.cod_imovel"
            if has_v2
            else ""
        )

        # Filtra geometrias válidas/não vazias e dentro de limites WGS84 válidos
        query = f"""
        SELECT
            e.cod_imovel,
            e.uf,
            COALESCE(e.municipio, '') AS municipio,
            COALESCE(e.status_imovel, '') AS ind_status,
            {verdict_sql} AS verdict_level,
            e.area,
            e.m_fiscal,
            e.overlap_pct,
            COALESCE(e.esg_grade, '') AS esg_grade,
            ST_AsGeoJSON(e.geometry) AS geom_json
        FROM read_parquet({sql_string(enriched_path)}) AS e
        {join_clause}
        WHERE e.geometry IS NOT NULL
          AND NOT ST_IsEmpty(e.geometry)
          AND e.xmin >= -180.0 AND e.xmax <= 180.0
          AND e.ymin >= -90.0 AND e.ymax <= 90.0
        """

        cmd = [
            tippecanoe_bin,
            "-o", str(tmp_out_path),
            "-l", "imoveis",
            "-P",
            "-Z", "4",
            "-z", "13",
            "--drop-densest-as-needed",
            "--coalesce-densest-as-needed",
            "--extend-zooms-if-still-dropping",
            "--detect-shared-borders",
            "--simplification=4",
            "--maximum-tile-bytes=500000",
            f"--temporary-directory={uf_tmp_dir}",
            "--force",
            "--quiet",
        ]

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
        counts = {"ok": 0, "warn": 0, "danger": 0}
        batch_size = 4096
        write_buf: list[bytes] = []

        try:
            while True:
                rows = cursor.fetchmany(batch_size)
                if not rows:
                    break
                for (
                    cod_imovel,
                    uf_val,
                    municipio,
                    ind_status,
                    verdict_level,
                    area,
                    m_fiscal,
                    overlap_pct,
                    esg_grade,
                    geom_json,
                ) in rows:
                    if not geom_json:
                        continue
                    props = {
                        "cod_imovel": cod_imovel,
                        "uf": uf_val or uf,
                        "municipio": municipio,
                        "ind_status": ind_status,
                        "verdict_level": verdict_level,
                        "area": _clean_float(area, 1),
                        "m_fiscal": _clean_float(m_fiscal, 2),
                        "overlap_pct": _clean_float(overlap_pct, 1),
                        "esg_grade": esg_grade,
                    }
                    props_str = json.dumps(props, ensure_ascii=False, separators=(",", ":"))
                    rounded_geom = _round_geojson_coords(geom_json)
                    line = f'\x1e{{"type":"Feature","properties":{props_str},"geometry":{rounded_geom}}}\n'
                    write_buf.append(line.encode("utf-8"))
                    emitted += 1
                    counts[verdict_level] = counts.get(verdict_level, 0) + 1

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
            raise RuntimeError(f"tippecanoe falhou para {uf} (exit {ret}): {err_text}")

        if not _is_valid_pmtiles(tmp_out_path):
            raise RuntimeError(f"Arquivo gerado para {uf} não é um PMTiles válido: {tmp_out_path}")

        tmp_out_path.replace(out_path)
    finally:
        con.close()
        shutil.rmtree(uf_tmp_dir, ignore_errors=True)

    elapsed = time.perf_counter() - t0
    size_bytes = out_path.stat().st_size
    size_mb = size_bytes / (1024 * 1024)
    print(
        f"[{uf}] OK: {emitted:,} imóveis | {size_mb:.2f} MiB | {elapsed:.1f}s "
        f"(ok={counts['ok']:,}, warn={counts['warn']:,}, danger={counts['danger']:,})",
        flush=True,
    )
    return {
        "uf": uf,
        "skipped": False,
        "emitted": emitted,
        "verdict_counts": counts,
        "size_bytes": size_bytes,
        "elapsed_seconds": round(elapsed, 2),
    }


def merge_pmtiles(
    uf_files: list[Path],
    output_path: Path,
    tile_join_bin: str,
) -> dict[str, Any]:
    """Mescla todos os `.pmtiles` por UF em um único `car_brasil.pmtiles` via `tile-join`."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_output = output_path.with_name(f"{output_path.stem}.tmp.pmtiles")
    if tmp_output.exists():
        tmp_output.unlink()

    t0 = time.perf_counter()
    cmd = [
        tile_join_bin,
        "--force",
        "--no-tile-size-limit",
        "-n", "Claraterra CAR Brasil",
        "-N", "Cadastro Ambiental Rural (SICAR) — 27 UFs com triagem socioambiental unificada",
        "-A", "SICAR/MMA, IBAMA, FUNAI, ICMBio, INCRA, SFB, INPE PRODES — Claraterra (GPL-3.0)",
        "-o", str(tmp_output),
        *[str(p) for p in uf_files],
    ]
    print(f"[MERGE] Executando tile-join com {len(uf_files)} UFs -> {output_path} ...", flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"tile-join falhou (exit {proc.returncode}): {proc.stderr.strip()}")

    if not _is_valid_pmtiles(tmp_output):
        raise RuntimeError(f"Arquivo mesclado inválido: {tmp_output}")

    tmp_output.replace(output_path)
    elapsed = time.perf_counter() - t0
    size_bytes = output_path.stat().st_size
    print(
        f"[MERGE] OK: {output_path} ({size_bytes / (1024 * 1024):.2f} MiB) em {elapsed:.1f}s",
        flush=True,
    )
    return {"size_bytes": size_bytes, "elapsed_seconds": round(elapsed, 2)}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera data/tiles/car_brasil.pmtiles (streaming UF por UF, memória segura)."
    )
    parser.add_argument(
        "--ufs",
        default="",
        help="Lista opcional separada por vírgula (ex: DF,RS). Vazio = todas as 27 UFs.",
    )
    parser.add_argument(
        "--output",
        default=str(TILES_DIR / PMTILES_FILENAME),
        help="Caminho do arquivo PMTiles final mesclado.",
    )
    parser.add_argument(
        "--by-uf-dir",
        default=str(TILES_DIR / "by_uf"),
        help="Diretório intermediário de PMTiles por UF.",
    )
    parser.add_argument(
        "--tmp-dir",
        default="/tmp/tippecanoe_work",
        help="Diretório temporário para o tippecanoe.",
    )
    parser.add_argument(
        "--memory-limit",
        default="2GB",
        help="Limite de RAM do DuckDB por UF (padrão: 2GB).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=2,
        help="Threads do DuckDB por UF (padrão: 2).",
    )
    parser.add_argument(
        "--force-uf",
        action="store_true",
        help="Regera mesmo UFs que já possuem .pmtiles válido em by_uf/.",
    )
    parser.add_argument(
        "--skip-merge",
        action="store_true",
        help="Apenas gera os .pmtiles por UF sem rodar tile-join.",
    )
    parser.add_argument(
        "--cleanup-by-uf",
        action="store_true",
        help="Remove data/tiles/by_uf e /tmp/tippecanoe_work após validar o car_brasil.pmtiles final.",
    )
    parser.add_argument(
        "--verify-parity",
        action="store_true",
        help="Valida paridade do verdict_level SQL vs compute_unified_verdict em amostra de cada UF.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    t_total = time.perf_counter()

    tippecanoe_bin = _find_binary("tippecanoe")
    tile_join_bin = _find_binary("tile-join")

    enriched_parts = partition_paths(ENRICHED_DIR)
    v2_dir = resolve_assessment_v2_dir()
    v2_parts = partition_paths(v2_dir) if v2_dir else {}
    coverage_by_theme = _load_v2_coverage(v2_dir)

    if args.ufs.strip():
        target_ufs = [u.strip().upper() for u in args.ufs.split(",") if u.strip()]
    else:
        target_ufs = [u for u in ALL_UFS if u in enriched_parts]

    missing = [u for u in target_ufs if u not in enriched_parts]
    if missing:
        raise FileNotFoundError(f"UFs ausentes em {ENRICHED_DIR}: {missing}")

    by_uf_dir = Path(args.by_uf_dir)
    tmp_dir = Path(args.tmp_dir)
    output_path = Path(args.output)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"=== Claraterra PMTiles Pipeline ===\n"
        f"UFs: {len(target_ufs)} ({','.join(target_ufs)})\n"
        f"Assessment v2: {v2_dir} ({len(v2_parts)} UFs)\n"
        f"DuckDB: memory_limit={args.memory_limit}, threads={args.threads}\n"
        f"tippecanoe: {tippecanoe_bin}\n"
        f"tile-join:  {tile_join_bin}",
        flush=True,
    )

    uf_results: list[dict[str, Any]] = []
    uf_files: list[Path] = []
    for idx, uf in enumerate(target_ufs, start=1):
        print(f"--- ({idx}/{len(target_ufs)}) Processando {uf} ---", flush=True)
        uf_out = by_uf_dir / f"{uf}.pmtiles"
        res = build_uf_pmtiles(
            uf=uf,
            enriched_path=enriched_parts[uf],
            v2_path=v2_parts.get(uf),
            coverage_by_theme=coverage_by_theme,
            out_path=uf_out,
            tmp_dir=tmp_dir,
            tippecanoe_bin=tippecanoe_bin,
            force=args.force_uf,
            verify_parity=args.verify_parity,
            memory_limit=args.memory_limit,
            threads=args.threads,
        )
        uf_results.append(res)
        uf_files.append(uf_out)

    merge_info: dict[str, Any] | None = None
    if not args.skip_merge:
        merge_info = merge_pmtiles(uf_files, output_path, tile_join_bin)
        if args.cleanup_by_uf:
            shutil.rmtree(by_uf_dir, ignore_errors=True)
            shutil.rmtree(tmp_dir, ignore_errors=True)
            print(f"[CLEANUP] Removidos {by_uf_dir} e {tmp_dir}.", flush=True)

    total_elapsed = time.perf_counter() - t_total
    total_emitted = sum(r["emitted"] for r in uf_results if isinstance(r.get("emitted"), int))
    summary = {
        "ufs_count": len(target_ufs),
        "ufs": target_ufs,
        "total_emitted_this_run": total_emitted,
        "merge": merge_info,
        "total_elapsed_seconds": round(total_elapsed, 2),
        "per_uf": uf_results,
    }
    manifest_out = TILES_DIR / "build_summary.json"
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"=== Concluído em {total_elapsed:.1f}s (resumo em {manifest_out}) ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
