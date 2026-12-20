import json
from pathlib import Path

import httpx
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import shapely
from pyproj import Geod
from shapely.geometry import Polygon, box

from sicar_datahub.etl import environmental as env
from sicar_datahub.etl.spatial_screening import (
    AREA_CRS,
    CAR_PREFIXES,
    PolygonIndex,
    add_cadastral,
    add_legacy_placeholders,
    add_pre_screening,
    geo_metadata,
    project_polygons,
    read_geoparquet_crs,
)


def test_area_projection_agrees_with_small_geodesic_reference():
    assert "Equal Area" in AREA_CRS.coordinate_operation.method_name
    assert all(axis.unit_name == "metre" for axis in AREA_CRS.axis_info)
    geod = Geod(ellps="WGS84")
    for y in (-3, -16, -32):
        geom = box(-56.00, y, -55.99, y + .01)
        expected, _ = geod.geometry_area_perimeter(geom)
        area = project_polygons([geom], 4326)[0].area
        assert area == pytest.approx(expected, rel=1e-7)


def test_intersection_union_touches_duplicates_and_limits():
    g = box(0, 0, 100, 100)
    index = PolygonIndex(
        [box(0, 0, 60, 100), box(30, 0, 80, 100), box(100, 0, 200, 100)],
        ["same", "same", "touch"],
    )
    result = index.compare(g)
    assert result.count == 1
    assert result.area_ha == .8
    assert result.pct == 80
    assert index.compare(g, exclude_id="same").status == "sem_intersecao"
    unavailable = index.compare(g, max_candidates=1)
    assert (unavailable.coverage, unavailable.status, unavailable.count) == ("coberto", "nao_avaliado", None)
    assert index.compare(None).reason == "geometria_consultada_invalida"


def test_cadastral_categories_and_modules_are_not_equivalent_to_family_farming():
    df = pd.DataFrame({
        "cod_imovel": ["q", "i", "a", "p", "c", "bad", "other", "missing"],
        "status_imovel": ["AT", "PE", "AT", "SU", "CA", "AT", "AT", "AT"],
        "tipo_imovel": ["IRU", "IRU", "AST", "PCT", "IRU", "IRU", "IRU", "IRU"],
        "m_fiscal": [4, 0, 1, 2, 5, -1, float("inf"), None],
        "geom_valid": [True, True, True, True, True, False, False, False],
        "condicao": ["Em conformidade (texto importado)"] * 8,
    })
    invalid = Polygon([(0, 0), (1, 1), (0, 1), (1, 0), (0, 0)])
    geoms = [box(0, 0, 100, 100), box(0, 0, 30, 100), box(20, 0, 70, 100),
             box(40, 0, 100, 100), box(0, 0, 100, 100), invalid, None, None]
    projected = project_polygons(geoms, AREA_CRS)
    add_cadastral(df, projected)
    add_pre_screening(df)
    add_legacy_placeholders(df)
    assert df.iru_ate_4_mf.sum() == 1
    assert df.loc[0, "overlap_iru_iru_pct"] == pytest.approx(30)
    assert df.loc[0, "overlap_iru_ast_pct_pct"] == pytest.approx(80)
    assert df.loc[0, "overlap_iru_ast_pct_count"] == 2
    assert df.loc[2, "overlap_iru_iru_status"] == "nao_avaliado"
    assert pd.isna(df.loc[4, "overlap_pct"])
    assert df.loc[5, "overlap_iru_iru_reason"] == "geometria_consultada_invalida"
    assert df.loc[0, "pre_triagem_status"] == "revisao_sugerida"
    assert df.esg_score.isna().all()
    assert set(df.esg_grade) == {"NAO_CLASSIFICADO"}
    assert df.condicao.str.startswith("Em conformidade").all()


def _car_file(tmp_path):
    # Third IRU crosses the pilot AOI edge, but remains a candidate for the second IRU.
    geoms = [box(-58.54, -9.6, -58.50, -9.56), box(-58.02, -9.1, -58.00, -9.06),
             box(-58.01, -9.08, -57.99, -9.04), box(-58.53, -9.6, -58.51, -9.56)]
    rows = []
    for i, (kind, g) in enumerate(zip(["IRU", "IRU", "IRU", "AST"], geoms), start=1):
        x, y, X, Y = g.bounds
        rows.append(dict(cod_imovel=f"MT-FIXTURE-{i}", geoid=f"SYNTHETIC-{i}", uf="MT", tipo_imovel=kind,
                         status_imovel="AT", m_fiscal=4 if i == 1 else 0, condicao="Declaração sintética",
                         geometry=g.wkb, xmin=x, ymin=y, xmax=X, ymax=Y))
    rows.append(rows[0].copy())
    rows += [dict(rows[3], cod_imovel="AMBIGUA", condicao=s) for s in ("A", "B")]
    table = pa.Table.from_pylist(rows)
    table = table.replace_schema_metadata({b"geo": geo_metadata(table["geometry"].to_pylist(), 4326)})
    car = tmp_path / "car.parquet"
    pq.write_table(table, car)
    return car


def _json_response(features):
    return httpx.Response(200, json={"type": "FeatureCollection", "features": features})


def _feature(g, ident="1"):
    return {"type": "Feature", "id": ident, "properties": {}, "geometry": shapely.geometry.mapping(g)}


def test_end_to_end_snapshots_and_fixture(tmp_path):
    bbox = [-59, -10, -58, -9]
    out = tmp_path / "snapshots"
    out.mkdir()

    def handler(request):
        if "ibama" in request.url.host:
            if request.url.params.get("returnCountOnly") == "true":
                return httpx.Response(200, json={"count": 1})
            assert request.url.params.get("outFields") == "objectid"
            return _json_response([_feature(box(-58.54, -9.6, -58.52, -9.56))])
        if "inde" in request.url.host:
            if request.url.params.get("resultType") == "hits":
                return httpx.Response(200, text='<FeatureCollection numberMatched="0"/>')
            return httpx.Response(200, json={
                "type": "FeatureCollection", "features": [],
                "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:CRS::84"}},
            })
        return httpx.Response(503)

    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        sources = dict(env._acquire(c, p, bbox, out) for p in env.SOURCES)
    assert sources["icmbio_uc"]["features"] == 0
    assert sources["funai_ti"]["state"] == "indisponivel"
    (out / "manifest.json").write_text(json.dumps({"sources": sources}))

    output = tmp_path / "result"
    source = _car_file(tmp_path)
    result = env.run_pilot(source, bbox, output, snapshots=out)
    assert (output / "ibama_embargo.parquet").is_file()
    assert result["car"]["duplicate_rows_removed"] == 1
    assert result["car"]["contained_ambiguous_rows"] == 2
    assert result["car"]["emitted_rows"] == 3
    assert result["iru_ate_4_mf_count"] == 1

    table = pq.read_table(output / "assessment.parquet")
    assert read_geoparquet_crs(table.schema).to_epsg() == 4326
    assert table.schema.field("ibama_embargo_count").type == pa.int32()
    actual = table.drop(["geometry"]).to_pylist()
    assert actual[1]["overlap_iru_iru_count"] == 1  # candidato na borda do piloto
    assert actual[0]["ibama_embargo_pct"] == pytest.approx(50)
    assert actual[0]["overlap_iru_ast_pct_pct"] == pytest.approx(50)

    def normalize(records):
        return [{k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()} for r in records]

    fixture_path = Path(__file__).parents[1] / "scripts/fixtures/phase2_assessment.json"
    assert normalize(actual) == json.loads(fixture_path.read_text())["rows"]

    with pytest.raises(FileExistsError):
        env.run_pilot(source, bbox, output)
    (out / "ibama_embargo.parquet").write_bytes(b"corrompido")
    with pytest.raises(ValueError, match="integridade"):
        env.run_pilot(source, bbox, tmp_path / "corruption", snapshots=out)


@pytest.mark.parametrize("scenario", ["too_many", "truncated", "changed", "over_bytes"])
def test_incomplete_remote_is_never_zero(scenario, monkeypatch, tmp_path):
    call = 0
    if scenario == "over_bytes":
        monkeypatch.setattr(env, "MAX_BYTES", 32)

    def handler(request):
        nonlocal call
        call += 1
        if request.url.params.get("resultType") == "hits":
            expected = env.MAX_FEATURES + 1 if scenario == "too_many" else 2 if call > 1 else 1
            return httpx.Response(200, text=f'<FeatureCollection numberMatched="{expected}"/>')
        return _json_response([] if scenario == "truncated" else [_feature(box(-59, -10, -58, -9))])

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        _, item = env._acquire(client, "funai_ti", [-59, -10, -58, -9], tmp_path)
    assert item["state"] == "indisponivel" and item["failure"]
    assert "file" not in item
    if scenario in ("too_many", "over_bytes"):
        assert call == 1


def test_legacy_wfs_emits_prescreening_without_credit_grade(tmp_path, monkeypatch):
    from sicar_datahub.etl import enrich

    lakehouse = tmp_path / "lakehouse"
    emitted = tmp_path / "enriched"
    part = lakehouse / "imoveis/uf=MT"
    part.mkdir(parents=True)
    car = pq.read_table(_car_file(tmp_path)).slice(0, 2)
    car = car.append_column("area", pa.array([10., 20.]))
    car = car.append_column("morton", pa.array([0, 1]))
    for col in ("dat_criacao", "data_atualizacao"):
        car = car.append_column(col, pa.array([None, None], type=pa.string()))
    pq.write_table(car, part / "data.parquet")
    monkeypatch.setattr(enrich, "LAKEHOUSE_DIR", lakehouse)
    monkeypatch.setattr(enrich, "ENRICHED_DIR", emitted)

    result = enrich.enrich_lakehouse()
    assert result["total_imoveis"] == 2
    assert result["iru_ate_4_mf_count"] == 1
    output = pq.ParquetFile(emitted / "uf=MT/data.parquet").read()
    assert output["pre_triagem_status"].to_pylist() == ["dados_insuficientes"] * 2
    assert output["esg_grade"].to_pylist() == ["NAO_CLASSIFICADO"] * 2
    assert output["esg_score"].null_count == 2
