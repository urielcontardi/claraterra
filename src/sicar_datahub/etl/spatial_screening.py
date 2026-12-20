"""Cálculo offline de pré-triagem. Sem inferência de situação jurídica."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import shapely
from pyproj import CRS, Transformer
from shapely.errors import GEOSException
from shapely.strtree import STRtree

AREA_CRS = CRS.from_epsg(6933)
MIN_AREA_M2 = 1e-6  # tolerância numérica, não um limiar jurídico
MAX_CANDIDATES = 10_000
VALID_STATUS = {"AT", "PE", "SU", "CA"}
VALID_TIPOS = {"IRU", "AST", "PCT"}
ENV_PREFIXES = ("ibama_embargo", "funai_ti", "icmbio_uc")
CAR_PREFIXES = ("overlap_iru_iru", "overlap_iru_ast_pct")


@dataclass(frozen=True)
class Assessment:
    coverage: str
    status: str
    count: int | None = None
    area_ha: float | None = None
    pct: float | None = None
    reason: str | None = None


def unknown(reason: str, covered: bool = False) -> Assessment:
    return Assessment("coberto" if covered else "nao_coberto", "nao_avaliado", reason=reason)


def read_geoparquet_crs(schema) -> CRS:
    """Read GeoParquet CRS; handle legacy project metadata with EPSG ID only."""
    import json

    metadata = json.loads((schema.metadata or {})[b"geo"])
    crs = metadata["columns"]["geometry"].get("crs", "OGC:CRS84")
    if crs is None:
        raise ValueError("CRS nulo (desconhecido); não é seguro inferir coordenadas")
    if isinstance(crs, dict) and crs.get("id", {}).get("authority") == "EPSG":
        return CRS.from_epsg(crs["id"]["code"])
    return CRS.from_user_input(crs)


def project_polygons(geometries, source_crs) -> np.ndarray:
    """Project valid 2D polygons only; invalid/empty/unsupported input becomes None."""
    geoms = np.asarray(geometries, dtype=object)
    result = np.full(len(geoms), None, dtype=object)
    if not len(geoms):
        return result
    bounds = shapely.bounds(geoms)
    ok = (
        np.isin(shapely.get_type_id(geoms), [3, 6])
        & shapely.is_valid(geoms)
        & ~shapely.is_empty(geoms)
        & np.isfinite(bounds).all(axis=1)
    )
    src = CRS.from_user_input(source_crs)
    if src.is_geographic:
        ok &= (
            (bounds[:, 0] >= -180) & (bounds[:, 2] <= 180)
            & (bounds[:, 1] >= -86) & (bounds[:, 3] <= 86)
            & (bounds[:, 2] - bounds[:, 0] < 180)
        )
    transformer = Transformer.from_crs(src, AREA_CRS, always_xy=True)

    def xy(coords):
        return np.column_stack(transformer.transform(coords[:, 0], coords[:, 1]))

    projected = shapely.transform(geoms[ok], xy)
    valid = (
        np.isfinite(shapely.bounds(projected)).all(axis=1)
        & shapely.is_valid(projected)
        & (shapely.area(projected) > MIN_AREA_M2)
    )
    result[np.flatnonzero(ok)[valid]] = projected[valid]
    return result


class PolygonIndex:
    def __init__(self, geometries, ids=None):
        self.geometries = np.asarray(geometries, dtype=object)
        self.ids = np.asarray(ids, dtype=object) if ids is not None else None
        self.tree = STRtree(self.geometries)

    def compare(self, geom, exclude_id=None, max_candidates=MAX_CANDIDATES) -> Assessment:
        if geom is None:
            return unknown("geometria_consultada_invalida", covered=True)
        try:
            indices = self.tree.query(geom)
            if self.ids is not None and exclude_id is not None:
                indices = indices[self.ids[indices] != exclude_id]
            if len(indices) > max_candidates:
                return unknown("limite_de_candidatos", covered=True)
            if not len(indices):
                return Assessment("coberto", "sem_intersecao", 0, 0.0, 0.0)
            parts = shapely.intersection(geom, self.geometries[indices])
            positive = shapely.area(parts) > MIN_AREA_M2
            if not positive.any():
                return Assessment("coberto", "sem_intersecao", 0, 0.0, 0.0)
            area = float(shapely.area(shapely.union_all(parts[positive])))
            count = len(set(self.ids[indices[positive]])) if self.ids is not None else int(positive.sum())
            return Assessment("coberto", "intersecao", count, area / 10_000, min(100., 100. * area / geom.area))
        except GEOSException:
            return unknown("erro_topologico", covered=True)


def write_metrics(df: pd.DataFrame, prefix: str, assessments: list[Assessment]) -> None:
    for key in Assessment.__dataclass_fields__:
        dtype = {"count": "Int32", "area_ha": "Float64", "pct": "Float64"}.get(key, "string")
        df[f"{prefix}_{key}"] = pd.array([getattr(result, key) for result in assessments], dtype=dtype)


def add_cadastral(df: pd.DataFrame, projected: np.ndarray, queries=None) -> None:
    status = df["status_imovel"].fillna("")
    kind = df["tipo_imovel"].fillna("")
    active = status.isin(["AT", "PE", "SU"]).to_numpy()
    iru = kind.eq("IRU").to_numpy()
    collective = kind.isin(["AST", "PCT"]).to_numpy()
    codes = df["cod_imovel"].tolist()
    usable = ~shapely.is_missing(projected)
    queries = np.ones(len(df), dtype=bool) if queries is None else queries
    identified = df["cod_imovel"].fillna("").ne("").to_numpy()
    for prefix, target in zip(CAR_PREFIXES, (iru, collective)):
        eligible = active & target & usable & identified
        index = PolygonIndex(projected[eligible], df.loc[eligible, "cod_imovel"])
        no_scope = unknown("fora_do_escopo_iru_ativo_identificado")
        out = [
            index.compare(geom, exclude_id=code) if in_scope else no_scope
            for geom, code, in_scope in zip(projected, codes, active & iru & identified & queries)
        ]
        write_metrics(df, prefix, out)
    # Compatibilidade de schema: os campos antigos passam a representar somente IRU×IRU.
    df["overlap_count"] = df["overlap_iru_iru_count"]
    df["overlap_pct"] = df["overlap_iru_iru_pct"]
    mf = pd.to_numeric(df["m_fiscal"], errors="coerce")
    df["iru_ate_4_mf"] = (kind.eq("IRU") & mf.gt(0) & mf.le(4)).fillna(False)
    df["is_small_property"] = df["iru_ate_4_mf"]  # alias legado de contagem, não comprovação


def add_pre_screening(df: pd.DataFrame, prefixes=CAR_PREFIXES + ENV_PREFIXES) -> None:
    review = df["status_imovel"].fillna("").ne("AT") | ~df["geom_valid"].fillna(False)
    unknown_result = np.zeros(len(df), dtype=bool)
    for prefix in prefixes:
        result = df.get(f"{prefix}_status", pd.Series("nao_avaliado", index=df.index))
        review |= result.eq("intersecao")
        unknown_result |= result.eq("nao_avaliado").to_numpy()
    df["pre_triagem_status"] = pd.array(
        np.select([review.to_numpy(dtype=bool), unknown_result], ["revisao_sugerida", "dados_insuficientes"],
                  default="consulta_indicativa"), dtype="string"
    )


def geo_metadata(wkbs, crs) -> bytes:
    import json

    types = {"Polygon" if t == 3 else "MultiPolygon" for t in shapely.get_type_id(
        shapely.from_wkb(wkbs, on_invalid="ignore")) if t in (3, 6)}
    return json.dumps({
        "version": "1.1.0",
        "primary_column": "geometry",
        "columns": {"geometry": {"encoding": "WKB", "geometry_types": sorted(types),
                                  "crs": CRS.from_user_input(crs).to_json_dict()}},
    }).encode()


def add_legacy_placeholders(df: pd.DataFrame) -> None:
    """Keep older reader schemas loadable without generating grades or scores."""
    df["esg_grade"] = "NAO_CLASSIFICADO"
    df["esg_score"] = pd.array([pd.NA] * len(df), dtype="Int32")
    df["esg_reason"] = "Pré-triagem de dados; não é parecer de crédito ou conformidade."
    names = [
        "Consulta indicativa",
        "Dados insuficientes",
        "Revisão sugerida",
    ]
    ids = {"consulta_indicativa": 0, "dados_insuficientes": 1, "revisao_sugerida": 2}
    df["cluster_id"] = df["pre_triagem_status"].map(ids).astype("int32")
    df["cluster_name"] = np.asarray(names)[df["cluster_id"].to_numpy()]


def add_quality_heuristic(df: pd.DataFrame) -> None:
    """Heurística de qualidade do cadastro, não certificação ISO 19157."""
    n = len(df)
    status = df["status_imovel"].fillna("").to_numpy(dtype=str)
    tipo = df["tipo_imovel"].fillna("").to_numpy(dtype=str)
    area = df["area"].fillna(0.0).to_numpy(dtype=np.float64)
    ov = df["overlap_pct"].fillna(0.0).to_numpy(dtype=np.float64)
    gval = df["geom_valid"].fillna(False).to_numpy(dtype=bool)
    upd_days = pd.to_numeric(df["days_since_update"], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)

    # Indicador heurístico de qualidade (0-100)
    iso = np.full(n, 100.0, dtype=np.float64)
    iso -= (~gval) * 30.0
    iso -= (area <= 0) * 20.0
    iso -= (~np.isin(status, list(VALID_STATUS))) * 10.0
    iso -= (~np.isin(tipo, list(VALID_TIPOS))) * 10.0
    iso -= np.where(ov >= 25.0, 25.0, np.where(ov >= 5.0, 12.0, np.where(ov >= 1.0, 4.0, 0.0)))
    iso -= (np.isnan(upd_days) | (upd_days > 1825.0)) * 8.0
    iso = np.round(np.clip(iso, 0.0, 100.0), 1)

    iso_notes = np.where(
        ~gval,
        "Geometria inválida ou indisponível",
        np.where(
            ov >= 25.0,
            "Interseção IRU × IRU (≥25%)",
            np.where(
                ov >= 5.0,
                "Interseção IRU × IRU (5–25%)",
                np.where(np.isnan(upd_days), "Data de atualização indisponível", np.where(
                    upd_days > 1825.0, "Sem atualização há mais de 5 anos", "Sem alerta na heurística de qualidade"
                )),
            ),
        ),
    )

    df["iso19157_score"] = iso
    df["iso19157_notes"] = iso_notes
