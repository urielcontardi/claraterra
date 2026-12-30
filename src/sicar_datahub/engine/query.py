"""Motor de Consultas Cloud-Native Geospatial (DuckDB Spatial + GeoParquet + Cache LRU).

Executa consultas granulares com BBOX predicate pushdown, point-in-polygon real,
exportação pré-filtrada (GeoJSON, CSV, GeoParquet) e tempos do motor. Métricas
legadas de banda comparam JSON estimado a uma referência WFS baseada no
manifesto ou de fallback; não medem tráfego HTTP ou de storage.
"""

from __future__ import annotations

import hashlib
import io
import os
import json
import threading
import time
from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import pyarrow.parquet as pq
from shapely import orient_polygons, wkb
from shapely.geometry import mapping

from sicar_datahub.config import ENRICHED_DIR, LAKEHOUSE_DIR, resolve_assessment_v2_dir
from sicar_datahub.engine.assessment import (
    Assessment,
    AssessmentStoreV2,
    METHODOLOGY_SUMMARY,
    build_federal_sources_catalog,
    build_property_audit_links,
    compute_unified_verdict,
    extract_property_bbox,
    not_assessed,
    not_assessed_v2,
)
from sicar_datahub.engine.rules_engine import RuleEngine
from sicar_datahub.engine.screening import IRU_ATE_4_MF_SQL, NEUTRAL_REASON, REVIEW_LABELS, SCORE_SCOPES
from sicar_datahub.engine.geoid import published_geoid
from sicar_datahub.engine.geoparquet import attach_geo_metadata
from sicar_datahub.engine.storage import DuckDBPool, RemoteSnapshot, UF_NAMES, partition_paths, read_parquet


# Não deixa colunas extras do snapshot passarem pelo export público.
_PUBLIC_PARQUET_ATTRS = (
    "cod_imovel|uf|municipio|cod_municipio_ibge|status_imovel|condicao|tipo_imovel|area|m_fiscal|"
    "dat_criacao|data_atualizacao|xmin|ymin|xmax|ymax|centroid_lon|centroid_lat|geom_valid|geoid|"
    "days_since_creation|days_since_update|is_small_property|rectification_count|morton|overlap_count|"
    "overlap_pct|iso19157_score|iso19157_notes|esg_score|esg_grade|esg_reason|cluster_id|cluster_name"
)


@dataclass
class QueryFilters:
    uf: str | None = None
    municipio: str | None = None
    cod_municipio_ibge: int | None = None
    cod_imovel: str | None = None
    geoid: str | None = None
    status_imovel: str | None = None
    condicao: str | None = None
    tipo_imovel: str | None = None
    min_area: float | None = None
    max_area: float | None = None
    min_mf: float | None = None
    max_mf: float | None = None
    iru_ate_4_mf: bool | None = None
    updated_since: str | None = None
    updated_before: str | None = None
    created_after: str | None = None
    created_before: str | None = None
    esg_grade: str | None = None
    cluster_name: str | None = None
    has_overlap: bool | None = None
    min_overlap_pct: float | None = None
    bbox: tuple[float, float, float, float] | None = None  # minx, miny, maxx, maxy
    lat: float | None = None
    lon: float | None = None
    limit: int = 200
    offset: int = 0
    include_geometry: bool = False
    simplify: bool = False
    ogc_bbox: tuple[float, float, float, float] | None = None  # CRS84 e interseção real
    ogc_datetime: tuple[str | None, str | None] | None = None
    geojson_crs84: bool = False


class CarQueryEngine:
    def __init__(
        self, enriched_dir: Path = ENRICHED_DIR, lakehouse_dir: Path = LAKEHOUSE_DIR,
        *, remote: RemoteSnapshot | None = None, pool_size: int = 4, threads: int = 2,
        assessment_dir: Path | None = None,
        assessment_v2_dir: Path | None = None,
    ) -> None:
        self.enriched_dir = enriched_dir
        self.lakehouse_dir = lakehouse_dir
        self.remote = remote
        self._lock = threading.Lock()
        self._cache: OrderedDict[str, Any] = OrderedDict()
        self._cache_max = 256
        self._cache_bytes = 0
        self._cache_max_bytes = 32 * 1024 * 1024
        self._telemetry = {
            "total_queries": 0,
            "cache_hits": 0,
            "total_bytes_served": 0,
            "estimated_traditional_bytes_avoided": 0,
            "avg_latency_ms": 0.0,
        }
        self._baseline_uf_bytes: dict[str, int] = {}
        self._uf_full_bboxes: dict[str, tuple[float, float, float, float]] = {}
        if remote:
            root = remote.root.rstrip("/")
            self._properties = {uf: f"{root}/enriched/uf={uf}/data.parquet" for uf in sorted(remote.ufs)}
            self._history = {uf: f"{root}/lakehouse/historico/uf={uf}/data.parquet" for uf in sorted(remote.history_ufs)}
        else:
            self._properties = partition_paths(enriched_dir)
            self._history = partition_paths(lakehouse_dir / "historico")
            self._load_manifest_baselines()
            self._load_uf_bboxes_from_cache()

        if assessment_dir is not None and self.remote:
            raise ValueError("CAR_ASSESSMENT_DIR só é suportado com partições locais.")
        if assessment_v2_dir is not None and self.remote:
            raise ValueError("CAR_ASSESSMENT_V2_DIR só é suportado com partições locais.")
        self._pool = DuckDBPool(remote, pool_size, threads)
        self.assessment = Assessment(assessment_dir, self._properties) if assessment_dir is not None else None
        self.assessment_v2 = (
            AssessmentStoreV2(assessment_v2_dir, pool=self._pool)
            if assessment_v2_dir is not None
            else None
        )
        self.rule_engine = RuleEngine()

    def assessment_for(self, item: dict[str, Any]) -> dict[str, Any]:
        return self.assessment.lookup(item) if self.assessment is not None else not_assessed()

    def assessment_v2_for(self, item: dict[str, Any]) -> dict[str, Any]:
        return self.assessment_v2.lookup(item) if self.assessment_v2 is not None else not_assessed_v2()

    def assessment_v2_batch(self, items: list[dict[str, Any]] | list[str]) -> dict[str, dict[str, Any]]:
        if self.assessment_v2 is not None:
            return self.assessment_v2.lookup_batch(items)
        out: dict[str, dict[str, Any]] = {}
        for entry in items:
            cod = entry.get("cod_imovel") if isinstance(entry, dict) else str(entry)
            if cod:
                out[str(cod)] = not_assessed_v2()
        return out

    def get_assessment_v2_summary(self) -> dict[str, Any] | None:
        return self.assessment_v2.get_summary() if self.assessment_v2 is not None else None

    def get_assessment_sources(self) -> dict[str, Any]:
        if self.assessment_v2 is not None:
            return self.assessment_v2.get_sources()
        fallback = build_federal_sources_catalog(None)
        return {
            "schema_version": 2,
            "manifest_loaded": False,
            "generated_at_utc": None,
            "area_crs": "EPSG:6933",
            "asv_full_coverage_threshold": 0.85,
            "sliver_thresholds": {"max_area_ha": 0.5, "max_pct": 1.0},
            "ufs_count": len(self._properties),
            "total_imoveis": None,
            "methodology_summary": METHODOLOGY_SUMMARY,
            "count": len(fallback),
            "sources": fallback,
        }

    def evaluate_item_rules(
        self,
        item: dict[str, Any],
        *,
        assessment_v2: dict[str, Any] | None = None,
        reference_date: str | None = None,
    ) -> dict[str, Any]:
        chosen = assessment_v2 if (assessment_v2 and assessment_v2.get("matched")) else item.get("assessment")
        return self.rule_engine.evaluate_property(
            item,
            assessment=chosen,
            reference_date=reference_date,
        )

    def connection(self):
        return self._pool.connection()

    def close(self) -> None:
        self._pool.close()

    def local_cache_path(self, name: str) -> Path | None:
        if self.remote or not self._properties:
            return None
        path = self.enriched_dir / name
        try:
            latest = max(Path(p).stat().st_mtime_ns for p in self._properties.values())
            return path if path.stat().st_mtime_ns >= latest else None
        except OSError:
            return None

    def _load_manifest_baselines(self) -> None:
        mpath = self.lakehouse_dir / "manifest.json"
        if mpath.exists():
            try:
                m = json.loads(mpath.read_text(encoding="utf-8"))
                for uf, info in (m.get("ufs") or {}).items():
                    raw_b = (info.get("imoveis") or {}).get("raw_geojson_bytes", 25_000_000)
                    self._baseline_uf_bytes[uf.upper()] = int(raw_b)
            except Exception:
                pass

    def _load_uf_bboxes_from_cache(self) -> None:
        cpath = self.local_cache_path("national_map_clusters_cache.json")
        if cpath is None:
            return
        try:
            data = json.loads(cpath.read_text(encoding="utf-8"))
            for uf, bb in (data.get("_uf_full_bboxes") or {}).items():
                if uf in self._properties and isinstance(bb, list) and len(bb) == 4:
                    self._uf_full_bboxes[uf] = tuple(map(float, bb))
        except (OSError, ValueError, TypeError):
            pass

    def _imoveis_source_sql(
        self,
        uf: str | None = None,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> str | None:
        if uf:
            path = self._properties.get(uf.upper())
            return read_parquet([path]) if path else None
        paths = []
        for code, path in self._properties.items():
            bb = self._uf_full_bboxes.get(code)
            if bbox is not None and bb is not None:
                minx, miny, maxx, maxy = bbox
                left, bottom, right, top = bb
                if right < minx or left > maxx or top < miny or bottom > maxy:
                    continue
            paths.append(path)
        return read_parquet(paths) if paths else None

    def imoveis_relation(
        self, uf: str | None = None, bbox: tuple[float, float, float, float] | None = None
    ) -> str:
        source = self._imoveis_source_sql(uf, bbox)
        if source is not None:
            return source
        # Relação vazia com schema correto para UF ausente.
        return f"(SELECT * FROM {read_parquet(list(self._properties.values())[:1])} WHERE false)"

    def historico_relation(self, uf: str | None = None) -> str | None:
        paths = [self._history[uf.upper()]] if uf and uf.upper() in self._history else (
            [] if uf else list(self._history.values())
        )
        return read_parquet(paths) if paths else None

    def _baseline_bytes(self, uf: str | None) -> int:
        if uf and uf.upper() in self._baseline_uf_bytes:
            return self._baseline_uf_bytes[uf.upper()]
        if self._baseline_uf_bytes:
            return sum(self._baseline_uf_bytes.values())
        return 30_000_000

    def _cache_key(self, prefix: str, payload: Any) -> str:
        raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        return f"{prefix}:{hashlib.sha1(raw).hexdigest()}"

    def _cache_get(self, key: str) -> Any | None:
        with self._lock:
            item = self._cache.get(key)
            if item is not None:
                self._cache.move_to_end(key)
        return deepcopy(item)

    def _cache_set(self, key: str, value: Any) -> None:
        size = value["_size_bytes"]
        if size > self._cache_max_bytes:
            return
        entry = deepcopy(value)
        with self._lock:
            previous = self._cache.pop(key, None)
            if previous is not None:
                self._cache_bytes -= previous["_size_bytes"]
            self._cache[key] = entry
            self._cache_bytes += size
            while len(self._cache) > self._cache_max or self._cache_bytes > self._cache_max_bytes:
                _, old = self._cache.popitem(last=False)
                self._cache_bytes -= old["_size_bytes"]

    @staticmethod
    def _normalize_date_upper(value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) == 10:
            return f"{cleaned}T23:59:59Z"
        return cleaned

    def _build_where(self, f: QueryFilters) -> tuple[str, list[Any]]:
        clauses: list[str] = ["1=1"]
        params: list[Any] = []

        if f.uf:
            clauses.append("uf = ?")
            params.append(f.uf.upper())
        if f.municipio:
            clauses.append("strip_accents(LOWER(municipio)) LIKE strip_accents(LOWER(?))")
            params.append(f"%{f.municipio.strip()}%")
        if f.cod_municipio_ibge is not None:
            clauses.append("cod_municipio_ibge = ?")
            params.append(int(f.cod_municipio_ibge))
        if f.cod_imovel:
            clauses.append("cod_imovel = ?")
            params.append(f.cod_imovel.strip())
        if f.geoid:
            clauses.append("geoid = ?")
            params.append(published_geoid(f.geoid) or "")
        if f.status_imovel:
            clauses.append("status_imovel = ?")
            params.append(f.status_imovel.upper())
        if f.condicao:
            clauses.append("LOWER(condicao) LIKE LOWER(?)")
            params.append(f"%{f.condicao.strip()}%")
        if f.tipo_imovel:
            clauses.append("tipo_imovel = ?")
            params.append(f.tipo_imovel.upper())
        if f.min_area is not None:
            clauses.append("area >= ?")
            params.append(float(f.min_area))
        if f.max_area is not None:
            clauses.append("area <= ?")
            params.append(float(f.max_area))
        if f.min_mf is not None:
            clauses.append("m_fiscal >= ?")
            params.append(float(f.min_mf))
        if f.max_mf is not None:
            clauses.append("m_fiscal <= ?")
            params.append(float(f.max_mf))
        if f.iru_ate_4_mf is not None:
            clauses.append(IRU_ATE_4_MF_SQL if f.iru_ate_4_mf else f"NOT {IRU_ATE_4_MF_SQL}")
        if f.updated_since:
            clauses.append("data_atualizacao >= ?")
            params.append(f.updated_since.strip())
        if f.updated_before:
            clauses.append("data_atualizacao <= ?")
            params.append(self._normalize_date_upper(f.updated_before))
        if f.created_after:
            clauses.append("dat_criacao >= ?")
            params.append(f.created_after.strip())
        if f.created_before:
            clauses.append("dat_criacao <= ?")
            params.append(self._normalize_date_upper(f.created_before))
        if f.esg_grade:
            clauses.append("esg_grade = ?")
            params.append(f.esg_grade.upper())
        if f.cluster_name:
            clauses.append("LOWER(cluster_name) LIKE LOWER(?)")
            params.append(f"%{f.cluster_name.strip()}%")
        if f.has_overlap is True:
            clauses.append("overlap_count > 0")
        elif f.has_overlap is False:
            clauses.append("overlap_count = 0")
        if f.min_overlap_pct is not None:
            clauses.append("overlap_pct >= ?")
            params.append(float(f.min_overlap_pct))

        # BBOX spatial predicate pushdown direto sobre estatísticas de Row Groups Parquet
        if f.bbox is not None:
            minx, miny, maxx, maxy = f.bbox
            clauses.append("xmax >= ? AND xmin <= ? AND ymax >= ? AND ymin <= ?")
            params.extend([minx, maxx, miny, maxy])

        if f.ogc_bbox is not None:
            west, south, east, north = f.ogc_bbox
            # OGC Core inclui feições sem geometria; bbox normal cruza um
            # envelope, enquanto bbox que cruza o antimeridiano cruza dois.
            boxes = [(west, east)] if west <= east else [(west, 180.0), (-180.0, east)]
            intersections = []
            for left, right in boxes:
                intersections.append(
                    "ST_Intersects(ST_Transform(geometry, 'EPSG:4674', 'EPSG:4326', always_xy := true), "
                    "ST_MakeEnvelope(?, ?, ?, ?))"
                )
                params.extend([left, south, right, north])
            clauses.append("(geometry IS NULL OR " + " OR ".join(intersections) + ")")

        if f.ogc_datetime is not None:
            start, end = f.ogc_datetime
            instant = "TRY_CAST(data_atualizacao AS TIMESTAMPTZ)"
            bounds = []
            if start is not None:
                bounds.append(f"{instant} >= CAST(? AS TIMESTAMPTZ)")
                params.append(start)
            if end is not None:
                bounds.append(f"{instant} <= CAST(? AS TIMESTAMPTZ)")
                params.append(end)
            if bounds:
                clauses.append(f"({instant} IS NULL OR (" + " AND ".join(bounds) + "))")

        # Point-in-polygon real: pré-filtra por BBOX no Parquet e valida com ST_Contains
        if f.lat is not None and f.lon is not None:
            clauses.append("xmin <= ? AND xmax >= ? AND ymin <= ? AND ymax >= ?")
            params.extend([f.lon, f.lon, f.lat, f.lat])
            clauses.append("ST_Contains(geometry, ST_Point(?, ?))")
            params.extend([f.lon, f.lat])

        return " AND ".join(clauses), params

    def _record_telemetry(self, latency_ms: float, bytes_served: int, uf: str | None, cache_hit: bool) -> dict[str, Any]:
        baseline = self._baseline_bytes(uf)
        saved = max(0, baseline - bytes_served)
        reduction_pct = round((saved / max(1, baseline)) * 100.0, 3)

        with self._lock:
            n = self._telemetry["total_queries"]
            self._telemetry["total_queries"] = n + 1
            if cache_hit:
                self._telemetry["cache_hits"] += 1
            self._telemetry["total_bytes_served"] += bytes_served
            self._telemetry["estimated_traditional_bytes_avoided"] += saved
            self._telemetry["avg_latency_ms"] = round(
                ((self._telemetry["avg_latency_ms"] * n) + latency_ms) / (n + 1), 2
            )
        return {
            "latency_ms": round(latency_ms, 2),
            "cache_hit": cache_hit,
            "bytes_served": bytes_served,
            "traditional_wfs_bytes": baseline,
            "bandwidth_saved_bytes": saved,
            "bandwidth_reduction_pct": reduction_pct,
        }

    def query_imoveis(self, f: QueryFilters) -> dict[str, Any]:
        t0 = time.perf_counter()
        ckey = self._cache_key("query", f.__dict__)
        cached = self._cache_get(ckey)
        if cached is not None:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            out = dict(cached)
            out["telemetry"] = self._record_telemetry(elapsed_ms, cached["_size_bytes"], f.uf, True)
            out.pop("_size_bytes", None)
            return out

        source_sql = self._imoveis_source_sql(f.uf, f.bbox)
        limit = max(1, min(2000, int(f.limit)))
        offset = max(0, int(f.offset))

        if source_sql is None:
            payload_core = {
                "total_matched": 0,
                "returned": 0,
                "limit": limit,
                "offset": offset,
                "items": [],
            }
            size_bytes = len(json.dumps(payload_core, default=str).encode("utf-8"))
            self._cache_set(ckey, {**payload_core, "_size_bytes": size_bytes})
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return {
                **payload_core,
                "telemetry": self._record_telemetry(elapsed_ms, size_bytes, f.uf, False),
            }

        where_sql, params = self._build_where(f)
        cols = [
            "cod_imovel",
            "geoid",
            "uf",
            "municipio",
            "cod_municipio_ibge",
            "status_imovel",
            "condicao",
            "tipo_imovel",
            "area",
            "m_fiscal",
            "is_small_property",
            "dat_criacao",
            "data_atualizacao",
            "centroid_lon",
            "centroid_lat",
            "xmin",
            "ymin",
            "xmax",
            "ymax",
            "geom_valid",
            "overlap_count",
            "overlap_pct",
            "rectification_count",
            "iso19157_score",
            "iso19157_notes",
            "esg_grade",
            "esg_score",
            "esg_reason",
            "score_scope",
            "cluster_id",
            "cluster_name",
        ]
        replacements = {"is_small_property": IRU_ATE_4_MF_SQL, "esg_reason": NEUTRAL_REASON,
                        "score_scope": SCORE_SCOPES}
        select_exprs = [f"{replacements[c]} AS {c}" if c in replacements else c for c in cols]
        use_simplify = bool(f.include_geometry and f.simplify)
        if f.include_geometry:
            cols.append("geometry")
            if use_simplify:
                select_exprs.append(
                    "ST_AsGeoJSON(ST_SimplifyPreserveTopology(geometry, 0.0002)) AS geometry"
                )
            else:
                geom = "ST_Transform(geometry, 'EPSG:4674', 'EPSG:4326', always_xy := true)" if f.geojson_crs84 else "geometry"
                select_exprs.append(f"ST_AsWKB({geom}) AS geometry")

        select_cols = ", ".join(select_exprs)
        with self.connection() as con:
            total = con.execute(
                f"SELECT COUNT(*) FROM {source_sql} WHERE {where_sql}",
                params,
            ).fetchall()[0][0]

            rows = con.execute(
                f"""
                SELECT {select_cols}
                FROM {source_sql}
                WHERE {where_sql}
                ORDER BY esg_score DESC, area DESC, cod_imovel ASC, geoid ASC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()

        items = []
        for r in rows:
            rec = dict(zip(cols, r))
            if f.include_geometry:
                raw_geom = rec.pop("geometry", None)
                if raw_geom is not None:
                    try:
                        if use_simplify:
                            rec["geometry"] = json.loads(raw_geom)
                        else:
                            geom = wkb.loads(bytes(raw_geom))
                            rec["geometry"] = mapping(orient_polygons(geom) if f.geojson_crs84 else geom) if not geom.is_empty else None
                    except Exception:
                        rec["geometry"] = None
                else:
                    rec["geometry"] = None
            items.append(rec)

        if items:
            v2_verdict_map = (
                self.assessment_v2.lookup_verdict_batch(items)
                if self.assessment_v2 is not None
                else {}
            )
            for rec in items:
                verdict = compute_unified_verdict(rec, v2_verdict_map.get(str(rec.get("cod_imovel") or "")))
                rec["verdict_level"] = verdict["verdict_level"]
                rec["verdict_label"] = verdict["verdict_label"]

        payload_core = {
            "total_matched": int(total),
            "returned": len(items),
            "limit": limit,
            "offset": offset,
            "items": items,
        }
        size_bytes = len(json.dumps(payload_core, default=str).encode("utf-8"))
        cache_entry = {**payload_core, "_size_bytes": size_bytes}
        self._cache_set(ckey, cache_entry)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            **payload_core,
            "telemetry": self._record_telemetry(elapsed_ms, size_bytes, f.uf, False),
        }

    def uf_hint(self, code: str) -> str | None:
        c = code.strip().upper()
        geoid = published_geoid(c)
        if geoid:
            return geoid[9:11]
        if len(c) >= 3 and c[2] == "-" and c[:2] in UF_NAMES:
            return c[:2]
        return None

    def get_imovel_detail(self, cod_or_geoid: str) -> dict[str, Any] | None:
        t0 = time.perf_counter()
        key = cod_or_geoid.strip()
        uf_hint = self.uf_hint(key)
        f = QueryFilters(
            uf=uf_hint,
            geoid=key if key.upper().startswith("GEOID-") else None,
            cod_imovel=None if key.upper().startswith("GEOID-") else key,
            limit=1,
            include_geometry=True,
        )
        res = self.query_imoveis(f)
        if not res["items"]:
            return None
        item = res["items"][0]

        # Busca histórico real de retificações deste imóvel
        hist_records = []
        hist_source = self.historico_relation(item["uf"])
        if hist_source:
            with self.connection() as con:
                hrows = con.execute(
                    f"""
                    SELECT dat_criacao, status_imovel, area, m_fiscal, tipo_imovel, flg_ativo
                    FROM {hist_source}
                    WHERE cod_imovel = ?
                    ORDER BY dat_criacao ASC
                    """,
                    [item["cod_imovel"]],
                ).fetchall()
            for hr in hrows:
                hist_records.append(
                    {
                        "dat_criacao": hr[0],
                        "status_imovel": hr[1],
                        "area": hr[2],
                        "m_fiscal": hr[3],
                        "tipo_imovel": hr[4],
                        "flg_ativo": hr[5],
                    }
                )

        item["assessment"] = self.assessment_for(item)
        item["assessment_v2"] = self.assessment_v2_for(item)
        verdict = compute_unified_verdict(item, item["assessment_v2"])
        item["verdict_level"] = verdict["verdict_level"]
        item["verdict_label"] = verdict["verdict_label"]
        item["rule_evaluation"] = self.evaluate_item_rules(item, assessment_v2=item["assessment_v2"])
        bbox = extract_property_bbox(item)
        item["bbox"] = bbox
        catalog_urls = {
            s["key"]: s["catalog_url"]
            for s in self.get_assessment_sources().get("sources", [])
            if isinstance(s, dict) and s.get("key") and s.get("catalog_url")
        }
        item["audit_links"] = (
            build_property_audit_links(
                str(item.get("cod_imovel") or ""),
                str(item.get("uf") or ""),
                bbox,
                catalog_urls=catalog_urls,
            )
            if bbox is not None
            else {}
        )
        item["historico_retificacoes"] = hist_records
        item["telemetry"] = res["telemetry"]
        item["telemetry"]["detail_total_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        return item

    def fetch_properties_batch(
        self,
        codes: list[str],
        *,
        include_geometry: bool = True,
        max_codes: int = 200,
    ) -> tuple[list[dict[str, Any]], list[str]]:
        """Busca imóveis completos em lote (com Hive partition pruning por UF e geometria opcional)."""
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in codes:
            c = str(raw or "").strip()
            if c and c not in seen:
                seen.add(c)
                cleaned.append(c)
            if len(cleaned) >= max_codes:
                break
        if not cleaned:
            return [], []

        by_uf: dict[str | None, list[str]] = {}
        for c in cleaned:
            uf_h = self.uf_hint(c)
            if uf_h is None or uf_h in self._properties:
                by_uf.setdefault(uf_h, []).append(c)

        cols = [
            "cod_imovel",
            "geoid",
            "uf",
            "municipio",
            "cod_municipio_ibge",
            "status_imovel",
            "condicao",
            "tipo_imovel",
            "area",
            "m_fiscal",
            "is_small_property",
            "dat_criacao",
            "data_atualizacao",
            "centroid_lon",
            "centroid_lat",
            "xmin",
            "ymin",
            "xmax",
            "ymax",
            "geom_valid",
            "overlap_count",
            "overlap_pct",
            "rectification_count",
            "iso19157_score",
            "esg_grade",
            "esg_score",
            "esg_reason",
            "score_scope",
            "cluster_name",
        ]
        replacements = {
            "is_small_property": IRU_ATE_4_MF_SQL,
            "esg_reason": NEUTRAL_REASON,
            "score_scope": SCORE_SCOPES,
        }
        select_exprs = [f"{replacements[c]} AS {c}" if c in replacements else c for c in cols]
        if include_geometry:
            cols.append("geometry")
            select_exprs.append("ST_AsWKB(geometry) AS geometry")
        projection = ", ".join(select_exprs)

        by_key: dict[str, dict[str, Any]] = {}
        with self.connection() as con:
            for uf_key, group in by_uf.items():
                src = self._imoveis_source_sql(uf_key)
                if src is None:
                    continue
                placeholders = ", ".join(["?"] * len(group))
                rows = con.execute(
                    f"""
                    SELECT {projection}
                    FROM {src}
                    WHERE cod_imovel IN ({placeholders}) OR geoid IN ({placeholders})
                    """,
                    [*group, *[published_geoid(g) or "" for g in group]],
                ).fetchall()
                for r in rows:
                    rec = dict(zip(cols, r))
                    if include_geometry:
                        raw_geom = rec.pop("geometry", None)
                        if raw_geom is not None:
                            try:
                                geom = wkb.loads(bytes(raw_geom))
                                rec["geometry"] = mapping(geom) if not geom.is_empty else None
                            except Exception:
                                rec["geometry"] = None
                        else:
                            rec["geometry"] = None
                    if rec.get("cod_imovel"):
                        by_key[rec["cod_imovel"]] = rec
                    if rec.get("geoid"):
                        by_key[rec["geoid"]] = rec

        ordered: list[dict[str, Any]] = []
        not_found: list[str] = []
        emitted_codes: set[str] = set()
        for c in cleaned:
            hit = by_key.get(c) or by_key.get(published_geoid(c) or "")
            if hit is None:
                not_found.append(c)
            else:
                cid = str(hit.get("cod_imovel") or c)
                if cid not in emitted_codes:
                    emitted_codes.add(cid)
                    ordered.append(hit)
        return ordered, not_found

    def esg_check_batch(self, codes: list[str]) -> dict[str, Any]:
        """Pré-triagem cadastral em lote (com Hive partition pruning por UF)."""
        t0 = time.perf_counter()
        cleaned = [c.strip() for c in codes if c and c.strip()][:500]
        if not cleaned:
            return {"count": 0, "results": [], "latency_ms": 0.0}

        # Agrupa códigos por UF para ler SOMENTE as partições necessárias (escala 8,45M imóveis!)
        by_uf: dict[str | None, list[str]] = {}
        for c in cleaned:
            uf_h = self.uf_hint(c)
            if uf_h is None or uf_h in self._properties:
                by_uf.setdefault(uf_h, []).append(c)
        cols = [
            "cod_imovel",
            "geoid",
            "uf",
            "municipio",
            "status_imovel",
            "condicao",
            "tipo_imovel",
            "area",
            "m_fiscal",
            "is_small_property",
            "overlap_count",
            "overlap_pct",
            "rectification_count",
            "iso19157_score",
            "esg_grade",
            "esg_score",
            "esg_reason",
            "score_scope",
            "cluster_name",
            "data_atualizacao",
        ]
        replacements = {"is_small_property": IRU_ATE_4_MF_SQL, "esg_reason": NEUTRAL_REASON,
                        "score_scope": SCORE_SCOPES}
        projection = ", ".join(f"{replacements[c]} AS {c}" if c in replacements else c for c in cols)
        all_rows = []
        with self.connection() as con:
            for uf_key, group in by_uf.items():
                src = self._imoveis_source_sql(uf_key)
                if src is None:
                    continue
                placeholders = ", ".join(["?"] * len(group))
                rows = con.execute(
                    f"""
                    SELECT {projection}
                    FROM {src}
                    WHERE cod_imovel IN ({placeholders}) OR geoid IN ({placeholders})
                    """,
                    [*group, *[published_geoid(g) or "" for g in group]],
                ).fetchall()
                all_rows.extend(rows)

        results = []
        for r in all_rows:
            rec = dict(zip(cols, r))
            rec["credit_recommendation"] = (
                REVIEW_LABELS.get(rec["esg_grade"], "Sem classificação")
                if rec["score_scope"] == "heuristica_legada" else "Sem classificação"
            )
            rec["assessment"] = self.assessment_for(rec)
            # Flag legada refere-se à projeção, não ao risco de vincular registros.
            rec["lgpd_personal_data_exposed"] = False
            results.append(rec)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        size_bytes = len(json.dumps(results, default=str).encode("utf-8"))
        tel = self._record_telemetry(elapsed_ms, size_bytes, None, False)
        return {
            "requested": len(cleaned),
            "found": len(results),
            "lgpd_compliant": False,  # Não há atestado de conformidade.
            "privacy_scope": "A projeção não inclui CPF ou titular; o código, o GeoID e a localização "
                             "podem vincular registros. Não implica anonimato nem certificação LGPD.",
            "standard": "Claraterra GeoID legado (formato próprio)",
            "results": results,
            "telemetry": tel,
        }

    def export_filtered(self, f: QueryFilters, fmt: str = "geojson") -> tuple[bytes, str, str]:
        """Exporta apenas o recorte pré-filtrado em GeoJSON, CSV ou GeoParquet."""
        fmt_l = fmt.lower().strip()
        src = self.imoveis_relation(f.uf, f.bbox) if fmt_l in {"csv", "geoparquet"} else None
        where_sql, params = self._build_where(f)
        limit = max(1, min(5000, int(f.limit)))
        if fmt_l == "geoparquet":
            with self.connection() as con:
                tbl = con.sql(
                    f"""
                    SELECT * REPLACE ({NEUTRAL_REASON} AS esg_reason, {IRU_ATE_4_MF_SQL} AS is_small_property)
                    FROM (SELECT COLUMNS('^({_PUBLIC_PARQUET_ATTRS})$'), ST_AsWKB(geometry) AS geometry,
                                 {SCORE_SCOPES} AS score_scope
                    FROM {src}
                    WHERE {where_sql}
                    ORDER BY esg_score DESC, area DESC, cod_imovel ASC, geoid ASC
                    LIMIT ? OFFSET ?) snapshot_rows
                    """,
                    params=[*params, limit, max(0, int(f.offset))],
                ).to_arrow_table()
            buf = io.BytesIO()
            pq.write_table(attach_geo_metadata(tbl), buf, compression="zstd")
            return buf.getvalue(), "application/vnd.apache.parquet", "sicar_recorte.parquet"

        if fmt_l == "csv":
            with self.connection() as con:
                df = con.execute(
                    f"""
                    SELECT cod_imovel, geoid, uf, municipio, cod_municipio_ibge,
                           status_imovel, condicao, tipo_imovel, area, m_fiscal,
                           {IRU_ATE_4_MF_SQL} AS is_small_property, dat_criacao, data_atualizacao,
                           overlap_count, overlap_pct, rectification_count,
                           iso19157_score, esg_grade, esg_score, {SCORE_SCOPES} AS score_scope, cluster_name,
                           centroid_lon, centroid_lat
                    FROM {src}
                    WHERE {where_sql}
                    ORDER BY esg_score DESC, area DESC, cod_imovel ASC, geoid ASC
                    LIMIT ? OFFSET ?
                    """,
                    [*params, limit, max(0, int(f.offset))],
                ).df()
            return df.to_csv(index=False).encode("utf-8"), "text/csv; charset=utf-8", "sicar_recorte.csv"

        # Default: GeoJSON FeatureCollection (RFC 7946 / CRS84)
        f_geo = QueryFilters(**{**f.__dict__, "include_geometry": True, "geojson_crs84": True, "limit": limit})
        res = self.query_imoveis(f_geo)
        fc = {
            "type": "FeatureCollection",
            "numberMatched": res["total_matched"],
            "numberReturned": res["returned"],
            "features": [
                {
                    "type": "Feature",
                    "id": item["cod_imovel"],
                    "geometry": item["geometry"],
                    "properties": {k: v for k, v in item.items() if k != "geometry"},
                }
                for item in res["items"]
            ],
        }
        return (
            json.dumps(fc, ensure_ascii=False).encode("utf-8"),
            "application/geo+json; charset=utf-8",
            "sicar_recorte.geojson",
        )

    def _run_generated_sql(self, sql: str, limit: int = 100, *, uf: str | None = None) -> list[dict[str, Any]]:
        """Executa SQL somente leitura sobre a view virtual 'imoveis' (usado pelo NL-to-SQL)."""
        # Uso exclusivo pelo compilador determinístico; nunca recebe SQL da requisição.
        cleaned = sql.strip().rstrip(";")
        if not cleaned.upper().startswith("SELECT"):
            raise ValueError("Apenas consultas SELECT são permitidas.")
        forbidden = ("DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "COPY", "ATTACH", "PRAGMA")
        upper = cleaned.upper()
        for kw in forbidden:
            if f" {kw} " in f" {upper} ":
                raise ValueError(f"Comando proibido detectado: {kw}")

        src = self.imoveis_relation(uf)
        with self.connection() as con:
            con.execute(
                f"CREATE OR REPLACE TEMP VIEW imoveis AS "
                f"SELECT * EXCLUDE (geometry) FROM {src}"
            )
            cur = con.execute(cleaned)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()[:limit]
        return [dict(zip(cols, r)) for r in rows]

    def get_map_clusters(self, f: QueryFilters | None = None) -> dict[str, Any]:
        """Resumo espacial por UF para visão geral do snapshot."""
        t0 = time.perf_counter()
        active_filters = f or QueryFilters()
        filter_payload = {
            k: v
            for k, v in active_filters.__dict__.items()
            if k not in {"limit", "offset", "include_geometry", "simplify", "bbox", "lat", "lon"}
            and v is not None
        }
        is_unfiltered = len(filter_payload) == 0
        ckey = "map_clusters:national" if is_unfiltered else self._cache_key("map_clusters", filter_payload)

        cached = self._cache_get(ckey)
        if cached is not None:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            out = {k: v for k, v in cached.items() if not k.startswith("_")}
            out["telemetry"] = self._record_telemetry(elapsed_ms, cached["_size_bytes"], None, True)
            return out

        disk_cache_path = self.local_cache_path("national_map_clusters_cache.json") if is_unfiltered else None
        if disk_cache_path is not None:
            try:
                loaded = json.loads(disk_cache_path.read_text(encoding="utf-8"))
                clusters_loaded = loaded.get("clusters") or []
                if {row["uf"] for row in clusters_loaded} == self._properties.keys():
                    payload_core = {
                        "total_imoveis": int(loaded["total_imoveis"]),
                        "total_ufs": int(loaded["total_ufs"]),
                        "area_total_ha": float(loaded["area_total_ha"]),
                        "clusters": clusters_loaded,
                    }
                    size_bytes = len(json.dumps(payload_core, default=str).encode("utf-8"))
                    self._cache_set(ckey, {**payload_core, "_size_bytes": size_bytes})
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                    return {
                        **payload_core,
                        "telemetry": self._record_telemetry(elapsed_ms, size_bytes, None, True),
                    }
            except Exception:
                pass

        src = self.imoveis_relation(active_filters.uf)
        where_sql, params = self._build_where(active_filters)
        with self.connection() as con:
            rows = con.execute(
                f"""
                SELECT
                    uf,
                    COUNT(*) AS total_imoveis,
                    ROUND(COALESCE(SUM(area), 0), 1) AS area_total_ha,
                    ROUND(AVG(CASE WHEN overlap_count > 0 THEN 100.0 ELSE 0.0 END), 1) AS overlap_pct,
                    ROUND(AVG(overlap_pct), 2) AS avg_overlap_pct,
                    ROUND(AVG(esg_score), 1) AS avg_esg_score,
                    ROUND(AVG(CASE WHEN centroid_lat BETWEEN -34 AND 6 AND centroid_lon BETWEEN -74 AND -34 THEN centroid_lat END), 4) AS centroid_lat,
                    ROUND(AVG(CASE WHEN centroid_lat BETWEEN -34 AND 6 AND centroid_lon BETWEEN -74 AND -34 THEN centroid_lon END), 4) AS centroid_lon,
                    ROUND(QUANTILE_CONT(CASE WHEN xmin BETWEEN -74 AND -34 THEN xmin END, 0.01), 4) AS min_lon,
                    ROUND(QUANTILE_CONT(CASE WHEN ymin BETWEEN -34 AND 6 THEN ymin END, 0.01), 4) AS min_lat,
                    ROUND(QUANTILE_CONT(CASE WHEN xmax BETWEEN -74 AND -34 THEN xmax END, 0.99), 4) AS max_lon,
                    ROUND(QUANTILE_CONT(CASE WHEN ymax BETWEEN -34 AND 6 THEN ymax END, 0.99), 4) AS max_lat
                FROM {src}
                WHERE {where_sql}
                GROUP BY uf
                ORDER BY total_imoveis DESC
                """,
                params,
            ).fetchall()

        clusters: list[dict[str, Any]] = []
        total_imoveis = 0
        area_total_ha = 0.0

        for r in rows:
            uf_code = str(r[0]).upper()
            cnt = int(r[1])
            area = float(r[2] or 0.0)
            ov_pct = float(r[3] or 0.0)
            avg_ov = float(r[4] or 0.0)
            avg_esg = float(r[5] or 0.0)
            clat = float(r[6]) if r[6] is not None else -14.235
            clon = float(r[7]) if r[7] is not None else -51.925
            min_lon = float(r[8]) if r[8] is not None else clon - 1.0
            min_lat = float(r[9]) if r[9] is not None else clat - 1.0
            max_lon = float(r[10]) if r[10] is not None else clon + 1.0
            max_lat = float(r[11]) if r[11] is not None else clat + 1.0
            esg_grade = "A" if avg_esg >= 75 else "B" if avg_esg >= 58 else "C" if avg_esg >= 42 else "D"

            clusters.append(
                {
                    "uf": uf_code,
                    "total_imoveis": cnt,
                    "area_total_ha": area,
                    "overlap_pct": ov_pct,
                    "avg_overlap_pct": avg_ov,
                    "avg_esg_score": avg_esg,
                    "esg_grade": esg_grade,
                    "centroid_lat": clat,
                    "centroid_lon": clon,
                    "bbox": [min_lon, min_lat, max_lon, max_lat],
                }
            )
            total_imoveis += cnt
            area_total_ha += area

        payload_core = {
            "total_imoveis": total_imoveis,
            "total_ufs": len(clusters),
            "area_total_ha": round(area_total_ha, 1),
            "clusters": clusters,
        }
        size_bytes = len(json.dumps(payload_core, default=str).encode("utf-8"))
        self._cache_set(ckey, {**payload_core, "_size_bytes": size_bytes})

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {
            **payload_core,
            "telemetry": self._record_telemetry(elapsed_ms, size_bytes, None, False),
        }

    def get_telemetry(self) -> dict[str, Any]:
        with self._lock:
            t = dict(self._telemetry)
        total_avoided = t["estimated_traditional_bytes_avoided"]
        total_served = t["total_bytes_served"]
        t["overall_reduction_pct"] = (
            round((total_avoided / max(1, total_avoided + total_served)) * 100.0, 2)
            if t["total_queries"] > 0
            else 0.0
        )
        t["ufs_loaded"] = sorted(self._properties)
        t["storage"] = "remote" if self.remote else "local"
        t["assessment_v2_enabled"] = self.assessment_v2 is not None
        t["assessment_v2_ufs"] = len(self.assessment_v2.ufs) if self.assessment_v2 is not None else 0
        return t


_ENGINE_SINGLETON: CarQueryEngine | None = None
_ENGINE_LOCK = threading.Lock()


def get_engine() -> CarQueryEngine:
    global _ENGINE_SINGLETON
    with _ENGINE_LOCK:
        if _ENGINE_SINGLETON is None:
            bundle = os.getenv("CAR_ASSESSMENT_DIR")
            remote = RemoteSnapshot.from_env()
            v2_dir = None if remote else resolve_assessment_v2_dir()
            _ENGINE_SINGLETON = CarQueryEngine(
                assessment_dir=Path(bundle) if bundle else None,
                assessment_v2_dir=v2_dir,
                remote=remote,
                pool_size=int(os.getenv("CAR_DUCKDB_POOL_SIZE", "4")),
                threads=int(os.getenv("CAR_DUCKDB_THREADS", "2")),
            )
        return _ENGINE_SINGLETON


def close_engine() -> None:
    global _ENGINE_SINGLETON
    with _ENGINE_LOCK:
        old, _ENGINE_SINGLETON = _ENGINE_SINGLETON, None
    if old is not None:
        old.close()
