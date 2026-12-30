"""Testes de proveniência das 7 bases federais, tabela no Dossiê HTML e formatação < 0,05 ha / m²."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

from fastapi.testclient import TestClient
import pytest

from sicar_datahub.api.main import app
from sicar_datahub.config import DATA_DIR, WEB_DIR
from sicar_datahub.engine.assessment import (
    build_federal_sources_catalog,
    build_property_audit_links,
)
from sicar_datahub.engine.dossier import (
    build_dossier,
    format_dossier_overlap_area,
    format_dossier_overlap_pct,
    verify_dossier_sha256,
)

MANIFEST_V2_PATH = DATA_DIR / "assessment_v2" / "manifest_v2.json"
COD_DF_REGULAR = "DF-5300108-0F88030695E54BA9BBB63E722493CB10"

EXPECTED_LABELS = {
    "ibama_embargo": "Embargos do IBAMA",
    "funai_ti": "Terras Indígenas (FUNAI)",
    "icmbio_uc": "Unidades de Conservação (ICMBio)",
    "incra_quilombola": "Territórios Quilombolas (INCRA)",
    "sfb_cnfp_b": "Florestas Públicas Não Destinadas (SFB)",
    "inpe_prodes": "Desmatamento Recente (INPE PRODES)",
    "openasv_sinaflor": "Autorizações de Supressão (IBAMA SINAFLOR)",
}


def test_assessment_sources_endpoint_reads_live_manifest_v2() -> None:
    manifest = json.loads(MANIFEST_V2_PATH.read_text(encoding="utf-8"))
    with TestClient(app) as client:
        resp = client.get("/api/v1/assessment/sources")
        assert resp.status_code == 200
        body = resp.json()

    assert body["count"] == 7
    assert body["manifest_loaded"] is True
    assert body["area_crs"] == "EPSG:6933"
    assert body["asv_full_coverage_threshold"] == 0.85
    assert body["total_imoveis"] == manifest["total_imoveis"]
    assert body["generated_at_utc"] == manifest["generated_at_utc"]

    sources = body["sources"]
    assert len(sources) == 7
    by_key = {s["key"]: s for s in sources}
    assert set(by_key.keys()) == set(EXPECTED_LABELS.keys())

    for key, expected_label in EXPECTED_LABELS.items():
        item = by_key[key]
        raw = manifest["sources"][key]
        assert item["label"] == expected_label
        assert item["agency"]
        assert item["catalog_url"] == raw["official_catalog"]
        assert item["endpoint_url"] == raw["endpoint"]
        assert item["retrieved_at_utc"] == raw["retrieved_at_utc"]
        assert item["valid_polygons"] == raw["features"]
        assert item["sha256"] == raw["sha256"]
        assert len(item["sha256"]) == 64
        assert item["methodology_note"]


def test_federal_sources_catalog_safe_fallback_without_manifest() -> None:
    fallback = build_federal_sources_catalog(None)
    assert len(fallback) == 7
    for src in fallback:
        assert src["key"] in EXPECTED_LABELS
        assert src["label"] == EXPECTED_LABELS[src["key"]]
        assert src["catalog_url"].startswith("https://")
        assert src["endpoint_url"].startswith("https://")
        assert src["retrieved_at_utc"] is None
        assert src["valid_polygons"] is None
        assert src["sha256"] is None
        assert src["methodology_note"]


def test_dossier_html_and_json_include_seven_federal_sources_provenance() -> None:
    manifest = json.loads(MANIFEST_V2_PATH.read_text(encoding="utf-8"))
    with TestClient(app) as client:
        r_html = client.get(f"/api/v1/dossier/{COD_DF_REGULAR}/html")
        assert r_html.status_code == 200
        html_text = r_html.text

        assert "Proveniência e Auditoria das 7 Bases Federais" in html_text
        for key, label in EXPECTED_LABELS.items():
            raw = manifest["sources"][key]
            assert label in html_text
            assert raw["official_catalog"] in html_text
            assert raw["sha256"] in html_text
        assert "25/12/2026" in html_text
        assert "26/12/2026" in html_text
        assert "EPSG:6933" in html_text
        assert "85%" in html_text

        r_json = client.post("/api/v1/dossier", json={"codes": [COD_DF_REGULAR]})
        assert r_json.status_code == 200
        payload = r_json.json()
        assert verify_dossier_sha256(payload) is True
        assert len(payload["provenance"]["federal_sources"]) == 7


def test_dossier_sub_005_ha_sliver_formatting_no_misleading_zero() -> None:
    assert format_dossier_overlap_area(0.018) == "180 m² (< 0,05 ha)"
    assert format_dossier_overlap_area(0.00001) == "< 1 m² (< 0,05 ha)"
    assert format_dossier_overlap_area(0.05) == "0,05 ha"
    assert format_dossier_overlap_area(12.4) == "12,40 ha"
    assert format_dossier_overlap_area(0.0) == "0,00 ha"
    assert format_dossier_overlap_area(None) == "—"

    assert format_dossier_overlap_pct(0.004) == "< 0,01%"
    assert format_dossier_overlap_pct(0.03) == "0,03% (< 0,1%)"
    assert format_dossier_overlap_pct(3.54) == "3,54%"
    assert format_dossier_overlap_pct(0.0) == "0,00%"

    clean_themes = {
        lyr: {"coverage": "coberto", "status": "sem_intersecao", "count": 0, "area_ha": 0.0, "pct": 0.0, "reason": None}
        for lyr in ("funai_ti", "icmbio_uc", "quilombola", "cnfp_b", "ibama_embargo", "prodes_2019", "prodes_2021", "openasv_sinaflor")
    }
    clean_themes["icmbio_uc"] = {
        "coverage": "coberto",
        "status": "intersecao",
        "count": 1,
        "area_ha": 0.018,
        "pct": 0.03,
        "reason": None,
    }
    clean_themes["funai_ti"] = {
        "coverage": "coberto",
        "status": "intersecao",
        "count": 1,
        "area_ha": 0.00002,
        "pct": 0.0001,
        "reason": None,
    }
    prop = {
        "cod_imovel": "DF-5300108-SLIVERTEST0000000000000000000001",
        "geoid": "GEOID-BR-DF-0000000000000999",
        "uf": "DF",
        "municipio": "Brasília",
        "status_imovel": "AT",
        "condicao": "Aguardando análise",
        "tipo_imovel": "IRU",
        "area": 60.0,
        "m_fiscal": 3.0,
    }
    bundle = build_dossier(
        prop,
        assessments_by_code={prop["cod_imovel"]: {"themes": clean_themes}},
        reference_date="2027-06-10",
    )
    html_out = bundle["dossier_html"]
    assert "180 m² (&lt; 0,05 ha)" in html_out
    assert "&lt; 1 m² (&lt; 0,05 ha)" in html_out
    assert "0,03% (&lt; 0,1%)" in html_out
    assert "&lt; 0,01%" in html_out
    assert "Proveniência e Auditoria das 7 Bases Federais" in html_out


def test_frontend_format_overlap_area_helper_sub_005_ha() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node necessário para exercitar formatOverlapArea em app.js")

    app_js = WEB_DIR / "app.js"
    node_script = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const src = fs.readFileSync(process.argv[1], "utf8");
const context = vm.createContext({
  window: { addEventListener() {}, location: {} },
  document: { getElementById: () => null, querySelectorAll: () => [] },
  URLSearchParams,
  AbortController,
  setTimeout,
  clearTimeout,
  console,
});
vm.runInContext(src, context);

const fmtArea = context.window.formatOverlapArea;
const fmtPct = context.window.formatOverlapPct;

assert.equal(typeof fmtArea, "function");
assert.equal(typeof fmtPct, "function");

const tinyWithPct = fmtArea(0.018, 0.03);
assert.match(tinyWithPct, /180 m²/);
assert.match(tinyWithPct, /< 0,05 ha/);
assert.match(tinyWithPct, /< 0,1%/);
assert.doesNotMatch(tinyWithPct, /^0,0 ha/);

const microWithPct = fmtArea(0.00001, 0.001);
assert.equal(microWithPct, "< 0,05 ha (< 0,1%)");

const tinyNoPct = fmtArea(0.018);
assert.equal(tinyNoPct, "180 m² (< 0,05 ha)");

const regular = fmtArea(12.4, 3.54);
assert.equal(regular, "12,4 ha (3,5%)");

assert.equal(fmtPct(0.03), "< 0,1%");
assert.equal(fmtPct(0), "0%");
assert.equal(fmtPct(4.2), "4,2%");
"""
    res = subprocess.run(
        ["node", "-e", node_script, str(app_js)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"Node assertion failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}"


def test_build_property_audit_links_all_official_urls_and_encoding() -> None:
    cod = "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE"
    bbox_large = [-47.800000, -3.400000, -47.700000, -3.300000]
    links = build_property_audit_links(cod, "PA", bbox_large)

    expected_keys = {
        "ibama_embargo",
        "openasv_sinaflor",
        "funai_ti",
        "incra_quilombola",
        "sfb_cnfp_b",
        "icmbio_uc",
        "inpe_prodes",
        "sicar_official",
        "mapbiomas_alerta",
    }
    assert set(links.keys()) == expected_keys

    # Nenhum link deve retornar application/openlayers ("quadrado branco")
    for entry in links.values():
        assert "application/openlayers" not in entry["url"]

    exact_geom = "-47.800000,-3.400000,-47.700000,-3.300000"

    pamgia_keys = ("ibama_embargo", "openasv_sinaflor", "funai_ti", "incra_quilombola", "sfb_cnfp_b")
    for k in pamgia_keys:
        entry = links[k]
        assert entry["mode"] == "official_records_html"
        assert entry["action_label"]
        assert entry["catalog_url"].startswith("https://")
        assert f"geometry={exact_geom}" in entry["url"]
        assert "geometryType=esriGeometryEnvelope&inSR=4326&spatialRel=esriSpatialRelIntersects" in entry["url"]
        assert "outFields=*&returnGeometry=false&f=html" in entry["url"]

    assert (
        "where=status_autorizacao+IN+(%27Autoriza%C3%A7%C3%A3o+Emitida%27,%27Autoriza%C3%A7%C3%A3o+Retificada%27)"
        in links["openasv_sinaflor"]["url"]
    )
    assert "where=tipo%3D%27TIPO+B%27" in links["sfb_cnfp_b"]["url"]

    # 3 fichas oficiais WFS 2.0.0 JSON (sem OpenLayers)
    for k in ("icmbio_uc", "inpe_prodes", "sicar_official"):
        entry = links[k]
        assert entry["mode"] == "official_records_wfs_json"
        assert entry["action_label"]
        assert entry["catalog_url"].startswith("https://")
        assert "service=WFS&version=2.0.0&request=GetFeature" in entry["url"]
        assert "outputFormat=application/json" in entry["url"]

    # INPE PRODES: PA -> prodes-amazon-nb:yearly_deforestation_biome
    inpe_url = links["inpe_prodes"]["url"]
    assert "terrabrasilis.dpi.inpe.br/geoserver/prodes-amazon-nb/ows" in inpe_url
    assert "typeNames=prodes-amazon-nb:yearly_deforestation_biome" in inpe_url
    assert f"cql_filter=BBOX(geom,{exact_geom},%27EPSG:4326%27)+AND+year%3E%3D2019" in inpe_url
    assert "propertyName=fid,uuid,state,main_class,class_name,year,area_km,image_date,satellite,sensor,source" in inpe_url
    assert "year>=2019" not in inpe_url

    # ICMBio/INDE WFS 2.0.0 (lat,lon order in EPSG::4326)
    icmbio_url = links["icmbio_uc"]["url"]
    assert "geoservicos.inde.gov.br/geoserver/ICMBio/ows" in icmbio_url
    assert "typeNames=ICMBio:limiteucsfederais_a" in icmbio_url
    assert "bbox=-3.400000,-47.800000,-3.300000,-47.700000,urn:ogc:def:crs:EPSG::4326" in icmbio_url
    assert "propertyName=cd_cnuc,nome_uc,categoria,grupo,esfera,uf,municipio,cria_ano,cria_ato,ha_total,org_gestor" in icmbio_url

    # SICAR WFS JSON ao vivo
    sicar_url = links["sicar_official"]["url"]
    assert "geoserver.car.gov.br/geoserver/sicar/ows" in sicar_url
    assert "typeNames=sicar:sicar_imoveis_pa" in sicar_url
    assert f"cql_filter=cod_imovel=%27{cod}%27" in sicar_url
    assert "propertyName=cod_imovel,status_imovel,dat_criacao,area,condicao,uf,municipio,cod_municipio_ibge,m_fiscal,tipo_imovel" in sicar_url

    # MapBiomas Alerta visual complementar
    mb = links["mapbiomas_alerta"]
    assert mb["mode"] == "official_visual_satellite"
    assert mb["url"] == f"https://plataforma.alerta.mapbiomas.org/car/{cod}"

    # Roteamento por UF/bioma no INPE PRODES
    bbox_small = [-47.800000, -15.800000, -47.799000, -15.799000]
    for uf_code, expected_ws, expected_layer in (
        ("DF", "prodes-cerrado-nb", "prodes-cerrado-nb:yearly_deforestation"),
        ("MT", "prodes-cerrado-nb", "prodes-cerrado-nb:yearly_deforestation"),
        ("CE", "prodes-caatinga-nb", "prodes-caatinga-nb:yearly_deforestation"),
        ("PR", "prodes-mata-atlantica-nb", "prodes-mata-atlantica-nb:yearly_deforestation"),
        ("RS", "prodes-pampa-nb", "prodes-pampa-nb:yearly_deforestation"),
        ("AM", "prodes-amazon-nb", "prodes-amazon-nb:yearly_deforestation_biome"),
    ):
        uf_links = build_property_audit_links(f"{uf_code}-1234567-ABCDEF123456", uf_code, bbox_small)
        assert f"/geoserver/{expected_ws}/ows?" in uf_links["inpe_prodes"]["url"]
        assert f"typeNames={expected_layer}" in uf_links["inpe_prodes"]["url"]
        assert f"typeNames=sicar:sicar_imoveis_{uf_code.lower()}" in uf_links["sicar_official"]["url"]


def test_property_audit_links_present_in_imovel_detail_dossier_json_and_html() -> None:
    expected_keys = {
        "ibama_embargo",
        "openasv_sinaflor",
        "funai_ti",
        "incra_quilombola",
        "sfb_cnfp_b",
        "icmbio_uc",
        "inpe_prodes",
        "sicar_official",
        "mapbiomas_alerta",
    }
    with TestClient(app) as client:
        r_detail = client.get(f"/api/v1/imoveis/{COD_DF_REGULAR}")
        assert r_detail.status_code == 200
        detail = r_detail.json()
        assert isinstance(detail.get("bbox"), list) and len(detail["bbox"]) == 4
        assert set((detail.get("audit_links") or {}).keys()) == expected_keys
        assert "pamgia.ibama.gov.br/server/rest/services/SISCOM/publico/MapServer/3/query?geometry=" in detail["audit_links"]["ibama_embargo"]["url"]
        assert "year%3E%3D2019" in detail["audit_links"]["inpe_prodes"]["url"]
        assert "outputFormat=application/json" in detail["audit_links"]["inpe_prodes"]["url"]
        assert f"cod_imovel=%27{COD_DF_REGULAR}%27" in detail["audit_links"]["sicar_official"]["url"]
        assert detail["audit_links"]["mapbiomas_alerta"]["url"] == f"https://plataforma.alerta.mapbiomas.org/car/{COD_DF_REGULAR}"
        for entry in detail["audit_links"].values():
            assert "application/openlayers" not in entry["url"]

        r_dossier = client.post("/api/v1/dossier", json={"codes": [COD_DF_REGULAR]})
        assert r_dossier.status_code == 200
        dossier_body = r_dossier.json()
        assert verify_dossier_sha256(dossier_body) is True
        item0 = dossier_body["items"][0]
        assert isinstance(item0["property"].get("bbox"), list) and len(item0["property"]["bbox"]) == 4
        assert set((item0.get("audit_links") or {}).keys()) == expected_keys
        assert item0["audit_links"] == detail["audit_links"]

        r_html = client.get(f"/api/v1/dossier/{COD_DF_REGULAR}/html")
        assert r_html.status_code == 200
        html_text = r_html.text
        assert "Ficha WFS oficial no SICAR GeoServer" in html_text
        assert "Auditar esta área no IBAMA" in html_text
        assert "Ficha WFS oficial no INPE (PRODES)" in html_text
        assert "Ficha WFS oficial na INDE (ICMBio)" in html_text
        assert "geoserver.car.gov.br/geoserver/sicar/ows?" in html_text
        assert "pamgia.ibama.gov.br/server/rest/services/SISCOM/publico/MapServer/3/query?geometry=" in html_text
        assert "year%3E%3D2019" in html_text
        assert "application/openlayers" not in html_text
