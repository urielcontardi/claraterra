"""Testes de integração C1 v2: AssessmentStoreV2, Dossiê 1-Clique, TRACES NT, Regras YAML e DPG Colômbia."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from sicar_datahub.api.main import app
from sicar_datahub.cli.zeroload_local import run_zeroload_local
from sicar_datahub.config import DATA_DIR
from sicar_datahub.engine.assessment import AssessmentStoreV2
from sicar_datahub.engine.dossier import verify_dossier_sha256
from sicar_datahub.engine.traces_nt import validate_traces_nt_geojson

# 4 imóveis reais across 4 UFs + 1 imóvel <= 4 ha (para validar Point vs Polygon no TRACES NT)
COD_BONUS_VERDE = "DF-5300108-0F88030695E54BA9BBB63E722493CB10"  # 14,39 ha, 2,88 MF, 0 interseções
COD_PRODES_ASV = "MT-5104807-5F213999E3384BFFAC2B3DE7D65367CD"  # 269,52 ha, PRODES >=2019 + ASV federal publicada
COD_CMN5267_300 = "GO-5201504-DF117DDF7C1548D995E50FBE6A35BABC"  # 492,76 ha, >300 ha limpo
COD_IBAMA_300 = "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE"  # 717,34 ha, Embargo IBAMA + PRODES pós-2020
COD_SMALL_POINT = "DF-5300108-4C614B7ADADC438C81FF6AE5866D2AD9"  # 2,55 ha <= 4 ha (Point no TRACES NT)


def test_assessment_store_v2_zero_dict_lookup_batch_and_summary() -> None:
    store = AssessmentStoreV2(DATA_DIR / "assessment_v2")
    try:
        # Zero-dict: não deve existir dicionário em memória com linhas dos 8,45M imóveis
        assert not hasattr(store, "_rows")
        assert len(store.ufs) == 27

        summary = store.get_summary()
        assert summary["schema_version"] == 2
        assert summary["ufs_count"] == 27
        assert summary["total_imoveis"] == 8_453_552
        assert summary["area_crs"] == "EPSG:6933"
        assert len(summary["sources"]) == 7
        asv_counts = summary["national_asv_reconciliation_counts"]
        assert asv_counts["asv_federal_publicada"] > 100_000
        assert asv_counts["nao_aplicavel"] > 7_000_000

        # Lookup individual
        single = store.lookup(COD_PRODES_ASV)
        assert single["matched"] is True
        assert single["schema_version"] == 2
        assert single["asv_reconciliation_status"] == "asv_federal_publicada"
        assert single["themes"]["prodes_2019"]["status"] == "intersecao"
        assert single["themes"]["openasv_sinaflor"]["status"] == "intersecao"

        # Lookup em lote multi-UF
        batch = store.lookup_batch([COD_BONUS_VERDE, COD_PRODES_ASV, COD_IBAMA_300, "ZZ-0000000-INEXISTENTE"])
        assert batch[COD_BONUS_VERDE]["matched"] is True
        assert batch[COD_BONUS_VERDE]["themes"]["ibama_embargo"]["status"] == "sem_intersecao"
        assert batch[COD_PRODES_ASV]["asv_reconciliation_status"] == "asv_federal_publicada"
        assert batch[COD_IBAMA_300]["themes"]["ibama_embargo"]["status"] == "intersecao"
        assert batch[COD_IBAMA_300]["themes"]["ibama_embargo"]["area_ha"] > 100
        assert batch["ZZ-0000000-INEXISTENTE"]["matched"] is False
    finally:
        store.close()


def test_imovel_detail_enriched_with_assessment_v2_and_rule_evaluation() -> None:
    with TestClient(app) as client:
        r = client.get(f"/api/v1/imoveis/{COD_PRODES_ASV}")
        assert r.status_code == 200
        d = r.json()

        assert "assessment_v2" in d
        assert d["assessment_v2"]["matched"] is True
        assert d["assessment_v2"]["asv_reconciliation_status"] == "asv_federal_publicada"
        for layer in (
            "ibama_embargo",
            "funai_ti",
            "icmbio_uc",
            "quilombola",
            "cnfp_b",
            "prodes_2019",
            "prodes_2021",
            "openasv_sinaflor",
        ):
            assert layer in d["assessment_v2"]["themes"]
            assert d["assessment_v2"]["themes"][layer]["coverage"] == "coberto"

        assert "rule_evaluation" in d
        sem = d["rule_evaluation"]["semaphore_4_normas"]
        assert set(sem.keys()) == {
            "cmn_5193_2024",
            "cmn_5267_2025_hooks",
            "cmn_5303_2026",
            "eudr_2025_2650",
            "bonus_verde_af",
        }
        assert sem["cmn_5303_2026"]["semaphore"] == "amarelo"
        assert sem["cmn_5303_2026"]["status"] == "revisao_documental_asv_localizada"

        r_sum = client.get("/api/v1/assessment/summary")
        assert r_sum.status_code == 200
        assert r_sum.json()["total_imoveis"] == 8_453_552


def test_dossier_json_and_html_endpoints() -> None:
    codes = [COD_BONUS_VERDE, COD_PRODES_ASV, COD_CMN5267_300, COD_IBAMA_300]
    with TestClient(app) as client:
        r = client.post("/api/v1/dossier", json={"codes": codes, "reference_date": "2027-06-10"})
        assert r.status_code == 200
        body = r.json()

        # Integridade criptográfica do Dossiê JSON
        assert verify_dossier_sha256(body) is True
        assert r.headers.get("X-Dossier-SHA256") == body["dossier_sha256"]
        assert body["summary"]["total_properties"] == 4
        assert len(body["provenance"]["rules"]) == 5

        by_code = {it["property"]["cod_imovel"]: it for it in body["items"]}
        assert by_code[COD_BONUS_VERDE]["semaphore_4_normas"]["bonus_verde_af"]["eligible"] is True
        assert by_code[COD_BONUS_VERDE]["semaphore_4_normas"]["cmn_5193_2024"]["semaphore"] == "verde"
        assert by_code[COD_PRODES_ASV]["asv_reconciliation_status"] == "asv_federal_publicada"
        assert by_code[COD_PRODES_ASV]["semaphore_4_normas"]["cmn_5303_2026"]["semaphore"] == "amarelo"
        assert by_code[COD_CMN5267_300]["semaphore_4_normas"]["cmn_5267_2025_hooks"]["continuous_monitoring_required"] is True
        assert by_code[COD_IBAMA_300]["semaphore_4_normas"]["cmn_5193_2024"]["semaphore"] == "vermelho"
        assert len(by_code[COD_IBAMA_300]["unlocking_routes"]) >= 2

        # HTML self-contained
        r_html = client.get(f"/api/v1/dossier/{COD_BONUS_VERDE}/html", params={"reference_date": "2027-06-10"})
        assert r_html.status_code == 200
        assert "text/html" in r_html.headers["content-type"]
        assert len(r_html.headers.get("X-Dossier-SHA256", "")) == 64
        assert COD_BONUS_VERDE in r_html.text
        assert "Bônus Verde" in r_html.text
        assert "<!DOCTYPE html>" in r_html.text


def test_dossier_traces_nt_endpoint_strict_validation() -> None:
    codes = [COD_BONUS_VERDE, COD_SMALL_POINT, COD_IBAMA_300]
    with TestClient(app) as client:
        r = client.post("/api/v1/dossier/traces-nt", json={"codes": codes})
        assert r.status_code == 200
        assert "application/geo+json" in r.headers["content-type"]
        assert r.headers.get("X-TRACES-NT-Features") == "3"
        assert len(r.headers.get("X-TRACES-NT-SHA256", "")) == 64

        vres = validate_traces_nt_geojson(r.content)
        assert vres.valid, f"TRACES NT validation failed: {vres.errors}"
        assert vres.feature_count == 3

        fc = json.loads(r.content.decode("utf-8"))
        by_id = {f["id"]: f for f in fc["features"]}
        # > 4 ha -> Polygon / MultiPolygon
        assert by_id[COD_BONUS_VERDE]["geometry"]["type"] in {"Polygon", "MultiPolygon"}
        assert isinstance(by_id[COD_BONUS_VERDE]["properties"]["Area"], float)
        assert by_id[COD_IBAMA_300]["geometry"]["type"] in {"Polygon", "MultiPolygon"}
        # <= 4 ha -> Point
        assert by_id[COD_SMALL_POINT]["geometry"]["type"] == "Point"
        assert isinstance(by_id[COD_SMALL_POINT]["properties"]["Area"], float)
        assert by_id[COD_SMALL_POINT]["properties"]["Area"] <= 4.0


def test_rules_and_dpg_international_endpoints() -> None:
    with TestClient(app) as client:
        r_rules = client.get("/api/v1/rules")
        assert r_rules.status_code == 200
        rb = r_rules.json()
        assert rb["count"] >= 6
        assert len(rb["ruleset_sha256"]) == 64
        filenames = {x["filename"] for x in rb["rules"]}
        assert {
            "cmn_5193_2024.yaml",
            "cmn_5267_2025_hooks.yaml",
            "cmn_5303_2026.yaml",
            "eudr_2025_2650.yaml",
            "bonus_verde_af.yaml",
            "international_eudr_demo.yaml",
        } <= filenames
        for rule in rb["rules"]:
            assert len(rule["sha256"]) == 64
            assert len(rule["yaml_content"]) > 100
            assert "asv-washing" not in rule["yaml_content"].lower()

        r_dpg = client.get("/api/v1/dpg/international")
        assert r_dpg.status_code == 200
        dpg = r_dpg.json()
        assert len(dpg["dpga_indicators"]) == 9
        assert [ind["id"] for ind in dpg["dpga_indicators"]] == [str(i) for i in range(1, 10)]
        assert dpg["dpga_indicators"][6]["title"] == "Adherence to Privacy and Applicable Laws"
        assert dpg["dpga_indicators"][7]["title"] == "Adherence to Standards & Best Practices"
        assert dpg["dpga_indicators"][8]["title"] == "Do No Harm by Design"
        assert dpg["brazil_comparison"]["total_imoveis"] == 8_453_552
        assert dpg["colombia_demo"]["dataset_counts"]["parcels_analyzed"] == 9260
        assert dpg["colombia_demo"]["engine"]["engine_code_lines_changed"] == 0
        assert dpg["international_rule"]["filename"] == "international_eudr_demo.yaml"

        r_parcels = client.get(
            "/api/v1/dpg/international/parcels",
            params={"departamento": "Amazonas", "limit": 50},
        )
        assert r_parcels.status_code == 200
        pb = r_parcels.json()
        assert pb["country_iso2"] == "CO"
        assert pb["engine_code_lines_changed"] == 0
        assert pb["returned"] > 0
        assert len(pb["departamentos"]) >= 20
        sample = pb["items"][0]
        assert sample["departamento"] == "Amazonas"
        assert sample["geometry"]["type"] in {"Polygon", "MultiPolygon"}
        assert "runap_hits" in sample and "indigenous_hits" in sample


def test_intelligence_uf_filter_returns_200() -> None:
    with TestClient(app) as client:
        r = client.get("/api/v1/intelligence", params={"uf": "DF"})
        assert r.status_code == 200
        body = r.json()
        assert body["uf_filter"] == "DF"
        assert len(body["clusters"]) > 0
        assert len(body["esg_distribution"]) > 0
        assert len(body["iso19157_distribution"]) > 0


def test_zeroload_local_real_assessment_v2_coverage_and_asv(tmp_path: Path) -> None:
    carteira_csv = tmp_path / "carteira_mt.csv"
    carteira_csv.write_text(f"cod_imovel\n{COD_PRODES_ASV}\n", encoding="utf-8")
    out_dir = tmp_path / "out_mt"

    receipt = run_zeroload_local(
        input_csv=carteira_csv,
        output_dir=out_dir,
        source=str(DATA_DIR),
        assessment_source=str(DATA_DIR / "assessment_v2"),
        reference_date="2027-06-10",
    )
    assert receipt["portfolio_records_matched"] == 1
    assert receipt["portfolio_bytes_uploaded"] == 0

    dossier = json.loads((out_dir / "dossier.json").read_text(encoding="utf-8"))
    assert verify_dossier_sha256(dossier) is True
    assert len(dossier["items"]) == 1
    item = dossier["items"][0]
    assert item["property"]["cod_imovel"] == COD_PRODES_ASV
    assert item["asv_reconciliation_status"] == "asv_federal_publicada"
    assert len(item["layer_breakdown"]) == 8
    for layer in item["layer_breakdown"]:
        assert layer["coverage"] == "coberto", f"Camada {layer['layer']} caiu em {layer['coverage']}"
    assert item["semaphore_4_normas"]["cmn_5303_2026"]["semaphore"] == "amarelo"
    assert item["semaphore_4_normas"]["cmn_5303_2026"]["status"] == "revisao_documental_asv_localizada"
