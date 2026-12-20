"""Read-only integration for an immutable, local Phase 2 bundle."""
from __future__ import annotations

import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path

import pyarrow.parquet as pq

from sicar_datahub.etl.spatial_screening import CAR_PREFIXES, ENV_PREFIXES

THEMES = ENV_PREFIXES + CAR_PREFIXES
METRICS = ("coverage", "status", "count", "area_ha", "pct", "reason")
MISSING = dict(coverage="nao_coberto", status="nao_avaliado",
               count=None, area_ha=None, pct=None)
PRE_TRIAGEM = {"revisao_sugerida", "dados_insuficientes", "consulta_indicativa"}


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Assessment:
    """Index the small bundle once per worker, without keeping its geometries."""

    def __init__(self, bundle: Path, partitions: dict[str, str]):
        try:
            self._load(bundle, partitions)
        except Exception as exc:
            raise ValueError("CAR_ASSESSMENT_DIR não contém um sidecar v1 válido para o snapshot local.") from exc

    def _load(self, bundle: Path, partitions: dict[str, str]) -> None:
        manifest_path = bundle / "manifest.json"
        if manifest_path.stat().st_size > 1024 * 1024:
            raise ValueError("Manifesto excede o limite de 1 MiB.")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        car, assessment = manifest["car"], manifest["assessment"]
        bbox = manifest["bbox_crs84"]
        if (manifest["schema_version"] != 1 or len(car["ufs"]) != 1
                or assessment["file"] != "assessment.parquet"
                or len(bbox) != 4 or not all(math.isfinite(v) for v in bbox)
                or not (-180 <= bbox[0] < bbox[2] <= 180 and -90 <= bbox[1] < bbox[3] <= 90)
                or manifest["area"]["crs"] != "EPSG:6933"):
            raise ValueError("Schema ou recorte não suportado.")
        uf = car["ufs"][0]
        if uf not in partitions or _sha256(Path(partitions[uf])) != car["sha256"]:
            raise ValueError("Checksum da partição CAR não corresponde ao sidecar.")
        path = bundle / "assessment.parquet"
        if path.stat().st_size > 64 * 1024 * 1024 or _sha256(path) != assessment["sha256"]:
            raise ValueError("Parquet excede 64 MiB ou checksum não corresponde.")
        parquet = pq.ParquetFile(path)
        if not 0 < parquet.metadata.num_rows == car["emitted_rows"] <= 12_000:
            raise ValueError("Cardinalidade inválida para o sidecar.")
        columns = ["cod_imovel", "geoid", "uf", "pre_triagem_status"]
        columns += [f"{theme}_{metric}" for theme in THEMES for metric in METRICS]
        self._rows = {}
        for row in parquet.read(columns=columns).to_pylist():
            key = row["cod_imovel"]
            if not key or key in self._rows or row["uf"] != uf or row["pre_triagem_status"] not in PRE_TRIAGEM:
                raise ValueError("Chave ou pré-triagem inválida no sidecar.")
            themes = {}
            for theme in THEMES:
                metrics = {m: row[f"{theme}_{m}"] for m in METRICS}
                coverage, status = metrics["coverage"], metrics["status"]
                values = [metrics[m] for m in ("count", "area_ha", "pct")]
                if coverage not in {"coberto", "nao_coberto"}:
                    raise ValueError("Cobertura inválida.")
                if status == "nao_avaliado":
                    valid = values == [None, None, None] and bool(metrics["reason"])
                elif status == "sem_intersecao":
                    valid = coverage == "coberto" and values == [0, 0, 0]
                else:
                    valid = (status == "intersecao" and coverage == "coberto"
                             and all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in values))
                if not valid:
                    raise ValueError("Estado e métricas inconsistentes no sidecar.")
                themes[theme] = metrics
            self._rows[key] = (row["geoid"], row["pre_triagem_status"], themes)
        self._uf = uf
        self._provenance = {
            "scope": "recorte_offline",
            "uf": uf,
            "bbox_crs84": bbox,
            "generated_at_utc": manifest["generated_at_utc"],
            "area_crs": manifest["area"]["crs"],
            "car_sha256": car["sha256"],
            "assessment_sha256": assessment["sha256"],
            "sources": {
                theme: {
                    **{k: source.get(k) for k in ("official_catalog", "layer", "state", "geoparquet_sha256")},
                    "retrieved_at_utc": max(
                        (r["retrieved_at_utc"] for r in source.get("requests", []) if r.get("retrieved_at_utc")),
                        default=None,
                    ),
                }
                for theme, source in ((theme, manifest["sources"][theme]) for theme in ENV_PREFIXES)
            },
        }

    def lookup(self, item: dict) -> dict:
        hit = self._rows.get(item["cod_imovel"]) if item["uf"] == self._uf else None
        if hit and hit[0] == item["geoid"]:
            return dict(schema_version=1, matched=True, pre_triagem_status=hit[1],
                        themes=deepcopy(hit[2]), provenance=deepcopy(self._provenance))
        return not_assessed("sem_linha_no_recorte")


def not_assessed(reason: str = "sidecar_nao_configurado") -> dict:
    return dict(schema_version=1, matched=False, pre_triagem_status="dados_insuficientes",
                themes={theme: {**MISSING, "reason": reason} for theme in THEMES}, provenance=None)
