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
from sicar_datahub.engine.assessment import build_federal_sources_catalog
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
