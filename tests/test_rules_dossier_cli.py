"""Testes abrangentes para Frente 3 do CAR-ZeroLoad C1 v2:
- Motor declarativo Rule-as-Code (5 YAMLs + SHA-256 + casos de borda dos 3 juízes)
- Exportador e Validador Estrito EUDR TRACES NT (RFC 7946 / EPSG:4326 / chunking <= 25 MB)
- Gerador de Dossiê Auditável 1-Clique (JSON + HTML self-contained + SHA-256)
- CLI Zero-Data-Egress com prova forense de isolamento de rede via HTTP 206 Range GETs.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from pyproj import Transformer
from shapely import to_wkb
from shapely.geometry import Point, Polygon

from sicar_datahub.cli.zeroload_local import main as cli_main
from sicar_datahub.cli.zeroload_local import run_zeroload_local
from sicar_datahub.engine.dossier import build_dossier, verify_dossier_sha256
from sicar_datahub.engine.geoparquet import attach_geo_metadata
from sicar_datahub.engine.rules_engine import DEFAULT_RULES_DIR, REQUIRED_RULE_FILES, RuleEngine
from sicar_datahub.engine.traces_nt import (
    build_traces_nt_feature,
    chunk_traces_nt_features,
    serialize_traces_nt_geojson,
    validate_traces_nt_feature,
    validate_traces_nt_geojson,
)


def _clean_themes() -> dict[str, dict[str, Any]]:
    return {
        layer: {
            "coverage": "coberto",
            "status": "sem_intersecao",
            "count": 0,
            "area_ha": 0.0,
            "pct": 0.0,
            "reason": None,
        }
        for layer in (
            "funai_ti",
            "icmbio_uc",
            "quilombola",
            "cnfp_b",
            "ibama_embargo",
            "prodes_2019",
            "prodes_2021",
            "openasv_sinaflor",
        )
    }


def _sample_polygon(lon0: float = -55.123456, lat0: float = -12.654321, size: float = 0.01) -> Polygon:
    return Polygon([
        (lon0, lat0),
        (lon0 + size, lat0),
        (lon0 + size, lat0 + size),
        (lon0, lat0 + size),
        (lon0, lat0),
    ])


def _sample_property(**overrides: Any) -> dict[str, Any]:
    poly = _sample_polygon()
    base = {
        "cod_imovel": "MT-5107909-00000000000000000000000000000001",
        "geoid": "GEOID-BR-MT-0000000000000001",
        "uf": "MT",
        "municipio": "Sinop",
        "status_imovel": "AT",
        "condicao": "Analisado sem pendências",
        "tipo_imovel": "IRU",
        "area": 85.5,
        "m_fiscal": 2.5,
        "data_atualizacao": "2026-08-10T12:00:00Z",
        "centroid_lon": -55.118456,
        "centroid_lat": -12.649321,
        "xmin": -55.123456,
        "ymin": -12.654321,
        "xmax": -55.113456,
        "ymax": -12.644321,
        "geometry": to_wkb(poly),
    }
    base.update(overrides)
    return base


# =============================================================================
# 1. Regras Declarativas YAML + SHA-256 + Casos de Borda dos 3 Juízes
# =============================================================================


def test_rules_yaml_metadata_sha256_and_do_no_harm():
    engine = RuleEngine(DEFAULT_RULES_DIR)
    assert len(engine.packs) == len(REQUIRED_RULE_FILES) == 5
    assert len(engine.ruleset_sha256) == 64

    for filename in REQUIRED_RULE_FILES:
        path = DEFAULT_RULES_DIR / filename
        raw = path.read_text(encoding="utf-8")
        # Política Do No Harm: zero rótulo acusatório "ASV-washing" em qualquer YAML!
        assert "asv-washing" not in raw.lower()
        assert "asv_washing" not in raw.lower()
        expected_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        matched_packs = [p for p in engine.packs.values() if p.filename == filename]
        assert len(matched_packs) == 1
        pack = matched_packs[0]
        assert pack.sha256 == expected_sha
        assert re.fullmatch(r"\d+\.\d+\.\d+", pack.version)
        assert pack.disclaimer and pack.legal_basis and pack.cutoff_date


def test_cmn_5193_material_vs_border_sliver_embargo_transition_and_mte():
    engine = RuleEngine()

    # Caso A: Sliver de borda (< 0,5 ha E < 1,0%) -> alerta_borda_revisao (NÃO bloqueio cego!)
    themes_sliver = _clean_themes()
    themes_sliver["funai_ti"] = {
        "coverage": "coberto",
        "status": "intersecao",
        "count": 1,
        "area_ha": 0.49,
        "pct": 0.99,
        "reason": None,
    }
    ev_sliver = engine.evaluate_property(_sample_property(), {"themes": themes_sliver})
    c5193 = ev_sliver["semaphore_4_normas"]["cmn_5193_2024"]
    assert c5193["status"] == "alerta_borda_revisao"
    assert c5193["semaphore"] == "amarelo"
    assert c5193["material_impediments"] == []
    assert c5193["border_alerts"] == ["funai_ti"]
    assert c5193["mte_lista_suja_status"] == "nao_verificado_sem_cpf"
    assert "Lista Suja" in c5193["mte_lista_suja_disclaimer"]
    assert c5193["embargo_transition"]["applicable"] is False

    # Caso B: Fronteira exata 0,5 ha OU 1,0% -> impedimento_material
    for area_ha, pct in [(0.5, 0.2), (0.2, 1.0), (15.0, 4.5)]:
        themes_mat = _clean_themes()
        themes_mat["cnfp_b"] = {
            "coverage": "coberto",
            "status": "intersecao",
            "count": 1,
            "area_ha": area_ha,
            "pct": pct,
            "reason": None,
        }
        ev_mat = engine.evaluate_property(_sample_property(), {"themes": themes_mat})
        assert ev_mat["semaphore_4_normas"]["cmn_5193_2024"]["status"] == "impedimento_material"
        assert "cnfp_b" in ev_mat["semaphore_4_normas"]["cmn_5193_2024"]["material_impediments"]

    # Caso C: Embargo IBAMA ativa nota de transição até meados/2027 (crédito de recuperação / PRA)
    themes_emb = _clean_themes()
    themes_emb["ibama_embargo"] = {
        "coverage": "coberto",
        "status": "intersecao",
        "count": 1,
        "area_ha": 12.0,
        "pct": 8.0,
        "reason": None,
    }
    ev_emb = engine.evaluate_property(_sample_property(), {"themes": themes_emb})
    emb_info = ev_emb["semaphore_4_normas"]["cmn_5193_2024"]["embargo_transition"]
    assert emb_info["applicable"] is True
    assert emb_info["transition_until"] == "2027-06-30"
    assert "recuperação" in emb_info["note"].lower() and "pra" in emb_info["note"].lower()

    # Caso D: Status != AT -> impedimento material
    ev_ca = engine.evaluate_property(_sample_property(status_imovel="CA"), {"themes": _clean_themes()})
    assert ev_ca["semaphore_4_normas"]["cmn_5193_2024"]["cadastral_status_ok"] is False
    assert "status_cadastral_nao_ativo" in ev_ca["semaphore_4_normas"]["cmn_5193_2024"]["material_impediments"]

    # Caso E: MTE local limpo vs impedimento local vs inválido
    ev_mte_ok = engine.evaluate_property(
        _sample_property(), {"themes": _clean_themes()}, mte_status="verificado_local_limpo"
    )
    assert ev_mte_ok["semaphore_4_normas"]["cmn_5193_2024"]["semaphore"] == "verde"
    assert ev_mte_ok["semaphore_4_normas"]["cmn_5193_2024"]["mte_lista_suja_status"] == "verificado_local_limpo"

    ev_mte_hit = engine.evaluate_property(
        _sample_property(), {"themes": _clean_themes()}, mte_status="impedimento_mte_local"
    )
    assert ev_mte_hit["semaphore_4_normas"]["cmn_5193_2024"]["semaphore"] == "vermelho"
    assert "mte_lista_suja" in ev_mte_hit["semaphore_4_normas"]["cmn_5193_2024"]["material_impediments"]

    with pytest.raises(ValueError, match="mte_status inválido"):
        engine.evaluate_property(_sample_property(), mte_status="invalido")


def test_cmn_5267_continuous_monitoring_threshold_300_ha():
    engine = RuleEngine()

    # Exact 300.0 ha -> NOT triggered
    ev_300 = engine.evaluate_property(_sample_property(area=300.0), {"themes": _clean_themes()})
    c5267_300 = ev_300["semaphore_4_normas"]["cmn_5267_2025_hooks"]
    assert c5267_300["continuous_monitoring_required"] is False
    assert c5267_300["monitoring_manifest"] is None

    # > 300.0 ha -> triggered + manifest generated
    ev_301 = engine.evaluate_property(_sample_property(area=300.01), {"themes": _clean_themes()})
    c5267_301 = ev_301["semaphore_4_normas"]["cmn_5267_2025_hooks"]
    assert c5267_301["continuous_monitoring_required"] is True
    manifest = c5267_301["monitoring_manifest"]
    assert manifest is not None
    assert manifest["geoid"] == "GEOID-BR-MT-0000000000000001"
    assert len(manifest["bbox"]) == 4
    assert manifest["stac_collection"] == "sentinel-2-l2a"
    assert "deter" in manifest["deter_endpoint"].lower()
    assert manifest["webhook_contract_version"] == "1.0"
    assert manifest["effective_date"] == "2026-03-01"


def test_cmn_5303_schedule_bands_and_three_neutral_openasv_states():
    engine = RuleEngine()
    demoday = "2027-06-10"

    # Faixas de escalonamento por m_fiscal
    bands = [
        (20.0, "maior_15_mf", "2027-01-04", True),
        (15.0, "entre_4_e_15_mf", "2027-07-01", False),
        (4.01, "entre_4_e_15_mf", "2027-07-01", False),
        (4.0, "ate_4_mf", "2028-01-03", False),
    ]
    for mf, tier, eff_date, in_force in bands:
        ev = engine.evaluate_property(
            _sample_property(m_fiscal=mf), {"themes": _clean_themes()}, reference_date=demoday
        )
        c5303 = ev["semaphore_4_normas"]["cmn_5303_2026"]
        assert c5303["enforcement_tier"] == tier
        assert c5303["enforcement_date"] == eff_date
        assert c5303["in_force_at_reference_date"] is in_force
        if tier == "entre_4_e_15_mf":
            # D-21 no Demoday de 10/06/2027!
            assert c5303["days_until_enforcement"] == 21

    # 3 estados neutros da Camada 7 OpenASV-SINAFLOR sob alerta PRODES 2019 material
    cases = [
        ({"coverage": "coberto", "status": "intersecao", "count": 1, "area_ha": 10.0, "pct": 12.0}, "asv_localizada", "revisao_documental_asv_localizada"),
        ({"coverage": "coberto", "status": "sem_intersecao", "count": 0, "area_ha": 0.0, "pct": 0.0}, "asv_nao_localizada_revisao_documental", "impedimento_escalonado_prodes"),
        ({"coverage": "nao_coberto", "status": "nao_avaliado", "count": None, "area_ha": None, "pct": None}, "asv_camada_nao_coberta", "impedimento_escalonado_prodes"),
    ]
    for asv_metrics, expected_asv, expected_status in cases:
        themes = _clean_themes()
        themes["prodes_2019"] = {
            "coverage": "coberto",
            "status": "intersecao",
            "count": 1,
            "area_ha": 10.0,
            "pct": 12.0,
            "reason": None,
        }
        themes["openasv_sinaflor"] = asv_metrics
        ev = engine.evaluate_property(
            _sample_property(m_fiscal=8.0), {"themes": themes}, reference_date=demoday
        )
        c5303 = ev["semaphore_4_normas"]["cmn_5303_2026"]
        assert c5303["openasv_status"] == expected_asv
        assert c5303["status"] == expected_status
        serialized = json.dumps(c5303, ensure_ascii=False).lower()
        assert "asv-washing" not in serialized and "asv_washing" not in serialized
        instruments_text = " ".join(c5303["accepted_unlock_instruments"]).lower()
        assert "termo de compromisso ambiental" in instruments_text
        assert "pra" in instruments_text
        assert "prad" in instruments_text
        assert "sensoriamento remoto" in instruments_text


def test_eudr_cutoff_2020_calendar_and_bonus_verde_af_calibration():
    engine = RuleEngine()
    demoday = "2027-06-10"

    # EUDR limpo + Bônus Verde elegível (IRU, <= 4 MF, AT, coberto, sem impedimento)
    ev_clean = engine.evaluate_property(
        _sample_property(tipo_imovel="IRU", m_fiscal=3.2, area=40.0, status_imovel="AT"),
        {"themes": _clean_themes()},
        reference_date=demoday,
    )
    eudr = ev_clean["semaphore_4_normas"]["eudr_2025_2650"]
    assert eudr["cutoff_date"] == "2020-12-31"
    assert eudr["status"] == "apto_triagem_eudr"
    assert eudr["calendar"]["medium_large_operators_date"] == "2026-12-30"
    assert eudr["calendar"]["micro_small_operators_date"] == "2027-06-30"
    assert eudr["calendar"]["days_until_micro_small"] == 20  # D-20 no Demoday!
    assert eudr["traces_nt_geometry_requirement"]["requires_polygon"] is True

    bonus = ev_clean["semaphore_4_normas"]["bonus_verde_af"]
    assert bonus["eligible"] is True
    assert bonus["classification_tier"] == "triagem_nivel_1_elegibilidade_verde"
    assert bonus["replaces_state_app_rl_analysis"] is False
    assert "5 m" in bonus["explicit_non_substitution_notice"]
    assert "Agro Brasil + Sustentável" in bonus["explicit_non_substitution_notice"]
    assert any("0,5 p.p." in p["benefit"] for p in bonus["programs_signposted"])

    # EUDR com PRODES pós-2020 -> impedimento
    themes_eudr_hit = _clean_themes()
    themes_eudr_hit["prodes_2021"] = {
        "coverage": "coberto",
        "status": "intersecao",
        "count": 1,
        "area_ha": 5.2,
        "pct": 13.0,
        "reason": None,
    }
    ev_eudr_hit = engine.evaluate_property(
        _sample_property(area=3.5, m_fiscal=0.5),
        {"themes": themes_eudr_hit},
        reference_date=demoday,
    )
    assert ev_eudr_hit["semaphore_4_normas"]["eudr_2025_2650"]["status"] == "impedimento_desmatamento_pos_2020"
    assert ev_eudr_hit["semaphore_4_normas"]["eudr_2025_2650"]["traces_nt_geometry_requirement"]["requires_polygon"] is False

    # Bônus Verde deve ser NEGADO em cada condição de contorno
    for bad_props in (
        {"tipo_imovel": "AST"},
        {"m_fiscal": 4.01},
        {"m_fiscal": 0.0},
        {"status_imovel": "PE"},
    ):
        ev_bad = engine.evaluate_property(_sample_property(**bad_props), {"themes": _clean_themes()})
        assert ev_bad["semaphore_4_normas"]["bonus_verde_af"]["eligible"] is False

    # Sem cobertura (`nao_coberto`) -> Bônus Verde NEGADO (nunca dar selo sem cobertura!)
    themes_uncov = _clean_themes()
    themes_uncov["prodes_2019"] = {
        "coverage": "nao_coberto",
        "status": "nao_avaliado",
        "count": None,
        "area_ha": None,
        "pct": None,
        "reason": "fora_recorte",
    }
    ev_uncov = engine.evaluate_property(_sample_property(m_fiscal=2.0), {"themes": themes_uncov})
    assert ev_uncov["semaphore_4_normas"]["bonus_verde_af"]["eligible"] is False


# =============================================================================
# 2. Exportador e Validador Estrito EUDR TRACES NT
# =============================================================================


def test_traces_nt_reprojection_decimals_point_vs_polygon_and_topology():
    # Reprojeção a partir de EPSG:6933 (métrico) para EPSG:4326
    to_6933 = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True)
    poly_4326 = _sample_polygon(-51.2, 0.0, 0.05)  # coordenadas exatas com 1 casa decimal
    poly_6933 = Polygon([to_6933.transform(x, y) for x, y in poly_4326.exterior.coords])

    feat = build_traces_nt_feature(
        poly_6933,
        area_ha=50.0,
        cod_imovel="AP-TEST-1",
        producer_country="CO",  # DPG internacional configurável
        source_crs="EPSG:6933",
    )
    assert isinstance(feat["properties"]["Area"], float)
    assert feat["properties"]["ProducerCountry"] == "CO"
    assert feat["geometry"]["type"] == "Polygon"
    assert validate_traces_nt_feature(feat).valid

    fc_bytes = serialize_traces_nt_geojson({"type": "FeatureCollection", "features": [feat]})
    assert validate_traces_nt_geojson(fc_bytes).valid
    # Mesmo para coordenadas exatas (-51.2, 0.0), a serialização TRACES NT emite >= 6 casas decimais!
    fc_text = fc_bytes.decode("utf-8")
    assert re.search(r"-51\.\d{6,}", fc_text)

    # Raw GeoJSON com < 6 casas decimais deve ser REJEITADO pelo validador estrito
    low_prec_raw = json.dumps({
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[-51.2, 0.0], [-51.1, 0.0], [-51.1, 0.1], [-51.2, 0.1], [-51.2, 0.0]]],
            },
            "properties": {"Area": 50.0, "ProducerCountry": "BR"},
        }],
    })
    low_prec_res = validate_traces_nt_geojson(low_prec_raw)
    assert not low_prec_res.valid
    assert any("6 casas decimais" in e for e in low_prec_res.errors)

    # Corte de 4 ha: Point permitido <= 4.0 ha, proibido > 4.0 ha
    pt_ok = build_traces_nt_feature(Point(-51.123456, -10.654321), area_ha=4.0, cod_imovel="SMALL-4HA")
    assert pt_ok["geometry"]["type"] == "Point"
    assert validate_traces_nt_feature(pt_ok).valid

    with pytest.raises(ValueError, match="Polygon/MultiPolygon"):
        build_traces_nt_feature(Point(-51.123456, -10.654321), area_ha=4.01, cod_imovel="TOO-BIG-POINT")

    # Validador rejeita Point com Area > 4.0, Area string, anel aberto, orientação horária e auto-interseção
    bad_point = {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [-51.123456, -10.654321]},
        "properties": {"Area": 4.5, "ProducerCountry": "BR"},
    }
    assert not validate_traces_nt_feature(bad_point).valid

    bad_area_str = {
        "type": "Feature",
        "geometry": feat["geometry"],
        "properties": {"Area": "50.0", "ProducerCountry": "BR"},
    }
    res_str = validate_traces_nt_feature(bad_area_str)
    assert not res_str.valid and any("numérica" in e for e in res_str.errors)

    unclosed = {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-51.2, 0.0], [-51.1, 0.0], [-51.1, 0.1], [-51.2, 0.1]]],
        },
        "properties": {"Area": 10.0, "ProducerCountry": "BR"},
    }
    assert any("fechado" in e for e in validate_traces_nt_feature(unclosed).errors)

    cw_exterior = {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-51.2, 0.0], [-51.2, 0.1], [-51.1, 0.1], [-51.1, 0.0], [-51.2, 0.0]]],
        },
        "properties": {"Area": 10.0, "ProducerCountry": "BR"},
    }
    assert any("anti-horário" in e for e in validate_traces_nt_feature(cw_exterior).errors)

    # Auto-interseção (bowtie): validador rejeita, builder com repair=True corrige!
    bowtie_ring = [[-51.2, 0.0], [-51.1, 0.1], [-51.1, 0.0], [-51.2, 0.1], [-51.2, 0.0]]
    bowtie_feat = {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [bowtie_ring]},
        "properties": {"Area": 12.0, "ProducerCountry": "BR"},
    }
    assert not validate_traces_nt_feature(bowtie_feat).valid

    repaired = build_traces_nt_feature(Polygon(bowtie_ring), area_ha=12.0, repair=True)
    assert validate_traces_nt_feature(repaired).valid

    # Polígono com furo interior: builder orienta exterior CCW + furo CW; validador rejeita furo CCW
    outer = [(-51.2, 0.0), (-51.2, 0.2), (-51.0, 0.2), (-51.0, 0.0), (-51.2, 0.0)]  # CW (invertido)
    hole = [(-51.15, 0.05), (-51.05, 0.05), (-51.05, 0.15), (-51.15, 0.15), (-51.15, 0.05)]  # CCW (invertido)
    poly_with_hole = Polygon(outer, [hole])
    feat_hole = build_traces_nt_feature(poly_with_hole, area_ha=120.0, cod_imovel="HOLE-1")
    assert validate_traces_nt_feature(feat_hole).valid

    bad_ccw_hole = {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [[-51.2, 0.0], [-51.0, 0.0], [-51.0, 0.2], [-51.2, 0.2], [-51.2, 0.0]],
                [[-51.15, 0.05], [-51.05, 0.05], [-51.05, 0.15], [-51.15, 0.15], [-51.15, 0.05]],
            ],
        },
        "properties": {"Area": 120.0, "ProducerCountry": "BR"},
    }
    assert any("horário" in e for e in validate_traces_nt_feature(bad_ccw_hole).errors)

    # MultiPolygon suportado e validado
    mp_feat = build_traces_nt_feature(
        Polygon([(-51.2, 0.0), (-51.1, 0.0), (-51.1, 0.1), (-51.2, 0.1), (-51.2, 0.0)]).union(
            Polygon([(-51.0, 0.0), (-50.9, 0.0), (-50.9, 0.1), (-51.0, 0.1), (-51.0, 0.0)])
        ),
        area_ha=45.0,
        cod_imovel="MP-1",
    )
    assert mp_feat["geometry"]["type"] == "MultiPolygon"
    assert validate_traces_nt_feature(mp_feat).valid


def test_traces_nt_automatic_chunking_under_max_bytes():
    features = [
        build_traces_nt_feature(
            _sample_polygon(-55.0 - i * 0.02, -12.0, 0.01),
            area_ha=25.0 + i,
            cod_imovel=f"MT-CHUNK-{i:03d}",
        )
        for i in range(10)
    ]
    max_bytes = 950
    chunks = chunk_traces_nt_features(features, max_bytes=max_bytes)
    assert len(chunks) >= 3
    total_feats = 0
    for idx, ch in enumerate(chunks, start=1):
        assert ch["part_number"] == idx
        assert ch["total_parts"] == len(chunks)
        assert ch["byte_size"] <= max_bytes
        assert len(ch["geojson_bytes"]) == ch["byte_size"]
        assert validate_traces_nt_geojson(ch["geojson_bytes"], max_bytes=max_bytes).valid
        total_feats += ch["feature_count"]
    assert total_feats == len(features)


# =============================================================================
# 3. Gerador de Dossiê Auditável 1-Clique
# =============================================================================


def test_dossier_generation_integrity_and_self_contained_html():
    item_large = _sample_property(
        cod_imovel="MT-5107909-LARGE350",
        geoid="GEOID-BR-MT-0000000000000350",
        area=350.0,
        m_fiscal=10.0,
        municipio='Sinop <script>alert("xss")</script>',
    )
    themes = _clean_themes()
    themes["ibama_embargo"] = {
        "coverage": "coberto",
        "status": "intersecao",
        "count": 1,
        "area_ha": 12.4,
        "pct": 3.54,
        "reason": None,
    }
    bundle = build_dossier(
        item_large,
        assessments_by_code={item_large["cod_imovel"]: {"themes": themes}},
        snapshot_sha256="a" * 64,
        reference_date="2027-06-10",
    )

    djson = bundle["dossier_json"]
    dhtml = bundle["dossier_html"]
    chunks = bundle["traces_nt_chunks"]

    assert verify_dossier_sha256(djson) is True
    tampered = json.loads(json.dumps(djson))
    tampered["summary"]["total_properties"] = 999
    assert verify_dossier_sha256(tampered) is False

    assert djson["provenance"]["snapshot_sha256"] == "a" * 64
    assert len(djson["provenance"]["rules"]) == 5
    assert djson["items"][0]["continuous_monitoring_manifest"]["stac_collection"] == "sentinel-2-l2a"
    assert len(chunks) == 1 and validate_traces_nt_geojson(chunks[0]["geojson_bytes"]).valid

    # HTML self-contained, paleta editorial, escape XSS e disclaimers obrigatórios
    assert "#F6F8F5" in dhtml and "#0D1B16" in dhtml and "#166534" in dhtml and "#B91C1C" in dhtml
    assert '<script>alert("xss")</script>' not in dhtml
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in dhtml
    assert djson["dossier_sha256"] in dhtml
    assert "Lista Suja" in dhtml
    assert "triagem_nivel_1_elegibilidade_verde" in dhtml

    # Imóvel <= 4 ha sem polígono faz fallback válido para Point no TRACES NT; > 4 ha sem polígono sinaliza revisão
    small_no_poly = _sample_property(cod_imovel="MT-SMALL-PT", area=3.8, m_fiscal=0.4, geometry=None)
    large_no_poly = _sample_property(cod_imovel="MT-LARGE-NOGEOM", area=50.0, m_fiscal=2.0, geometry=None)
    b2 = build_dossier([small_no_poly, large_no_poly], reference_date="2027-06-10")
    assert b2["dossier_json"]["items"][0]["traces_nt_status"]["ready"] is True
    assert b2["dossier_json"]["items"][0]["traces_nt_status"]["geometry_type"] == "Point"
    assert b2["dossier_json"]["items"][1]["traces_nt_status"]["ready"] is False
    assert b2["dossier_json"]["summary"]["traces_nt_features_exported"] == 1


# =============================================================================
# 4. CLI Zero-Data-Egress + Prova Forense de Isolamento de Rede (HTTP 206 Range)
# =============================================================================


@contextmanager
def _monitored_range_http_server(root_dir: Path):
    """Servidor HTTP local com suporte real a Range (206) e log forense completo de requisições."""
    requests_log: list[dict[str, Any]] = []

    class RangeHandler(BaseHTTPRequestHandler):
        def _log_request(self, body: bytes = b"") -> None:
            requests_log.append({
                "method": self.command,
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body.decode("utf-8", errors="replace"),
            })

        def _serve(self, send_body: bool) -> None:
            self._log_request()
            rel = self.path.split("?", 1)[0].lstrip("/")
            target = (root_dir / rel).resolve()
            if not str(target).startswith(str(root_dir.resolve())) or not target.is_file():
                self.send_response(404)
                self.end_headers()
                return

            data = target.read_bytes()
            total = len(data)
            etag = f'"{hashlib.md5(data).hexdigest()}"'
            range_hdr = self.headers.get("Range")

            if range_hdr and range_hdr.startswith("bytes="):
                spec = range_hdr.removeprefix("bytes=").split(",")[0].strip()
                start_s, end_s = spec.split("-", 1)
                if start_s == "":
                    length = int(end_s)
                    start = max(0, total - length)
                    end = total - 1
                else:
                    start = int(start_s)
                    end = int(end_s) if end_s else total - 1
                end = min(end, total - 1)
                chunk = data[start : end + 1]
                self.send_response(206)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
                self.send_header("Content-Length", str(len(chunk)))
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("ETag", etag)
                self.end_headers()
                if send_body:
                    self.wfile.write(chunk)
                return

            self.send_response(200)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(total))
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("ETag", etag)
            self.end_headers()
            if send_body:
                self.wfile.write(data)

        def do_GET(self):
            self._serve(send_body=True)

        def do_HEAD(self):
            self._serve(send_body=False)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length) if length > 0 else b""
            self._log_request(body)
            self.send_response(405)
            self.end_headers()

        do_PUT = do_POST
        do_DELETE = do_POST

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), RangeHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests_log
        finally:
            server.shutdown()
            worker.join()


def _write_synthetic_snapshot(root: Path) -> tuple[str, str]:
    mt_code = "MT-5107909-SECRETPORTFOLIOMT00000000001"
    ap_code = "AP-1600303-SECRETPORTFOLIOAP00000000002"
    sp_code = "SP-3550308-UNREQUESTEDSP000000000000003"

    mt_rows = [
        _sample_property(
            cod_imovel=mt_code,
            geoid="GEOID-BR-MT-0000000000000101",
            uf="MT",
            municipio="Sinop",
            area=420.0,
            m_fiscal=8.0,
            geometry=to_wkb(_sample_polygon(-55.50, -11.85, 0.02)),
        ),
        _sample_property(
            cod_imovel="MT-5107909-DISTRATOR0000000000000000009",
            geoid="GEOID-BR-MT-0000000000000109",
            uf="MT",
            area=50.0,
            m_fiscal=1.0,
        ),
    ]
    ap_rows = [
        _sample_property(
            cod_imovel=ap_code,
            geoid="GEOID-BR-AP-0000000000000202",
            uf="AP",
            municipio="Macapa",
            area=35.0,
            m_fiscal=2.0,
            xmin=-51.2,
            ymin=0.0,
            xmax=-51.18,
            ymax=0.02,
            centroid_lon=-51.19,
            centroid_lat=0.01,
            geometry=to_wkb(_sample_polygon(-51.20, 0.00, 0.02)),
        )
    ]
    sp_rows = [
        _sample_property(
            cod_imovel=sp_code,
            geoid="GEOID-BR-SP-0000000000000303",
            uf="SP",
            municipio="Campinas",
            area=60.0,
            m_fiscal=3.0,
        )
    ]

    for uf, rows in (("MT", mt_rows), ("AP", ap_rows), ("SP", sp_rows)):
        p = root / "enriched" / f"uf={uf}" / "data.parquet"
        p.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(attach_geo_metadata(pa.Table.from_pylist(rows)), p, compression="zstd")

    # Assessment v2 sintético (colunas planas por camada)
    assess_rows = []
    for code, prodes19_hit in ((mt_code, True), (ap_code, False)):
        row: dict[str, Any] = {"cod_imovel": code}
        for lyr in (
            "funai_ti",
            "icmbio_uc",
            "quilombola",
            "cnfp_b",
            "ibama_embargo",
            "prodes_2019",
            "prodes_2021",
            "openasv_sinaflor",
        ):
            is_hit = prodes19_hit and lyr == "prodes_2019"
            row[f"{lyr}_coverage"] = "coberto"
            row[f"{lyr}_status"] = "intersecao" if is_hit else "sem_intersecao"
            row[f"{lyr}_count"] = 1 if is_hit else 0
            row[f"{lyr}_area_ha"] = 14.5 if is_hit else 0.0
            row[f"{lyr}_pct"] = 3.45 if is_hit else 0.0
            row[f"{lyr}_reason"] = None
        assess_rows.append(row)
    pq.write_table(pa.Table.from_pylist(assess_rows), root / "assessment.parquet", compression="zstd")
    return mt_code, ap_code


def test_cli_zero_data_egress_http_range_network_isolation(tmp_path):
    snapshot_dir = tmp_path / "public_bucket"
    mt_code, ap_code = _write_synthetic_snapshot(snapshot_dir)

    secret_cpf_clean = "111.222.333-44"
    secret_cpf_mte_hit = "999.888.777-66"

    carteira_csv = tmp_path / "carteira.csv"
    carteira_csv.write_text(
        f"cod_imovel,cpf_cnpj\n{mt_code},{secret_cpf_mte_hit}\n{ap_code},{secret_cpf_clean}\n",
        encoding="utf-8",
    )

    mte_csv = tmp_path / "lista_suja_mte.csv"
    mte_csv.write_text(
        f"cpf_cnpj;empregador;ano\n{secret_cpf_mte_hit};Fazenda Teste Ltda;2026\n",
        encoding="utf-8",
    )

    out_dir = tmp_path / "out_http"
    with _monitored_range_http_server(snapshot_dir) as (base_url, req_log):
        exit_code = cli_main([
            "--input", str(carteira_csv),
            "--output-dir", str(out_dir),
            "--source", base_url,
            "--assessment-source", f"{base_url}/assessment.parquet",
            "--mte-csv", str(mte_csv),
            "--reference-date", "2027-06-10",
        ])
        assert exit_code == 0

    # --- PROVA FORENSE DE ZERO DATA EGRESS ---
    assert len(req_log) > 0
    # Apenas HEAD e GET (zero POST/PUT/DELETE!)
    assert all(r["method"] in {"HEAD", "GET"} for r in req_log), req_log
    # Confirma uso real de HTTP Range GETs sobre os Parquets públicos!
    range_gets = [r for r in req_log if r["method"] == "GET" and "range" in r["headers"]]
    assert len(range_gets) > 0, req_log
    assert all(r["headers"]["range"].startswith("bytes=") for r in range_gets)

    # ZERO vazamento de qualquer cod_imovel, CPF (formatado ou só dígitos) ou nome do arquivo!
    sensitive_tokens = [
        mt_code,
        ap_code,
        "SECRETPORTFOLIO",
        secret_cpf_clean,
        "11122233344",
        secret_cpf_mte_hit,
        "99988877766",
        "carteira.csv",
        "lista_suja_mte",
    ]
    for req in req_log:
        wire_blob = json.dumps(req, ensure_ascii=False)
        for token in sensitive_tokens:
            assert token not in wire_blob, f"Vazamento detectado na rede: {token} em {req}"
        # Partição não solicitada (uf=SP) jamais deve ser tocada!
        assert "uf=SP" not in req["path"]

    # --- VERIFICAÇÃO DOS ARTEFATOS GERADOS LOCALMENTE ---
    receipt = json.loads((out_dir / "privacy_receipt.json").read_text(encoding="utf-8"))
    assert receipt["execution_mode"] == "zero_data_egress_local"
    assert receipt["portfolio_bytes_uploaded"] == 0
    assert receipt["cpf_fields_transmitted"] == 0
    assert receipt["portfolio_codes_transmitted"] == 0
    assert receipt["raw_cpf_persisted_in_outputs"] is False
    assert receipt["source_mode"] == "remote_http_range_readonly"
    assert receipt["ufs_queried"] == ["AP", "MT"]
    assert receipt["portfolio_records_matched"] == 2
    assert receipt["mte_local_check_performed"] is True
    assert receipt["mte_records_checked_locally"] == 2
    assert receipt["mte_hits_local"] == 1

    dossier = json.loads((out_dir / "dossier.json").read_text(encoding="utf-8"))
    assert verify_dossier_sha256(dossier) is True
    by_code = {item["property"]["cod_imovel"]: item for item in dossier["items"]}
    # MT: hit MTE local + PRODES 2019 + > 300 ha monitoramento contínuo
    assert by_code[mt_code]["semaphore_4_normas"]["cmn_5193_2024"]["mte_lista_suja_status"] == "impedimento_mte_local"
    assert by_code[mt_code]["semaphore_4_normas"]["cmn_5267_2025_hooks"]["continuous_monitoring_required"] is True
    assert by_code[mt_code]["semaphore_4_normas"]["cmn_5303_2026"]["enforcement_date"] == "2027-07-01"
    # AP: limpo local MTE + <= 4 MF + Bônus Verde Nível 1 elegível!
    assert by_code[ap_code]["semaphore_4_normas"]["cmn_5193_2024"]["mte_lista_suja_status"] == "verificado_local_limpo"
    assert by_code[ap_code]["semaphore_4_normas"]["bonus_verde_af"]["eligible"] is True

    # Nenhum CPF cru pode ter vazado para os arquivos de saída!
    for fname in ("dossier.json", "dossier.html", "traces_nt_part_001.geojson", "privacy_receipt.json"):
        text = (out_dir / fname).read_text(encoding="utf-8")
        for cpf_tok in (secret_cpf_clean, "11122233344", secret_cpf_mte_hit, "99988877766"):
            assert cpf_tok not in text, f"CPF encontrado em {fname}"

    traces_bytes = (out_dir / "traces_nt_part_001.geojson").read_bytes()
    assert validate_traces_nt_geojson(traces_bytes).valid


def test_cli_zero_data_egress_local_filesystem_and_module_entrypoint(tmp_path):
    snapshot_dir = tmp_path / "local_snapshot"
    mt_code, ap_code = _write_synthetic_snapshot(snapshot_dir)

    carteira_csv = tmp_path / "carteira_local.csv"
    carteira_csv.write_text(f"cod_imovel\n{ap_code}\n", encoding="utf-8")
    out_dir = tmp_path / "out_local"

    # Execução via `python -m sicar_datahub.cli.zeroload_local`
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "sicar_datahub.cli.zeroload_local",
            "--input", str(carteira_csv),
            "--output-dir", str(out_dir),
            "--source", str(snapshot_dir),
            "--assessment-source", str(snapshot_dir / "assessment.parquet"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    receipt = json.loads(proc.stdout)
    assert receipt["source_mode"] == "local_filesystem"
    assert receipt["portfolio_bytes_uploaded"] == 0
    assert receipt["portfolio_records_matched"] == 1
    assert (out_dir / "dossier.json").is_file()
    assert (out_dir / "dossier.html").is_file()
    assert (out_dir / "traces_nt_part_001.geojson").is_file()
    assert (out_dir / "privacy_receipt.json").is_file()
