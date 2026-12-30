#!/usr/bin/env python3
"""Rotina automatizada e idempotente de atualização das 7 camadas oficiais + `camadas_oficiais.pmtiles`.

Modos:
- `--mode daily` (padrão): atualiza IBAMA Embargos e SINAFLOR ASV (PAMGIA), atualiza seus Parquets
  e metadados no `manifest_v2.json` atomicamente e recompila `data/tiles/camadas_oficiais.pmtiles`.
- `--mode weekly`: atualiza FUNAI TI, ICMBio UC, INCRA Quilombola, SFB CNFP (+ IBAMA e SINAFLOR),
  atualiza rótulos públicos e recompila `camadas_oficiais.pmtiles` atomicamente.
- `--mode all`: atualiza todas as 7 bases (incluindo INPE PRODES) e recompila.

Resiliência:
- Se qualquer órgão público falhar ou der timeout, o `.parquet` anterior e o cache `.pmtiles`
  permanecem intactos (escrita atômica em `.tmp` -> `os.replace`) e o serviço em produção
  nunca fica corrompido.
- Suporta `--dry-run` e `--tiles-only` para validações seguras sem baixar nada.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
SCRIPTS_DIR = REPO_ROOT / "scripts"
for p in (SRC_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import build_national_assessment_v2 as v2_builder
import build_official_layers_pmtiles as tiles_builder
from sicar_datahub.config import (
    DATA_DIR,
    OFFICIAL_LAYERS,
    OFFICIAL_PMTILES_FILENAME,
    TILES_DIR,
)

MODE_LAYERS: dict[str, tuple[str, ...]] = {
    "daily": ("ibama_embargo", "openasv_sinaflor"),
    "weekly": (
        "ibama_embargo",
        "openasv_sinaflor",
        "funai_ti",
        "icmbio_uc",
        "incra_quilombola",
        "sfb_cnfp_b",
    ),
    "all": OFFICIAL_LAYERS,
}

LABELED_LAYERS = {"icmbio_uc", "funai_ti", "incra_quilombola", "sfb_cnfp_b"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp_path, path)


def _update_manifests(
    assessment_dir: Path,
    sources_dir: Path,
    updated_sources: dict[str, dict[str, Any]],
) -> None:
    """Atualiza `manifest_v2.json` e `sources_manifest.json` atomicamente preservando entradas existentes."""
    if not updated_sources:
        return

    now_iso = _utc_now()
    manifest_path = assessment_dir / "manifest_v2.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.setdefault("sources", {})
        manifest.setdefault("coverage_by_source", {})
        for name, info in updated_sources.items():
            manifest["sources"][name] = info
            manifest["coverage_by_source"][name] = info.get("coverage", "coberto")
        manifest["sources_refreshed_at_utc"] = now_iso
        _atomic_write_json(manifest_path, manifest)
        print(f"[manifest] Atualizado {manifest_path} ({', '.join(sorted(updated_sources))})", flush=True)

    sources_manifest_path = sources_dir / "sources_manifest.json"
    if sources_manifest_path.is_file() or sources_dir.is_dir():
        existing_sm: dict[str, Any] = {}
        if sources_manifest_path.is_file():
            try:
                existing_sm = json.loads(sources_manifest_path.read_text(encoding="utf-8"))
            except Exception:
                existing_sm = {}
        existing_sm.setdefault("sources", {})
        for name, info in updated_sources.items():
            existing_sm["sources"][name] = info
        existing_sm["updated_at_utc"] = now_iso
        _atomic_write_json(sources_manifest_path, existing_sm)


def _refresh_single_source(layer: str, sources_dir: Path) -> dict[str, Any]:
    """Executa o downloader oficial validado para 1 camada, preservando o Parquet antigo em caso de falha."""
    sources_dir.mkdir(parents=True, exist_ok=True)
    # Garante que build_national_assessment_v2 escreva no sources_dir configurado
    v2_builder.SOURCES_DIR = sources_dir

    if layer in v2_builder.ARCGIS_SOURCES:
        return v2_builder.ingest_arcgis_source(layer, v2_builder.ARCGIS_SOURCES[layer])
    if layer == "icmbio_uc":
        return v2_builder.ingest_icmbio_wfs()
    if layer == "inpe_prodes":
        return v2_builder.ingest_inpe_prodes()
    raise ValueError(f"Camada oficial não suportada: {layer}")


def run_refresh(
    *,
    mode: str = "daily",
    assessment_dir: Path = DATA_DIR / "assessment_v2",
    tiles_dir: Path = TILES_DIR,
    output_path: Path | None = None,
    dry_run: bool = False,
    tiles_only: bool = False,
    force_tiles: bool = False,
    memory_limit: str = "2GB",
    threads: int = 4,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    target_layers = list(MODE_LAYERS[mode])
    sources_dir = assessment_dir / "sources"
    layers_cache_dir = tiles_dir / "official_layers"
    labels_cache_path = tiles_dir / "official_labels_cache.json"
    final_pmtiles = output_path or (tiles_dir / OFFICIAL_PMTILES_FILENAME)

    print(
        f"=== Claraterra Official Layers Refresh ===\n"
        f"Mode: {mode} | Layers: {', '.join(target_layers)}\n"
        f"Assessment dir: {assessment_dir}\n"
        f"Tiles output:   {final_pmtiles}\n"
        f"Flags: dry_run={dry_run}, tiles_only={tiles_only}, force_tiles={force_tiles}",
        flush=True,
    )

    if dry_run:
        tippecanoe_bin = tiles_builder._find_binary("tippecanoe")
        tile_join_bin = tiles_builder._find_binary("tile-join")
        existing_parquets = {
            l: (sources_dir / tiles_builder.LAYER_SPECS[l]["parquet"]).is_file()
            for l in OFFICIAL_LAYERS
        }
        existing_caches = {
            l: tiles_builder._is_valid_pmtiles(layers_cache_dir / f"{l}.pmtiles")
            for l in OFFICIAL_LAYERS
        }
        plan = {
            "mode": mode,
            "dry_run": True,
            "target_layers": target_layers,
            "tippecanoe": tippecanoe_bin,
            "tile_join": tile_join_bin,
            "existing_parquets": existing_parquets,
            "existing_layer_pmtiles_cache": existing_caches,
            "output_exists": tiles_builder._is_valid_pmtiles(final_pmtiles),
        }
        print(json.dumps(plan, indent=2, ensure_ascii=False), flush=True)
        return plan

    updated_sources: dict[str, dict[str, Any]] = {}
    failed_sources: dict[str, str] = {}
    layers_to_rebuild: list[str] = []

    if not tiles_only:
        for layer in target_layers:
            print(f"--- [refresh:{layer}] Iniciando download oficial ---", flush=True)
            try:
                info = _refresh_single_source(layer, sources_dir)
                if info.get("coverage") == "coberto" and not info.get("failure"):
                    updated_sources[layer] = info
                    layers_to_rebuild.append(layer)
                else:
                    err = str(info.get("failure") or "download incompleto")
                    failed_sources[layer] = err
                    print(
                        f"[refresh:{layer}] AVISO: falha controlada ({err}). Parquet anterior preservado.",
                        flush=True,
                    )
            except Exception as exc:
                failed_sources[layer] = f"{type(exc).__name__}: {exc}"
                print(
                    f"[refresh:{layer}] ERRO inesperado ({failed_sources[layer]}). Parquet anterior preservado.",
                    flush=True,
                )

        if updated_sources:
            _update_manifests(assessment_dir, sources_dir, updated_sources)

        if any(l in LABELED_LAYERS for l in layers_to_rebuild):
            try:
                tiles_builder.fetch_public_labels_cache(labels_cache_path)
            except Exception as exc:
                print(f"[labels] Aviso ao atualizar rótulos públicos: {exc}", flush=True)
    else:
        # Modo --tiles-only: recompila as camadas cujos Parquets existam localmente
        for layer in target_layers:
            pq_path = sources_dir / tiles_builder.LAYER_SPECS[layer]["parquet"]
            if pq_path.is_file():
                layers_to_rebuild.append(layer)

    # Recompila apenas as camadas alteradas (ou todas disponíveis no cache para tile-join)
    tile_summary: dict[str, Any] | None = None
    should_build_tiles = bool(layers_to_rebuild) or tiles_only or not tiles_builder._is_valid_pmtiles(final_pmtiles)
    if should_build_tiles:
        if layers_to_rebuild:
            tile_summary = tiles_builder.build_official_pmtiles(
                sources_dir=sources_dir,
                layers_cache_dir=layers_cache_dir,
                output_path=final_pmtiles,
                labels_cache_path=labels_cache_path,
                target_layers=layers_to_rebuild,
                force=True if not tiles_only else force_tiles,
                fetch_labels=False,
                memory_limit=memory_limit,
                threads=threads,
            )
        else:
            # Nenhum parquet local em --tiles-only, mas podemos validar tile-join direto a partir do cache
            cached_files = [
                layers_cache_dir / f"{l}.pmtiles"
                for l in OFFICIAL_LAYERS
                if tiles_builder._is_valid_pmtiles(layers_cache_dir / f"{l}.pmtiles")
            ]
            if not cached_files:
                raise RuntimeError(
                    "Nenhum Parquet local nem cache de camadas .pmtiles encontrado para compilar."
                )
            tile_join_bin = tiles_builder._find_binary("tile-join")
            merge_info = tiles_builder.merge_official_layers(cached_files, final_pmtiles, tile_join_bin)
            tile_summary = {
                "generated_at_utc": _utc_now(),
                "output": str(final_pmtiles),
                "included_layers": [p.stem for p in cached_files],
                "layers_count": len(cached_files),
                "merge": merge_info,
            }
    else:
        print(
            "[tiles] Nenhuma base foi alterada nesta execução e camadas_oficiais.pmtiles já está válido; mantendo arquivo atual.",
            flush=True,
        )

    result = {
        "mode": mode,
        "finished_at_utc": _utc_now(),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "updated_sources": sorted(updated_sources.keys()),
        "failed_sources": failed_sources,
        "rebuilt_layers": layers_to_rebuild,
        "tiles": tile_summary,
    }
    print(f"=== Refresh concluído em {result['elapsed_seconds']}s ===", flush=True)
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Atualização automatizada (daily/weekly/all) das 7 bases oficiais e camadas_oficiais.pmtiles."
    )
    parser.add_argument(
        "--mode",
        choices=("daily", "weekly", "all"),
        default="daily",
        help="daily: IBAMA + SINAFLOR | weekly: 6 bases (sem PRODES) | all: todas as 7.",
    )
    parser.add_argument(
        "--assessment-dir",
        default=str(DATA_DIR / "assessment_v2"),
        help="Diretório do Assessment v2 contendo manifest_v2.json e sources/.",
    )
    parser.add_argument(
        "--tiles-dir",
        default=str(TILES_DIR),
        help="Diretório de saída dos arquivos PMTiles.",
    )
    parser.add_argument(
        "--output",
        default="",
        help="Caminho opcional de saída do PMTiles final.",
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
        "--dry-run",
        action="store_true",
        help="Apenas valida ambiente, binários e plano sem baixar ou alterar arquivos.",
    )
    parser.add_argument(
        "--tiles-only",
        action="store_true",
        help="Não baixa dados externos; apenas recompila/mescla camadas_oficiais.pmtiles.",
    )
    parser.add_argument(
        "--force-tiles",
        action="store_true",
        help="Força recompilação das camadas alvo em modo --tiles-only.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    run_refresh(
        mode=args.mode,
        assessment_dir=Path(args.assessment_dir),
        tiles_dir=Path(args.tiles_dir),
        output_path=Path(args.output) if args.output.strip() else None,
        dry_run=args.dry_run,
        tiles_only=args.tiles_only,
        force_tiles=args.force_tiles,
        memory_limit=args.memory_limit,
        threads=args.threads,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
