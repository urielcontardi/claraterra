"""Read-only integration for immutable local sidecar bundles (v1 MT pilot & v2 National 27 UFs)."""
from __future__ import annotations

import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pyarrow.parquet as pq

from sicar_datahub.config import resolve_assessment_v2_dir
from sicar_datahub.engine.storage import DuckDBPool, UF_NAMES, partition_paths, sql_string
from sicar_datahub.etl.spatial_screening import CAR_PREFIXES, ENV_PREFIXES

THEMES = ENV_PREFIXES + CAR_PREFIXES
METRICS = ("coverage", "status", "count", "area_ha", "pct", "reason")
MISSING = dict(coverage="nao_coberto", status="nao_avaliado",
               count=None, area_ha=None, pct=None)
PRE_TRIAGEM = {"revisao_sugerida", "dados_insuficientes", "consulta_indicativa"}

METHODOLOGY_SUMMARY = (
    "Interseção geométrica real em área equivalente EPSG:6933 com união de sobreposições; "
    "lascas < 0,5 ha e < 1% são sinalizadas como alerta de borda; reconciliação ASV/PRODES "
    "usa limiar de 85% de cobertura espacial."
)

# Catálogo público das 7 bases federais (metadados institucionais estáticos;
# datas, contagens de polígonos válidos, URLs e SHA-256 são sempre lidos de manifest_v2.json)
FEDERAL_SOURCE_CATALOG: tuple[dict[str, str], ...] = (
    {
        "key": "ibama_embargo",
        "label": "Embargos do IBAMA",
        "agency": "IBAMA",
        "default_catalog_url": "https://dadosabertos.ibama.gov.br/pt_BR/dataset/termos-de-embargo",
        "default_endpoint_url": "https://pamgia.ibama.gov.br/server/rest/services/SISCOM/publico/MapServer/3/query",
        "methodology_note": "Termos de embargo ambiental vigentes (polígonos oficiais), cruzados em área equivalente EPSG:6933 com união de sobreposições.",
    },
    {
        "key": "funai_ti",
        "label": "Terras Indígenas (FUNAI)",
        "agency": "FUNAI",
        "default_catalog_url": "https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas/geprocessamento",
        "default_endpoint_url": "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_terra_indigena_a/MapServer/12/query",
        "methodology_note": "Limites oficiais de Terras Indígenas publicados pela FUNAI, avaliados por interseção geométrica real em EPSG:6933.",
    },
    {
        "key": "icmbio_uc",
        "label": "Unidades de Conservação (ICMBio)",
        "agency": "ICMBio",
        "default_catalog_url": "https://www.gov.br/icmbio/pt-br/dados-icmbio/dados_geoespaciais/dados_geoespaciais",
        "default_endpoint_url": "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows",
        "methodology_note": "Unidades de Conservação Federais (INDE/ICMBio), verificadas por interseção geométrica em área equivalente EPSG:6933.",
    },
    {
        "key": "incra_quilombola",
        "label": "Territórios Quilombolas (INCRA)",
        "agency": "INCRA",
        "default_catalog_url": "https://certificacao.incra.gov.br/csv_shp/export_shp.py",
        "default_endpoint_url": "https://pamgia.ibama.gov.br/server/rest/services/BasesSincronizadas/lim_quilombos_incra_a/MapServer/0/query",
        "methodology_note": "Polígonos oficiais de Territórios Quilombolas (INCRA), cruzados por interseção geométrica real em EPSG:6933.",
    },
    {
        "key": "sfb_cnfp_b",
        "label": "Florestas Públicas Não Destinadas (SFB)",
        "agency": "SFB",
        "default_catalog_url": "https://snif.florestal.gov.br/pt-br/florestas-publicas",
        "default_endpoint_url": "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_area_nao_destinada_a/MapServer/6/query",
        "methodology_note": "Cadastro Nacional de Florestas Públicas (CNFP Tipo B — não destinadas), filtro tipo='TIPO B', em EPSG:6933.",
    },
    {
        "key": "inpe_prodes",
        "label": "Desmatamento Recente (INPE PRODES)",
        "agency": "INPE",
        "default_catalog_url": "https://terrabrasilis.dpi.inpe.br/downloads/",
        "default_endpoint_url": "https://terrabrasilis.dpi.inpe.br/download/dataset/",
        "methodology_note": "Desmatamento anual oficial nos 6 biomas brasileiros (TerraBrasilis/PRODES), recortes pós-2019 (CMN) e pós-2020 (EUDR).",
    },
    {
        "key": "openasv_sinaflor",
        "label": "Autorizações de Supressão (IBAMA SINAFLOR)",
        "agency": "IBAMA / SINAFLOR",
        "default_catalog_url": "https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/6",
        "default_endpoint_url": "https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/6/query",
        "methodology_note": "Autorizações Emitidas/Retificadas de ASV e Uso Alternativo do Solo; reconciliação neutra sobre PRODES com limiar de 85% de cobertura.",
    },
)


def build_federal_sources_catalog(manifest_or_sources: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Monta a lista auditável das 7 bases federais a partir do manifest_v2.json (ou fallback seguro)."""
    raw_sources: dict[str, Any] = {}
    if isinstance(manifest_or_sources, dict):
        candidate = manifest_or_sources.get("sources")
        if isinstance(candidate, dict):
            raw_sources = candidate
        else:
            raw_sources = manifest_or_sources

    items: list[dict[str, Any]] = []
    for meta in FEDERAL_SOURCE_CATALOG:
        key = meta["key"]
        src = raw_sources.get(key) if isinstance(raw_sources.get(key), dict) else {}
        features_raw = src.get("features") if src.get("features") is not None else src.get("valid_polygons")
        try:
            valid_polygons = int(features_raw) if features_raw is not None else None
        except (TypeError, ValueError):
            valid_polygons = None

        items.append({
            "key": key,
            "label": meta["label"],
            "agency": meta["agency"],
            "catalog_url": src.get("official_catalog") or src.get("catalog_url") or meta["default_catalog_url"],
            "endpoint_url": src.get("endpoint") or src.get("endpoint_url") or meta["default_endpoint_url"],
            "retrieved_at_utc": src.get("retrieved_at_utc"),
            "valid_polygons": valid_polygons,
            "sha256": src.get("sha256"),
            "coverage": src.get("coverage") or ("coberto" if valid_polygons else "nao_coberto"),
            "layer": src.get("layer"),
            "methodology_note": meta["methodology_note"],
        })
    return items


def load_federal_sources_from_manifest(bundle: Path | None = None) -> list[dict[str, Any]]:
    """Lê `manifest_v2.json` dinamicamente quando disponível, com fallback seguro para catálogo público."""
    target_dir = bundle if bundle is not None else resolve_assessment_v2_dir()
    if target_dir is not None:
        manifest_path = Path(target_dir) / "manifest_v2.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                return build_federal_sources_catalog(manifest)
            except Exception:
                pass
    return build_federal_sources_catalog(None)


SICAR_PUBLIC_PORTAL_URL = "https://consultapublica.car.gov.br/publico/imoveis/index"
MAPBIOMAS_ALERTA_CATALOG_URL = "https://plataforma.alerta.mapbiomas.org/"
_DEFAULT_CATALOG_BY_KEY: dict[str, str] = {
    meta["key"]: meta["default_catalog_url"] for meta in FEDERAL_SOURCE_CATALOG
}

# Roteamento do workspace principal INPE TerraBrasilis PRODES por UF/bioma (WFS 2.0.0 JSON)
_PRODES_WORKSPACE_BY_UF: dict[str, tuple[str, str]] = {
    # Amazônia
    **{uf: ("prodes-amazon-nb", "prodes-amazon-nb:yearly_deforestation_biome") for uf in ("AC", "AM", "AP", "PA", "RO", "RR")},
    # Cerrado
    **{uf: ("prodes-cerrado-nb", "prodes-cerrado-nb:yearly_deforestation") for uf in ("BA", "DF", "GO", "MA", "MS", "MT", "PI", "TO")},
    # Caatinga
    **{uf: ("prodes-caatinga-nb", "prodes-caatinga-nb:yearly_deforestation") for uf in ("AL", "CE", "PB", "PE", "RN", "SE")},
    # Mata Atlântica
    **{uf: ("prodes-mata-atlantica-nb", "prodes-mata-atlantica-nb:yearly_deforestation") for uf in ("ES", "MG", "PR", "RJ", "SC", "SP")},
    # Pampa
    "RS": ("prodes-pampa-nb", "prodes-pampa-nb:yearly_deforestation"),
}
_DEFAULT_PRODES_WORKSPACE: tuple[str, str] = ("prodes-cerrado-nb", "prodes-cerrado-nb:yearly_deforestation")


def extract_property_bbox(item: dict[str, Any]) -> list[float] | None:
    """Extrai [xmin, ymin, xmax, ymax] em WGS84 a partir de bbox, colunas xmin..ymax ou geometria."""
    raw_bbox = item.get("bbox")
    if isinstance(raw_bbox, (list, tuple)) and len(raw_bbox) == 4:
        try:
            vals = [float(v) for v in raw_bbox]
            if all(math.isfinite(v) for v in vals) and vals[0] <= vals[2] and vals[1] <= vals[3]:
                return vals
        except (TypeError, ValueError):
            pass

    coords = (item.get("xmin"), item.get("ymin"), item.get("xmax"), item.get("ymax"))
    if all(v is not None for v in coords):
        try:
            vals = [float(v) for v in coords]
            if all(math.isfinite(v) for v in vals) and vals[0] <= vals[2] and vals[1] <= vals[3]:
                return vals
        except (TypeError, ValueError):
            pass

    geom = item.get("geometry")
    if isinstance(geom, dict) and geom.get("coordinates") is not None:
        xs: list[float] = []
        ys: list[float] = []

        def _collect(node: Any) -> None:
            if isinstance(node, (list, tuple)):
                if len(node) >= 2 and isinstance(node[0], (int, float)) and isinstance(node[1], (int, float)):
                    x, y = float(node[0]), float(node[1])
                    if math.isfinite(x) and math.isfinite(y):
                        xs.append(x)
                        ys.append(y)
                else:
                    for child in node:
                        _collect(child)

        _collect(geom.get("coordinates"))
        if xs and ys:
            return [min(xs), min(ys), max(xs), max(ys)]

    lon = item.get("centroid_lon")
    lat = item.get("centroid_lat")
    if lon is not None and lat is not None:
        try:
            x, y = float(lon), float(lat)
            if math.isfinite(x) and math.isfinite(y):
                return [x, y, x, y]
        except (TypeError, ValueError):
            pass

    return None


def build_property_audit_links(
    cod_imovel: str,
    uf: str,
    bbox: list[float] | tuple[float, ...],
    *,
    catalog_urls: dict[str, str] | None = None,
) -> dict[str, dict[str, str]]:
    """Gera deep-links oficiais específicos do imóvel (5 PAMGIA HTML + 3 WFS JSON + MapBiomas Alerta).

    - Queries PAMGIA (`f=html`) usam o `bbox` exato (`xmin,ymin,xmax,ymax`, 6 casas decimais)
      para evitar puxar vizinhos distantes.
    - Fichas WFS 2.0.0 JSON oficiais (INPE TerraBrasilis PRODES roteado por UF/bioma,
      ICMBio/INDE e SICAR GeoServer) substituem `application/openlayers` por registros
      estruturados HTTP 200 sem quadrado branco.
    - Link visual complementar do MapBiomas Alerta (`/car/{cod_imovel}`) oferece imagens
      de satélite antes/depois quando há alerta PRODES.
    """
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return {}
    try:
        xmin, ymin, xmax, ymax = (float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]))
    except (TypeError, ValueError):
        return {}
    if not all(math.isfinite(v) for v in (xmin, ymin, xmax, ymax)):
        return {}
    if xmin > xmax or ymin > ymax:
        return {}

    cod_clean = str(cod_imovel or "").strip()
    uf_resolved = _infer_uf(cod_clean, uf) or str(uf or "").strip().upper()
    uf_lower = uf_resolved.lower()
    cod_enc = quote(cod_clean, safe="-_")

    # BBOX exato (6 casas decimais) para queries PAMGIA f=html e WFS JSON
    xmin_s = f"{xmin:.6f}"
    ymin_s = f"{ymin:.6f}"
    xmax_s = f"{xmax:.6f}"
    ymax_s = f"{ymax:.6f}"
    exact_geom = f"{xmin_s},{ymin_s},{xmax_s},{ymax_s}"
    wfs_latlon_bbox = f"{ymin_s},{xmin_s},{ymax_s},{xmax_s}"

    prodes_ws, prodes_layer = _PRODES_WORKSPACE_BY_UF.get(uf_resolved, _DEFAULT_PRODES_WORKSPACE)

    cat = dict(_DEFAULT_CATALOG_BY_KEY)
    if isinstance(catalog_urls, dict):
        for k, v in catalog_urls.items():
            if v:
                cat[k] = str(v)

    links: dict[str, dict[str, str]] = {
        "ibama_embargo": {
            "url": (
                "https://pamgia.ibama.gov.br/server/rest/services/SISCOM/publico/MapServer/3/query"
                f"?geometry={exact_geom}&geometryType=esriGeometryEnvelope&inSR=4326"
                "&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=false&f=html"
            ),
            "action_label": "Ver registros desta área no IBAMA",
            "dossier_action_label": "Auditar esta área no IBAMA",
            "mode": "official_records_html",
            "catalog_url": cat["ibama_embargo"],
        },
        "openasv_sinaflor": {
            "url": (
                "https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/6/query"
                f"?geometry={exact_geom}&geometryType=esriGeometryEnvelope&inSR=4326"
                "&spatialRel=esriSpatialRelIntersects"
                "&where=status_autorizacao+IN+(%27Autoriza%C3%A7%C3%A3o+Emitida%27,%27Autoriza%C3%A7%C3%A3o+Retificada%27)"
                "&outFields=*&returnGeometry=false&f=html"
            ),
            "action_label": "Ver registros desta área no IBAMA",
            "dossier_action_label": "Auditar esta área no SINAFLOR",
            "mode": "official_records_html",
            "catalog_url": cat["openasv_sinaflor"],
        },
        "funai_ti": {
            "url": (
                "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_terra_indigena_a/MapServer/12/query"
                f"?geometry={exact_geom}&geometryType=esriGeometryEnvelope&inSR=4326"
                "&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=false&f=html"
            ),
            "action_label": "Ver registros desta área no IBAMA",
            "dossier_action_label": "Auditar esta área na FUNAI/PAMGIA",
            "mode": "official_records_html",
            "catalog_url": cat["funai_ti"],
        },
        "incra_quilombola": {
            "url": (
                "https://pamgia.ibama.gov.br/server/rest/services/BasesSincronizadas/lim_quilombos_incra_a/MapServer/0/query"
                f"?geometry={exact_geom}&geometryType=esriGeometryEnvelope&inSR=4326"
                "&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=false&f=html"
            ),
            "action_label": "Ver registros desta área no IBAMA",
            "dossier_action_label": "Auditar esta área no INCRA/PAMGIA",
            "mode": "official_records_html",
            "catalog_url": cat["incra_quilombola"],
        },
        "sfb_cnfp_b": {
            "url": (
                "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_area_nao_destinada_a/MapServer/6/query"
                f"?geometry={exact_geom}&geometryType=esriGeometryEnvelope&inSR=4326"
                "&spatialRel=esriSpatialRelIntersects&where=tipo%3D%27TIPO+B%27"
                "&outFields=*&returnGeometry=false&f=html"
            ),
            "action_label": "Ver registros desta área no IBAMA",
            "dossier_action_label": "Auditar esta área no SFB/PAMGIA",
            "mode": "official_records_html",
            "catalog_url": cat["sfb_cnfp_b"],
        },
        "icmbio_uc": {
            "url": (
                "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows"
                "?service=WFS&version=2.0.0&request=GetFeature&typeNames=ICMBio:limiteucsfederais_a"
                f"&bbox={wfs_latlon_bbox},urn:ogc:def:crs:EPSG::4326"
                "&propertyName=cd_cnuc,nome_uc,categoria,grupo,esfera,uf,municipio,cria_ano,cria_ato,ha_total,org_gestor"
                "&outputFormat=application/json"
            ),
            "action_label": "Ver ficha WFS oficial na INDE",
            "dossier_action_label": "Ficha WFS oficial na INDE (ICMBio)",
            "mode": "official_records_wfs_json",
            "catalog_url": cat["icmbio_uc"],
        },
        "inpe_prodes": {
            "url": (
                f"https://terrabrasilis.dpi.inpe.br/geoserver/{prodes_ws}/ows"
                f"?service=WFS&version=2.0.0&request=GetFeature&typeNames={prodes_layer}"
                f"&cql_filter=BBOX(geom,{exact_geom},%27EPSG:4326%27)+AND+year%3E%3D2019"
                "&propertyName=fid,uuid,state,main_class,class_name,year,area_km,image_date,satellite,sensor,source"
                "&outputFormat=application/json"
            ),
            "action_label": "Ver ficha WFS oficial no INPE",
            "dossier_action_label": "Ficha WFS oficial no INPE (PRODES)",
            "mode": "official_records_wfs_json",
            "catalog_url": cat["inpe_prodes"],
        },
        "sicar_official": {
            "url": (
                "https://geoserver.car.gov.br/geoserver/sicar/ows"
                f"?service=WFS&version=2.0.0&request=GetFeature&typeNames=sicar:sicar_imoveis_{uf_lower}"
                f"&cql_filter=cod_imovel=%27{cod_enc}%27"
                "&propertyName=cod_imovel,status_imovel,dat_criacao,area,condicao,uf,municipio,cod_municipio_ibge,m_fiscal,tipo_imovel"
                "&outputFormat=application/json"
            ),
            "action_label": "Ver ficha WFS oficial no SICAR",
            "dossier_action_label": "Ficha WFS oficial no SICAR GeoServer",
            "mode": "official_records_wfs_json",
            "catalog_url": SICAR_PUBLIC_PORTAL_URL,
        },
        "mapbiomas_alerta": {
            "url": f"https://plataforma.alerta.mapbiomas.org/car/{cod_enc}",
            "action_label": "Ver imagens de satélite no MapBiomas Alerta",
            "dossier_action_label": "Imagens antes/depois no MapBiomas Alerta",
            "mode": "official_visual_satellite",
            "catalog_url": MAPBIOMAS_ALERTA_CATALOG_URL,
        },
    }
    return links

# Mapeamento de prefixo Parquet (assessment_v2) -> chave canônica compatível com RuleEngine
V2_THEME_SPECS: tuple[tuple[str, str], ...] = (
    ("ibama", "ibama_embargo"),
    ("funai_ti", "funai_ti"),
    ("icmbio_uc", "icmbio_uc"),
    ("quilombola", "quilombola"),
    ("cnfp_b", "cnfp_b"),
    ("prodes_2019", "prodes_2019"),
    ("prodes_2021", "prodes_2021"),
    ("sinaflor_asv", "openasv_sinaflor"),
)
V2_RESTRICTIVE_THEME_SPECS: tuple[tuple[str, str], ...] = (
    ("ibama", "ibama_embargo"),
    ("funai_ti", "funai_ti"),
    ("icmbio_uc", "icmbio_uc"),
    ("quilombola", "quilombola"),
    ("cnfp_b", "cnfp_b"),
    ("prodes_2019", "prodes_2019"),
    ("prodes_2021", "prodes_2021"),
)
V2_VERDICT_COLUMNS: tuple[str, ...] = (
    "cod_imovel",
    "asv_reconciliation_status",
    *(
        col
        for prefix, _ in V2_RESTRICTIVE_THEME_SPECS
        for col in (f"{prefix}_status", f"{prefix}_area_ha", f"{prefix}_pct")
    ),
)
V2_VERDICT_SELECT_SQL = ", ".join(V2_VERDICT_COLUMNS)

SLIVER_AREA_HA_THRESHOLD = 0.5
SLIVER_PCT_THRESHOLD = 1.0
HIGH_CAR_OVERLAP_PCT_THRESHOLD = 25.0
HARD_RESTRICTIVE_THEMES: tuple[str, ...] = (
    "ibama_embargo",
    "funai_ti",
    "icmbio_uc",
    "quilombola",
    "cnfp_b",
)
PRODES_THEMES: tuple[str, ...] = ("prodes_2019", "prodes_2021")
FEDERAL_ASV_REVIEW_STATUSES: frozenset[str] = frozenset({
    "asv_federal_publicada",
    "sobreposicao_parcial_revisao_humana",
})
VERDICT_LABELS: dict[str, str] = {
    "ok": "Regular",
    "warn": "Atenção",
    "danger": "Impedimento",
}


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        parsed = float(value)
        return parsed if math.isfinite(parsed) else default
    except (TypeError, ValueError):
        return default


def is_material_theme_hit(metric: dict[str, Any] | None) -> bool:
    """Retorna True se a interseção for material (não lasca de borda < 0,5 ha e < 1%)."""
    if not isinstance(metric, dict) or metric.get("status") != "intersecao":
        return False
    return (
        _safe_float(metric.get("area_ha")) >= SLIVER_AREA_HA_THRESHOLD
        or _safe_float(metric.get("pct")) >= SLIVER_PCT_THRESHOLD
    )


def is_border_sliver_hit(metric: dict[str, Any] | None) -> bool:
    """Retorna True se a interseção for alerta de borda (< 0,5 ha e < 1%)."""
    if not isinstance(metric, dict) or metric.get("status") != "intersecao":
        return False
    return not is_material_theme_hit(metric)


def compute_unified_verdict(
    row: dict[str, Any],
    v2_assessment: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Regra única de verdade para `verdict_level` ('ok' | 'warn' | 'danger') e `verdict_label`.

    Alinha mapa (`/api/v1/imoveis`), Inspector e Carteira:
    - 'danger' (Impedimento): status CA/SU ou interseção material em IBAMA/TI/UC/Quilombola/CNFP
      ou PRODES material sem ASV federal publicada/parcial.
    - 'warn' (Atenção): status PE, alerta de borda (<0,5 ha e <1%) em base restritiva,
      PRODES com ASV federal/parcial, ou sobreposição CAR x CAR >= 25,0%.
    - 'ok' (Regular): status ativo (AT), zero alertas federais e overlap_pct < 25,0%.
    """
    status_raw = row.get("status_imovel") if row.get("status_imovel") is not None else row.get("ind_status")
    status = str(status_raw or "").strip().upper()
    overlap_pct = _safe_float(row.get("overlap_pct"), 0.0)

    if status in {"CA", "SU"}:
        return {"verdict_level": "danger", "verdict_label": VERDICT_LABELS["danger"]}

    has_v2 = isinstance(v2_assessment, dict) and bool(v2_assessment.get("matched"))
    has_border_alert = False
    has_prodes_with_federal_asv = False

    if has_v2:
        themes = v2_assessment.get("themes") or {}
        asv_status = str(v2_assessment.get("asv_reconciliation_status") or "nao_avaliado").strip()
        has_federal_asv = asv_status in FEDERAL_ASV_REVIEW_STATUSES

        for key in HARD_RESTRICTIVE_THEMES:
            metric = themes.get(key)
            if is_material_theme_hit(metric):
                return {"verdict_level": "danger", "verdict_label": VERDICT_LABELS["danger"]}
            if is_border_sliver_hit(metric):
                has_border_alert = True

        prodes_material = any(is_material_theme_hit(themes.get(k)) for k in PRODES_THEMES)
        prodes_sliver = any(is_border_sliver_hit(themes.get(k)) for k in PRODES_THEMES)

        if prodes_material:
            if not has_federal_asv:
                return {"verdict_level": "danger", "verdict_label": VERDICT_LABELS["danger"]}
            has_prodes_with_federal_asv = True
        elif prodes_sliver:
            has_border_alert = True

    if (
        status == "PE"
        or has_border_alert
        or has_prodes_with_federal_asv
        or overlap_pct >= HIGH_CAR_OVERLAP_PCT_THRESHOLD
    ):
        return {"verdict_level": "warn", "verdict_label": VERDICT_LABELS["warn"]}

    return {"verdict_level": "ok", "verdict_label": VERDICT_LABELS["ok"]}
V2_COLUMNS: tuple[str, ...] = (
    "cod_imovel",
    "uf",
    "area_imovel_eq_ha",
    *(
        col
        for prefix, _ in V2_THEME_SPECS
        for col in (f"{prefix}_status", f"{prefix}_count", f"{prefix}_area_ha", f"{prefix}_pct")
    ),
    "asv_reconciliation_status",
)
V2_SELECT_SQL = ", ".join(V2_COLUMNS)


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


def not_assessed_v2(reason: str = "assessment_v2_nao_configurado") -> dict[str, Any]:
    return {
        "schema_version": 2,
        "matched": False,
        "area_imovel_eq_ha": None,
        "asv_reconciliation_status": "nao_avaliado",
        "themes": {canonical: {**MISSING, "reason": reason} for _, canonical in V2_THEME_SPECS},
        "provenance": None,
    }


def _infer_uf(cod_imovel: str, uf: str | None = None) -> str | None:
    if uf:
        u = str(uf).strip().upper()
        if u in UF_NAMES:
            return u
    c = str(cod_imovel or "").strip().upper()
    if len(c) >= 3 and c[2] == "-" and c[:2] in UF_NAMES:
        return c[:2]
    return None


class AssessmentStoreV2:
    """Leitura sob demanda (Zero-Dict em RAM) do sidecar nacional 27 UFs x 7 camadas federais.

    Consulta `data/assessment_v2/uf=<UF>/data.parquet` diretamente via DuckDBPool (sem carregar
    os 8,45 milhões de registros em dicionário Python), mantendo RAM estável < 1,5 GiB e
    latência de lookup individual ou em lote na casa de milissegundos.
    """

    def __init__(self, bundle: Path, pool: DuckDBPool | None = None) -> None:
        self.bundle = Path(bundle)
        manifest_path = self.bundle / "manifest_v2.json"
        if not manifest_path.is_file():
            raise ValueError(f"Manifesto v2 não encontrado em {manifest_path}")
        if manifest_path.stat().st_size > 4 * 1024 * 1024:
            raise ValueError("manifest_v2.json excede o limite de 4 MiB.")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != 2 or manifest.get("area_crs") != "EPSG:6933":
            raise ValueError("Schema ou CRS não suportado em manifest_v2.json.")

        partitions = partition_paths(self.bundle)
        if not partitions:
            raise ValueError(f"Nenhuma partição uf=*/data.parquet encontrada em {self.bundle}")

        self._manifest = manifest
        self._partitions = partitions
        self._coverage_by_theme: dict[str, str] = dict(manifest.get("coverage_by_theme") or {})
        self._uf_sha256: dict[str, str | None] = {
            uf: (info.get("sha256") if isinstance(info, dict) else None)
            for uf, info in (manifest.get("ufs") or {}).items()
        }
        self._sources_catalog: list[dict[str, Any]] = build_federal_sources_catalog(manifest)
        self._sources_provenance: dict[str, dict[str, Any]] = {
            name: {
                "coverage": src.get("coverage"),
                "official_catalog": src.get("official_catalog"),
                "endpoint": src.get("endpoint"),
                "layer": src.get("layer"),
                "features": src.get("features"),
                "sha256": src.get("sha256"),
                "retrieved_at_utc": src.get("retrieved_at_utc"),
            }
            for name, src in (manifest.get("sources") or {}).items()
            if isinstance(src, dict)
        }
        self._owns_pool = pool is None
        self._pool = pool if pool is not None else DuckDBPool(None, size=2, threads=1)

    @property
    def ufs(self) -> list[str]:
        return sorted(self._partitions)

    def close(self) -> None:
        if self._owns_pool:
            self._pool.close()

    def get_summary(self) -> dict[str, Any]:
        """Retorna resumo nacional auditável direto do `manifest_v2.json`."""
        m = self._manifest
        return {
            "schema_version": m.get("schema_version"),
            "generated_at_utc": m.get("generated_at_utc"),
            "pass": m.get("pass"),
            "area_crs": m.get("area_crs"),
            "ufs_count": m.get("ufs_count", len(self._partitions)),
            "ufs_loaded": sorted(self._partitions),
            "total_imoveis": m.get("total_imoveis"),
            "total_invalid_car_geoms": m.get("total_invalid_car_geoms"),
            "total_elapsed_seconds": m.get("total_elapsed_seconds"),
            "size_summary": deepcopy(m.get("size_summary")),
            "coverage_by_source": deepcopy(m.get("coverage_by_source")),
            "coverage_by_theme": deepcopy(self._coverage_by_theme),
            "national_theme_counts": deepcopy(m.get("national_theme_counts")),
            "national_asv_reconciliation_counts": deepcopy(m.get("national_asv_reconciliation_counts")),
            "sources": deepcopy(self._sources_provenance),
            "sources_catalog": deepcopy(self._sources_catalog),
        }

    def get_sources(self) -> dict[str, Any]:
        """Retorna catálogo auditável das 7 bases federais lido dinamicamente do manifest_v2.json."""
        m = self._manifest
        return {
            "schema_version": m.get("schema_version", 2),
            "manifest_loaded": True,
            "generated_at_utc": m.get("generated_at_utc"),
            "area_crs": m.get("area_crs", "EPSG:6933"),
            "asv_full_coverage_threshold": m.get("asv_full_coverage_threshold", 0.85),
            "sliver_thresholds": {"max_area_ha": 0.5, "max_pct": 1.0},
            "ufs_count": m.get("ufs_count", len(self._partitions)),
            "total_imoveis": m.get("total_imoveis"),
            "methodology_summary": METHODOLOGY_SUMMARY,
            "count": len(self._sources_catalog),
            "sources": deepcopy(self._sources_catalog),
        }

    def _row_to_payload(self, row_tuple: tuple[Any, ...]) -> dict[str, Any]:
        row = dict(zip(V2_COLUMNS, row_tuple))
        uf = str(row["uf"]).upper()
        themes: dict[str, dict[str, Any]] = {}
        for prefix, canonical in V2_THEME_SPECS:
            status = str(row[f"{prefix}_status"])
            coverage = self._coverage_by_theme.get(prefix, "coberto")
            if status == "nao_avaliado" or coverage != "coberto":
                themes[canonical] = {
                    "coverage": coverage,
                    "status": "nao_avaliado",
                    "count": None,
                    "area_ha": None,
                    "pct": None,
                    "reason": "geometria_car_invalida" if coverage == "coberto" else "camada_nao_coberta",
                }
            else:
                themes[canonical] = {
                    "coverage": coverage,
                    "status": status,
                    "count": int(row[f"{prefix}_count"]),
                    "area_ha": round(float(row[f"{prefix}_area_ha"]), 4),
                    "pct": round(float(row[f"{prefix}_pct"]), 4),
                    "reason": None,
                }
        return {
            "schema_version": 2,
            "matched": True,
            "cod_imovel": row["cod_imovel"],
            "uf": uf,
            "area_imovel_eq_ha": round(float(row["area_imovel_eq_ha"]), 4),
            "asv_reconciliation_status": str(row["asv_reconciliation_status"]),
            "themes": themes,
            "provenance": {
                "scope": "nacional_27_ufs",
                "uf": uf,
                "area_crs": self._manifest.get("area_crs", "EPSG:6933"),
                "generated_at_utc": self._manifest.get("generated_at_utc"),
                "ufs_count": self._manifest.get("ufs_count", len(self._partitions)),
                "total_imoveis": self._manifest.get("total_imoveis"),
                "uf_parquet_sha256": self._uf_sha256.get(uf),
                "sources": deepcopy(self._sources_provenance),
            },
        }

    def lookup(self, item_or_cod: dict[str, Any] | str, uf: str | None = None) -> dict[str, Any]:
        if isinstance(item_or_cod, dict):
            cod = str(item_or_cod.get("cod_imovel") or "").strip()
            uf_resolved = _infer_uf(cod, uf or item_or_cod.get("uf"))
        else:
            cod = str(item_or_cod or "").strip()
            uf_resolved = _infer_uf(cod, uf)
        if not cod or not uf_resolved or uf_resolved not in self._partitions:
            return not_assessed_v2("uf_nao_disponivel_no_sidecar_v2")
        path_sql = sql_string(self._partitions[uf_resolved])
        with self._pool.connection() as con:
            rows = con.execute(
                f"SELECT {V2_SELECT_SQL} FROM read_parquet({path_sql}) WHERE cod_imovel = ? LIMIT 1",
                [cod],
            ).fetchall()
        if not rows:
            return not_assessed_v2("sem_linha_no_sidecar_v2")
        return self._row_to_payload(rows[0])

    def lookup_batch(
        self,
        items_or_codes: list[dict[str, Any]] | list[str],
    ) -> dict[str, dict[str, Any]]:
        """Consulta em lote agrupada por UF via `IN (...)` (zero dict global em RAM)."""
        by_uf: dict[str, list[str]] = {}
        ordered_codes: list[str] = []
        seen: set[str] = set()

        for entry in items_or_codes:
            if isinstance(entry, dict):
                cod = str(entry.get("cod_imovel") or "").strip()
                uf_resolved = _infer_uf(cod, entry.get("uf"))
            else:
                cod = str(entry or "").strip()
                uf_resolved = _infer_uf(cod)
            if not cod or cod in seen:
                continue
            seen.add(cod)
            ordered_codes.append(cod)
            if uf_resolved and uf_resolved in self._partitions:
                by_uf.setdefault(uf_resolved, []).append(cod)

        found: dict[str, dict[str, Any]] = {}
        if by_uf:
            with self._pool.connection() as con:
                for uf_code, group in by_uf.items():
                    path_sql = sql_string(self._partitions[uf_code])
                    placeholders = ", ".join(["?"] * len(group))
                    rows = con.execute(
                        f"SELECT {V2_SELECT_SQL} FROM read_parquet({path_sql}) "
                        f"WHERE cod_imovel IN ({placeholders})",
                        group,
                    ).fetchall()
                    for row_tuple in rows:
                        payload = self._row_to_payload(row_tuple)
                        found[payload["cod_imovel"]] = payload

        return {
            cod: found.get(cod, not_assessed_v2("sem_linha_no_sidecar_v2"))
            for cod in ordered_codes
        }

    def lookup_verdict_batch(
        self,
        items_or_codes: list[dict[str, Any]] | list[str],
    ) -> dict[str, dict[str, Any]]:
        """Consulta enxuta em lote para cálculo de `verdict_level` no mapa/tabela (sem provenance)."""
        by_uf: dict[str, list[str]] = {}
        seen: set[str] = set()

        for entry in items_or_codes:
            if isinstance(entry, dict):
                status_raw = entry.get("status_imovel") if entry.get("status_imovel") is not None else entry.get("ind_status")
                if str(status_raw or "").strip().upper() in {"CA", "SU"}:
                    continue
                cod = str(entry.get("cod_imovel") or "").strip()
                uf_resolved = _infer_uf(cod, entry.get("uf"))
            else:
                cod = str(entry or "").strip()
                uf_resolved = _infer_uf(cod)
            if not cod or cod in seen:
                continue
            seen.add(cod)
            if uf_resolved and uf_resolved in self._partitions:
                by_uf.setdefault(uf_resolved, []).append(cod)

        found: dict[str, dict[str, Any]] = {}
        if not by_uf:
            return found

        with self._pool.connection() as con:
            for uf_code, group in by_uf.items():
                path_sql = sql_string(self._partitions[uf_code])
                placeholders = ", ".join(["?"] * len(group))
                rows = con.execute(
                    f"SELECT {V2_VERDICT_SELECT_SQL} FROM read_parquet({path_sql}) "
                    f"WHERE cod_imovel IN ({placeholders})",
                    group,
                ).fetchall()
                for row_tuple in rows:
                    cod = str(row_tuple[0])
                    asv_status = str(row_tuple[1] or "nao_avaliado")
                    themes: dict[str, dict[str, Any]] = {}
                    idx = 2
                    for prefix, canonical in V2_RESTRICTIVE_THEME_SPECS:
                        st = str(row_tuple[idx])
                        area_ha = row_tuple[idx + 1]
                        pct = row_tuple[idx + 2]
                        idx += 3
                        if st == "intersecao" and self._coverage_by_theme.get(prefix, "coberto") == "coberto":
                            themes[canonical] = {
                                "status": "intersecao",
                                "area_ha": _safe_float(area_ha, 0.0),
                                "pct": _safe_float(pct, 0.0),
                            }
                        else:
                            themes[canonical] = {"status": st, "area_ha": 0.0, "pct": 0.0}
                    found[cod] = {
                        "matched": True,
                        "asv_reconciliation_status": asv_status,
                        "themes": themes,
                    }
        return found
