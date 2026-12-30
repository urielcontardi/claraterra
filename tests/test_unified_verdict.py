"""Testes da regra única de verdade (verdict_level) entre mapa (/api/v1/imoveis), Inspector e Carteira."""

from __future__ import annotations

import shutil
import subprocess

from fastapi.testclient import TestClient
import pytest

from sicar_datahub.api.main import app
from sicar_datahub.config import WEB_DIR
from sicar_datahub.engine.assessment import compute_unified_verdict

COD_RS_OVERLAP_93 = "RS-4310876-D6C28353DB2943E5ADD730B50D53808A"
COD_RS_OVERLAP_100 = "RS-4310876-7ABD94AA37BD4331BFC5600F4FD89183"
COD_RS_CLEAN_1_7 = "RS-4310876-230E1A83EA2143C2A4346A89429C8A15"
COD_PA_EMBARGO = "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE"
COD_MT_PRODES_ASV = "MT-5104807-5F213999E3384BFFAC2B3DE7D65367CD"
COD_DF_REGULAR = "DF-5300108-0F88030695E54BA9BBB63E722493CB10"


def _clean_v2(asv_status: str = "nao_aplicavel", **overrides: dict) -> dict:
    themes = {
        k: {"status": "sem_intersecao", "area_ha": 0.0, "pct": 0.0}
        for k in (
            "ibama_embargo",
            "funai_ti",
            "icmbio_uc",
            "quilombola",
            "cnfp_b",
            "prodes_2019",
            "prodes_2021",
            "openasv_sinaflor",
        )
    }
    themes.update(overrides)
    return {
        "matched": True,
        "asv_reconciliation_status": asv_status,
        "themes": themes,
    }


def test_compute_unified_verdict_all_tiers_and_fallback() -> None:
    # 1. OK: AT, 0 federal hits, overlap 1.7% (< 25%)
    v_ok = compute_unified_verdict(
        {"status_imovel": "AT", "esg_grade": "A", "overlap_pct": 1.7},
        _clean_v2(),
    )
    assert v_ok == {"verdict_level": "ok", "verdict_label": "Regular"}

    # 2. WARN (amber): AT, 0 federal hits, 93.8% CAR x CAR overlap (even with legacy esg_grade D!)
    v_warn_ov = compute_unified_verdict(
        {"status_imovel": "AT", "esg_grade": "D", "overlap_pct": 93.8},
        _clean_v2(),
    )
    assert v_warn_ov == {"verdict_level": "warn", "verdict_label": "Atenção"}

    # 3. WARN: PE status
    v_warn_pe = compute_unified_verdict(
        {"status_imovel": "PE", "overlap_pct": 0.0},
        _clean_v2(),
    )
    assert v_warn_pe == {"verdict_level": "warn", "verdict_label": "Atenção"}

    # 4. WARN: border sliver (< 0.5 ha AND < 1.0%) on IBAMA embargo
    v_warn_sliver = compute_unified_verdict(
        {"status_imovel": "AT", "overlap_pct": 0.0},
        _clean_v2(ibama_embargo={"status": "intersecao", "area_ha": 0.12, "pct": 0.3}),
    )
    assert v_warn_sliver == {"verdict_level": "warn", "verdict_label": "Atenção"}

    # 5. WARN: material PRODES with federal ASV published or partial
    for asv_st in ("asv_federal_publicada", "sobreposicao_parcial_revisao_humana"):
        v_warn_asv = compute_unified_verdict(
            {"status_imovel": "AT", "overlap_pct": 0.0},
            _clean_v2(asv_st, prodes_2019={"status": "intersecao", "area_ha": 12.0, "pct": 5.0}),
        )
        assert v_warn_asv == {"verdict_level": "warn", "verdict_label": "Atenção"}

    # 6. DANGER: material IBAMA embargo
    v_danger_emb = compute_unified_verdict(
        {"status_imovel": "AT", "overlap_pct": 0.0},
        _clean_v2(ibama_embargo={"status": "intersecao", "area_ha": 2.4, "pct": 0.4}),
    )
    assert v_danger_emb == {"verdict_level": "danger", "verdict_label": "Impedimento"}

    # 7. DANGER: material PRODES without federal ASV
    v_danger_prodes = compute_unified_verdict(
        {"status_imovel": "AT", "overlap_pct": 0.0},
        _clean_v2(
            "sem_poligono_federal_conferencia_estadual",
            prodes_2019={"status": "intersecao", "area_ha": 1.2, "pct": 2.5},
        ),
    )
    assert v_danger_prodes == {"verdict_level": "danger", "verdict_label": "Impedimento"}

    # 8. DANGER: status CA or SU (using status_imovel or ind_status)
    assert compute_unified_verdict({"status_imovel": "CA", "overlap_pct": 0.0}, _clean_v2())["verdict_level"] == "danger"
    assert compute_unified_verdict({"ind_status": "SU", "overlap_pct": 0.0}, _clean_v2())["verdict_level"] == "danger"

    # 9. Fallback without v2: NEVER paints clean AT red solely for CAR x CAR overlap!
    assert compute_unified_verdict({"status_imovel": "AT", "esg_grade": "D", "overlap_pct": 93.8}, None) == {
        "verdict_level": "warn",
        "verdict_label": "Atenção",
    }
    assert compute_unified_verdict({"status_imovel": "AT", "esg_grade": "A", "overlap_pct": 1.7}, None) == {
        "verdict_level": "ok",
        "verdict_label": "Regular",
    }
    assert compute_unified_verdict({"status_imovel": "CA", "overlap_pct": 0.0}, None)["verdict_level"] == "danger"


def test_api_imoveis_and_dossier_jacuizinho_rs_unified_verdicts() -> None:
    with TestClient(app) as client:
        # Query by municipality in Jacuizinho/RS (map & table endpoint)
        r_muni = client.get("/api/v1/imoveis", params={"uf": "RS", "municipio": "Jacuizinho", "limit": 600})
        assert r_muni.status_code == 200
        by_code = {item["cod_imovel"]: item for item in r_muni.json()["items"]}

        for cod, expected_level in (
            (COD_RS_OVERLAP_93, "warn"),
            (COD_RS_OVERLAP_100, "warn"),
            (COD_RS_CLEAN_1_7, "ok"),
        ):
            if cod in by_code:
                assert by_code[cod]["verdict_level"] == expected_level
            # Direct query via /api/v1/imoveis?cod_imovel=...
            r_single = client.get("/api/v1/imoveis", params={"uf": "RS", "cod_imovel": cod})
            assert r_single.status_code == 200
            items = r_single.json()["items"]
            assert len(items) == 1
            assert items[0]["verdict_level"] == expected_level

            # Detail endpoint /api/v1/imoveis/{cod}
            r_det = client.get(f"/api/v1/imoveis/{cod}")
            assert r_det.status_code == 200
            assert r_det.json()["verdict_level"] == expected_level

        # Reference danger (embargo), warn (PRODES+ASV), ok (DF regular)
        for cod, expected_level in (
            (COD_PA_EMBARGO, "danger"),
            (COD_MT_PRODES_ASV, "warn"),
            (COD_DF_REGULAR, "ok"),
        ):
            r = client.get("/api/v1/imoveis", params={"cod_imovel": cod})
            assert r.status_code == 200
            assert r.json()["items"][0]["verdict_level"] == expected_level

        # Dossier batch endpoint (Carteira) includes overlap_pct, overlap_count and unified verdict_level
        r_dos = client.post(
            "/api/v1/dossier",
            json={"codes": [COD_RS_OVERLAP_93, COD_RS_OVERLAP_100, COD_RS_CLEAN_1_7, COD_PA_EMBARGO]},
        )
        assert r_dos.status_code == 200
        dos_by_code = {it["property"]["cod_imovel"]: it for it in r_dos.json()["items"]}
        assert dos_by_code[COD_RS_OVERLAP_93]["verdict_level"] == "warn"
        assert dos_by_code[COD_RS_OVERLAP_93]["property"]["overlap_pct"] >= 90.0
        assert dos_by_code[COD_RS_OVERLAP_100]["verdict_level"] == "warn"
        assert dos_by_code[COD_RS_OVERLAP_100]["property"]["overlap_pct"] >= 99.0
        assert dos_by_code[COD_RS_CLEAN_1_7]["verdict_level"] == "ok"
        assert dos_by_code[COD_PA_EMBARGO]["verdict_level"] == "danger"


def test_frontend_map_color_inspector_and_carteira_alignment() -> None:
    if shutil.which("node") is None:
        pytest.skip("Node necessário para validar featureColor, computeHumanVerdict e batchEntryVerdict em app.js")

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

const { featureColor, computeHumanVerdict, batchEntryVerdict } = context.window;
assert.equal(typeof featureColor, "function");
assert.equal(typeof computeHumanVerdict, "function");
assert.equal(typeof batchEntryVerdict, "function");

const cleanThemes = {
  ibama_embargo: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  funai_ti: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  icmbio_uc: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  quilombola: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  cnfp_b: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  prodes_2019: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  prodes_2021: { status: "sem_intersecao", area_ha: 0, pct: 0 },
  openasv_sinaflor: { status: "sem_intersecao", area_ha: 0, pct: 0 },
};

// 1. OK (1.7% overlap, AT, clean federal)
const okItem = {
  cod_imovel: "RS-4310876-230E1A83EA2143C2A4346A89429C8A15",
  status_imovel: "AT",
  esg_grade: "A",
  overlap_pct: 1.67,
  overlap_count: 1,
  verdict_level: "ok",
  assessment_v2: { matched: true, asv_reconciliation_status: "nao_aplicavel", themes: cleanThemes },
  rule_evaluation: { semaphore_4_normas: {} },
};
assert.equal(featureColor(okItem, "verdict"), "#166534");
assert.equal(featureColor(okItem, "esg_grade"), "#166534");
const vOk = computeHumanVerdict(okItem);
assert.equal(vOk.level, "ok");

// 2. WARN (93.8% CARxCAR, AT, esg_grade D, 0 federal hits) -> AMBER on map, Inspector & Carteira
const warnOverlapItem = {
  cod_imovel: "RS-4310876-D6C28353DB2943E5ADD730B50D53808A",
  status_imovel: "AT",
  esg_grade: "D",
  overlap_pct: 93.76,
  overlap_count: 1,
  verdict_level: "warn",
  assessment_v2: { matched: true, asv_reconciliation_status: "nao_aplicavel", themes: cleanThemes },
  rule_evaluation: { semaphore_4_normas: {} },
};
assert.equal(featureColor(warnOverlapItem, "verdict"), "#C27803");
assert.equal(featureColor(warnOverlapItem, "esg_grade"), "#C27803");
// Fallback without verdict_level also MUST be amber, never red!
assert.equal(featureColor({ status_imovel: "AT", esg_grade: "D", overlap_pct: 93.76 }, "verdict"), "#C27803");

const vWarn = computeHumanVerdict(warnOverlapItem);
assert.equal(vWarn.level, "warn");
assert.equal(vWarn.title, "Atenção cadastral (sobreposição com vizinho)");
assert.match(vWarn.summary, /Limpo nas 7 bases federais/);
assert.match(vWarn.summary, /93,8%/);
assert.match(vWarn.summary, /1 imóvel vizinho/);
assert.match(vWarn.extraAction, /Conferir divisa e retificar a sobreposição de 93,8%/);

const bWarn = batchEntryVerdict({
  property: { status_imovel: "AT", overlap_pct: 100.0, overlap_count: 2 },
  semaphore_4_normas: {
    cmn_5193_2024: { semaphore: "verde", material_impediments: [] },
    cmn_5303_2026: { semaphore: "verde", openasv_status: "nao_aplicavel" },
    eudr_2025_2650: { semaphore: "verde" },
  },
  asv_reconciliation_status: "nao_aplicavel",
});
assert.equal(bWarn.level, "warn");
assert.match(bWarn.desc, /100,0%/);
assert.match(bWarn.desc, /2 imóveis vizinhos/);
assert.match(bWarn.extraAction, /retificar a sobreposição/);

// 3. DANGER (embargo / CA / PRODES without ASV) -> RED #B91C1C
const dangerEmbargo = {
  cod_imovel: "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE",
  status_imovel: "AT",
  overlap_pct: 5.2,
  verdict_level: "danger",
  assessment_v2: {
    matched: true,
    asv_reconciliation_status: "nao_aplicavel",
    themes: { ...cleanThemes, ibama_embargo: { status: "intersecao", area_ha: 15.0, pct: 10.0 } },
  },
  rule_evaluation: { semaphore_4_normas: {} },
};
assert.equal(featureColor(dangerEmbargo, "verdict"), "#B91C1C");
assert.equal(computeHumanVerdict(dangerEmbargo).level, "block");

const dangerProdesNoAsv = {
  cod_imovel: "MT-5100000-00000000000000000000000000000001",
  status_imovel: "AT",
  overlap_pct: 0,
  verdict_level: "danger",
  assessment_v2: {
    matched: true,
    asv_reconciliation_status: "sem_poligono_federal_conferencia_estadual",
    themes: { ...cleanThemes, prodes_2019: { status: "intersecao", area_ha: 4.5, pct: 2.1 } },
  },
  rule_evaluation: { semaphore_4_normas: {} },
};
assert.equal(featureColor(dangerProdesNoAsv, "verdict"), "#B91C1C");
assert.equal(computeHumanVerdict(dangerProdesNoAsv).level, "block");

const dangerCancelled = {
  cod_imovel: "RS-4310876-00000000000000000000000000000002",
  status_imovel: "CA",
  overlap_pct: 0,
  verdict_level: "danger",
  assessment_v2: { matched: true, asv_reconciliation_status: "nao_aplicavel", themes: cleanThemes },
  rule_evaluation: { semaphore_4_normas: {} },
};
assert.equal(featureColor(dangerCancelled, "verdict"), "#B91C1C");
assert.equal(computeHumanVerdict(dangerCancelled).level, "block");
"""
    res = subprocess.run(
        ["node", "-e", node_script, str(app_js)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"Node assertion failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}"
