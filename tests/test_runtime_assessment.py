"""Sidecar, compatibility and IRU rollups over a fully synthetic snapshot."""
import hashlib
from io import BytesIO
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from sicar_datahub.api import main
from sicar_datahub.engine import query
from sicar_datahub.engine.query import CarQueryEngine
from test_backend_phase1 import fixture_rows


FIXTURE = Path(__file__).resolve().parents[1] / "scripts/fixtures/phase2_assessment.json"


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def snapshot(tmp_path, monkeypatch):
    source = json.loads(FIXTURE.read_text())
    assert source["synthetic"]
    assessment_rows = source["rows"]
    rows = []
    for entry in assessment_rows:
        cols = {k: entry[k] for k in ("cod_imovel", "geoid", "tipo_imovel", "status_imovel", "m_fiscal")}
        rows.append({**fixture_rows()[0], **cols, "condicao": "Aguardando análise",
                     "days_since_creation": 120, "days_since_update": 60,
                     "esg_reason": "Sobreposição moderada detectada; aprovado com monitoramento."})
    for n, mf in enumerate([None, -1.0, 4.0001, float("inf"), float("nan"), .0001]):
        rows.append({**rows[0], "m_fiscal": mf, "cod_imovel": f"MT-OUT-{n}", "geoid": None,
                     "esg_grade": "NAO_CLASSIFICADO", "esg_score": None, "esg_reason": "placeholder"})
    rows[-1]["condicao"] = "Outra condição"
    data = tmp_path / "enriched/uf=MT/data.parquet"
    data.parent.mkdir(parents=True)
    geo = {"version": "1.1.0", "primary_column": "geometry",
           "columns": {"geometry": {"encoding": "WKB", "geometry_types": ["Polygon"]}}}
    pq.write_table(pa.Table.from_pylist(rows).replace_schema_metadata({b"geo": json.dumps(geo).encode()}), data)
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    sidecar = bundle / "assessment.parquet"
    pq.write_table(pa.Table.from_pylist(assessment_rows), sidecar)
    manifest = {
        "schema_version": 1, "generated_at_utc": "2026-12-19T19:00:00Z",
        "bbox_crs84": [-52, -1, -50, 1], "area": {"crs": "EPSG:6933"},
        "car": {"ufs": ["MT"], "sha256": _sha(data), "emitted_rows": len(assessment_rows)},
        "assessment": {"file": sidecar.name, "sha256": _sha(sidecar)},
        "sources": {
            "ibama_embargo": {"state": "disponivel", "layer": "fixture_1",
                              "requests": [{"retrieved_at_utc": "2026-12-19T18:00:00Z"}]},
            "funai_ti": {"state": "indisponivel"},
            "icmbio_uc": {"state": "disponivel"},
        },
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(main, "LGPD_AUDIT_LOG", tmp_path / "audit.jsonl")
    return data, bundle, rows


@pytest.mark.parametrize("enabled", [False, True])
def test_assessment_api(snapshot, monkeypatch, enabled):
    data, bundle, _ = snapshot
    engine = CarQueryEngine(data.parents[1], data.parents[2], assessment_dir=bundle if enabled else None)
    monkeypatch.setattr(query, "_ENGINE_SINGLETON", engine)
    with TestClient(main.app) as client:
        detail = client.get("/api/v1/imoveis/MT-FIXTURE-1").json()
        batch = client.post("/api/v1/esg-check/batch", json={"codes": ["MT-FIXTURE-1", "MT-OUT-2"]}).json()
        by_code = {r["cod_imovel"]: r for r in batch["results"]}
        assert detail["assessment"] == by_code["MT-FIXTURE-1"]["assessment"]
        assert detail["assessment"]["matched"] is enabled
        if enabled:
            matched = detail["assessment"]
            assert matched["themes"]["ibama_embargo"]["status"] == "intersecao"
            assert matched["themes"]["icmbio_uc"]["count"] == 0
            assert matched["themes"]["icmbio_uc"]["status"] == "sem_intersecao"
            assert matched["themes"]["funai_ti"]["status"] == "nao_avaliado"
            assert matched["themes"]["funai_ti"]["coverage"] == "nao_coberto"
            assert matched["themes"]["funai_ti"]["count"] is None
            assert matched["provenance"]["sources"]["ibama_embargo"]["layer"] == "fixture_1"
            assert matched["provenance"]["scope"] == "recorte_offline"
            assert not engine.assessment_for({**detail, "geoid": "outro"})["matched"]
        for row in [by_code["MT-OUT-2"]] + ([] if enabled else [detail]):
            assert not row["assessment"]["matched"] and row["assessment"]["provenance"] is None
            assert row["assessment"]["pre_triagem_status"] == "dados_insuficientes"
            for result in row["assessment"]["themes"].values():
                assert result["status"] == "nao_avaliado"
                assert result["coverage"] == "nao_coberto"
                assert result["count"] is None and result["pct"] is None
        assert by_code["MT-OUT-2"]["credit_recommendation"] == "Sem classificação"
        assert by_code["MT-OUT-2"]["score_scope"] == "sem_score"
        assert by_code["MT-FIXTURE-1"]["credit_recommendation"] == "Triagem inicial"
        assert detail["score_scope"] == "heuristica_legada" and detail["esg_score"] == 90
        assert "aprovado" not in detail["esg_reason"].lower()
        for fmt in ("geojson", "geoparquet"):
            export = client.get("/api/v1/export", params={"uf": "MT", "format": fmt, "limit": 1})
            if fmt == "geojson":
                row = export.json()["features"][0]["properties"]
            else:
                row = pq.read_table(BytesIO(export.content)).to_pylist()[0]
            assert row["score_scope"] == "heuristica_legada"
            assert "aprovado" not in row["esg_reason"].lower()


def test_assessment_fails_closed_on_checksum_mismatch(snapshot):
    data, bundle, _ = snapshot
    manifest = bundle / "manifest.json"
    obj = json.loads(manifest.read_text())
    obj["car"]["sha256"] = "0" * 64
    manifest.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="sidecar v1 válido"):
        CarQueryEngine(data.parents[1], data.parents[2], assessment_dir=bundle)


def test_iru_cut_and_queue_consistent(snapshot, monkeypatch):
    data, _, rows = snapshot
    engine = CarQueryEngine(data.parents[1], data.parents[2])
    monkeypatch.setattr(query, "_ENGINE_SINGLETON", engine)
    cache = data.parents[1] / "national_timeline_cache.json"
    cache.write_text('{"kpis":{"small_properties": 999}}')
    with TestClient(main.app) as client:
        t = client.get("/api/v1/timeline").json()
        sizes = t["bottlenecks_by_size"]
        small = next(x for x in sizes if x["porte"] == "IRU · 0 < MF ≤ 4")
        kpis = t["kpis"]
        assert sum(x["total"] for x in sizes) == len(rows) == kpis["total_imoveis"]
        assert kpis["total_iru"] == sum(r["tipo_imovel"] == "IRU" for r in rows)
        assert small["total"] == kpis["iru_ate_4_mf"] == kpis["small_properties"] == 2
        assert kpis["small_properties_pct"] == round(200 / kpis["total_iru"], 1)
        filters = {"iru_ate_4_mf": "true", "condicao": "aguardando an"}
        listing = client.get("/api/v1/imoveis", params=filters).json()
        assert listing["total_matched"] == small["aguardando_analise"] == 1
        assert listing["items"][0]["is_small_property"] is True
        clusters = client.get("/api/v1/map/clusters", params=filters).json()
        assert clusters["total_imoveis"] == small["aguardando_analise"]
        exported = client.get("/api/v1/export", params={**filters, "format": "geoparquet"})
        assert pq.read_table(BytesIO(exported.content)).num_rows == 1
