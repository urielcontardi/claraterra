"""Bounded acquisition of official environmental snapshots, and offline CAR pilot."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import ssl
from time import monotonic
from xml.etree import ElementTree

import httpx
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import shapely
from pyproj import CRS
from pyproj.exceptions import CRSError
from shapely.geometry import shape

from sicar_datahub.etl.spatial_screening import (
    AREA_CRS, CAR_PREFIXES, ENV_PREFIXES, MIN_AREA_M2, PolygonIndex,
    add_cadastral, add_pre_screening, geo_metadata, project_polygons,
    read_geoparquet_crs, unknown, write_metrics,
)

GEO_CRS = "OGC:CRS84"
BOX_CRS = "urn:ogc:def:crs:OGC::CRS84"
MAX_FEATURES = 2_000
MAX_BYTES = 24 * 1024**2  # decoded per response
MAX_SECONDS = 45  # elapsed for transfer of one response
MAX_CAR_ROWS = 12_000


@dataclass(frozen=True)
class Source:
    official_catalog: str
    endpoint: str
    layer: str
    geom_field: str | None = None


SOURCES = {
    "ibama_embargo": Source(
        "https://dadosabertos.ibama.gov.br/pt_BR/dataset/termos-de-embargo",
        "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/"
        "adm_embargos_ibama_a/MapServer/0/query", "base.adm_embargos_ibama_a",
    ),
    "funai_ti": Source(
        "https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas/geprocessamento",
        "https://geoserver.funai.gov.br/geoserver/Funai/ows", "Funai:tis_poligonais", "the_geom",
    ),
    "icmbio_uc": Source(
        "https://www.gov.br/icmbio/pt-br/dados-icmbio/dados_geoespaciais/dados_geoespaciais",
        "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows", "ICMBio:limiteucsfederais_a", "the_geom",
    ),
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _download(client, url, params, info):
    start = monotonic()
    req = {"url": str(httpx.URL(url, params=params)), "retrieved_at_utc": utc_now()}
    info["requests"].append(req)
    raw = bytearray()
    with client.stream("GET", url, params=params) as response:
        req["http_status"] = response.status_code
        response.raise_for_status()
        for header in ("etag", "last-modified"):
            if header in response.headers:
                req[header] = response.headers[header]
        for chunk in response.iter_bytes(chunk_size=65536):
            if len(raw) + len(chunk) > MAX_BYTES or monotonic() - start > MAX_SECONDS:
                raise ValueError("limite de bytes/tempo do download atingido")
            raw.extend(chunk)
    req.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    return raw


def _read_features(client, source, bbox, info):
    bounds = ",".join(map(str, bbox))
    get = lambda params: _download(client, source.endpoint, params, info)
    if source.geom_field is None:
        base = dict(where="1=1", geometry=bounds, geometryType="esriGeometryEnvelope",
                    spatialRel="esriSpatialRelIntersects", inSR=4326)

        def count():
            return json.loads(get(dict(base, f="json", returnCountOnly="true")))["count"]

        query = dict(base, f="geojson", outSR=4326, outFields="objectid", returnGeometry="true",
                     resultRecordCount=MAX_FEATURES)
    else:
        base = dict(service="WFS", version="2.0.0", request="GetFeature", typeNames=source.layer,
                    bbox=f"{bounds},{BOX_CRS}")

        def count():
            root = ElementTree.fromstring(get(dict(base, resultType="hits")))
            return int(root.attrib["numberMatched"])

        query = dict(base, count=MAX_FEATURES, srsName=BOX_CRS, outputFormat="application/json",
                     propertyName=source.geom_field)
    expected = info["matched_before"] = count()
    if not isinstance(expected, int) or not 0 <= expected <= MAX_FEATURES:
        raise ValueError("limite de feições atingido ou contagem desconhecida")
    result = json.loads(get(query))
    rows = result.get("features")
    if (
        result.get("type") != "FeatureCollection" or not isinstance(rows, list)
        or len(rows) != expected or result.get("exceededTransferLimit", False)
        or any(link.get("rel") == "next" for link in result.get("links", []))
    ):
        raise ValueError("resposta incompleta ou inválida")
    other_crs = result.get("crs")
    if other_crs:
        name = other_crs.get("properties", {}).get("name")
        info["response_crs"] = name
        try:
            # GeoServer emits the legacy OGC CRS84 URN even when requested with BOX_CRS.
            candidate = GEO_CRS if name == "urn:ogc:def:crs:CRS::84" else name
            compatible = CRS.from_user_input(candidate).equals(CRS.from_user_input(GEO_CRS), ignore_axis_order=True)
        except CRSError as exc:
            raise ValueError(f"CRS da resposta não reconhecido: {name}") from exc
        if not compatible:
            raise ValueError(f"CRS da resposta diverge do solicitado: {name}")
    matched_after = info["matched_after"] = count()
    if matched_after != expected:
        raise ValueError("contagem mudou durante a coleta")
    return rows


def _polygonal(geom):
    """Repair invalid polygon features where polygonal output exists; audited in manifest."""
    if geom.geom_type not in ("Polygon", "MultiPolygon") or geom.is_empty:
        raise ValueError("feição sem polígono utilizável")
    if geom.is_valid:
        return geom, False
    repaired = shapely.make_valid(geom)
    parts = list(shapely.get_parts(repaired))
    polygons = [part for part in parts if part.geom_type in ("Polygon", "MultiPolygon")]
    if not polygons:
        raise ValueError("reparo não retornou área poligonal")
    return shapely.union_all(polygons), True


def _acquire(client, prefix, bbox, output):
    source = SOURCES[prefix]
    info = dict(official_catalog=source.official_catalog, endpoint=source.endpoint,
                layer=source.layer, bbox_crs84=list(bbox), requests=[], state="indisponivel")
    try:
        rows = _read_features(client, source, bbox, info)
        ids, geometries, repairs = [], [], 0
        aoi = shapely.box(*bbox)
        for row in rows:
            ident = row.get("id")
            if ident is None:
                ident = row.get("properties", {}).get("objectid")
            if ident is None or not row.get("geometry"):
                raise ValueError("feição sem identificador ou sem geometria")
            geom, repaired = _polygonal(shape(row["geometry"]))
            if not shapely.box(*geom.bounds).intersects(aoi):
                raise ValueError("resposta fora do recorte solicitado; verificar filtros/ordem dos eixos")
            ids.append(str(ident))
            geometries.append(geom)
            repairs += repaired
        if len(set(ids)) != len(ids):
            raise ValueError("identificadores repetidos na resposta")
        wkbs = shapely.to_wkb(geometries, output_dimension=2)
        projected = project_polygons(geometries, GEO_CRS)
        if shapely.is_missing(projected).any():
            raise ValueError("feição fora do domínio de projeção ou geometria inválida")
        tab = pa.table({"source_feature_id": pa.array(ids, type=pa.string()),
                        "geometry": pa.array(wkbs, type=pa.binary())})
        tab = tab.replace_schema_metadata({b"geo": geo_metadata(wkbs, GEO_CRS)})
        filename = f"{prefix}.parquet"
        pq.write_table(tab, output / filename, compression="zstd")
        info.update(state="disponivel", features=len(ids), repaired=repairs, file=filename,
                    geoparquet_sha256=file_hash(output / filename))
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, ElementTree.ParseError,
            shapely.errors.GEOSException) as exc:
        info["failure"] = f"{type(exc).__name__}: {exc}"
    return prefix, info


def acquire_snapshots(output, bbox, intermediate_pem=None):
    context = ssl.create_default_context()
    if hasattr(ssl, "VERIFY_X509_PARTIAL_CHAIN"):
        context.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
    if intermediate_pem is not None:
        context.load_verify_locations(cafile=intermediate_pem)
    # Hostname and chain are always verified; no redirects or retries.
    with httpx.Client(timeout=httpx.Timeout(12, connect=8), verify=context) as client:
        with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
            return dict(pool.map(lambda key: _acquire(client, key, bbox, output), SOURCES))


def _load_indices(directory, records, bbox):
    indices = {}
    for prefix, source in SOURCES.items():
        item = records.get(prefix, {})
        if item.get("state") != "disponivel" or item.get("bbox_crs84") != list(bbox):
            continue
        path = directory / f"{prefix}.parquet"
        if (
            item.get("file") != path.name or item.get("endpoint") != source.endpoint
            or item.get("layer") != source.layer or not path.is_file()
            or file_hash(path) != item.get("geoparquet_sha256")
        ):
            raise ValueError(f"Proveniência ou integridade inválida: {prefix}")
        table = pq.read_table(path)
        ids = table["source_feature_id"].to_pylist()
        projected = project_polygons(
            shapely.from_wkb(table["geometry"].to_pylist()), read_geoparquet_crs(table.schema)
        )
        if len(ids) != item["features"] or len(set(ids)) != len(ids) or shapely.is_missing(projected).any():
            raise ValueError(f"Snapshot incongruente: {prefix}")
        indices[prefix] = PolygonIndex(projected, ids)
    return indices


def _read_car(path, bbox):
    if not path.is_file():
        raise ValueError("--car deve apontar para um arquivo GeoParquet existente")
    dataset = ds.dataset(path, format="parquet")
    crs = read_geoparquet_crs(dataset.schema)
    if crs.to_epsg() not in (4326, 4674) and crs.to_string() != GEO_CRS:
        raise ValueError("O piloto espera CAR com bbox lon/lat em CRS84, WGS84 ou SIRGAS 2000")
    columns = ["cod_imovel", "geoid", "uf", "tipo_imovel", "status_imovel", "m_fiscal", "condicao", "geometry"]
    x0, y0, x1, y1 = bbox
    # Includes polygons crossing the AOI edge as overlap candidates. Emit only contained queries.
    x, y, X, Y = (ds.field(key) for key in ("xmin", "ymin", "xmax", "ymax"))
    filt = (x <= x1) & (X >= x0) & (y <= y1) & (Y >= y0)
    table = dataset.head(MAX_CAR_ROWS + 1, columns=columns, filter=filt, batch_size=4096)
    if table.num_rows > MAX_CAR_ROWS:
        raise ValueError(f"Recorte excede {MAX_CAR_ROWS} linhas CAR; reduza --bbox")
    frame = table.to_pandas().drop_duplicates(ignore_index=True)
    geoms = shapely.from_wkb(frame["geometry"].tolist(), on_invalid="ignore")
    bounds = shapely.bounds(geoms)
    contained = (
        (bounds[:, 0] >= x0) & (bounds[:, 1] >= y0)
        & (bounds[:, 2] <= x1) & (bounds[:, 3] <= y1)
    )
    ambiguous = frame["cod_imovel"].duplicated(keep=False).to_numpy()
    missing = frame["cod_imovel"].fillna("").eq("").to_numpy()
    exclusions = {
        "duplicate_rows_removed": table.num_rows - len(frame),
        "contained_ambiguous_rows": int((contained & ambiguous & ~missing).sum()),
        "contained_unidentified_rows": int((contained & missing).sum()),
    }
    queries = contained & ~ambiguous & ~missing
    if not queries.any():
        raise ValueError("Nenhum imóvel CAR identificado (não ambíguo) integralmente contido no recorte")
    return frame, geoms, crs, queries, exclusions


def run_pilot(car, bbox, output, *, fetch=False, snapshots=None, intermediate_pem=None):
    # Fetch only after local input and processing bounds are verified.
    if fetch and snapshots is not None:
        raise ValueError("Use fetch ou snapshots, não ambos")
    x0, y0, x1, y1 = bbox
    if not (-75 <= x0 < x1 <= -30 and -35 <= y0 < y1 <= 7 and x1-x0 <= 2 and y1-y0 <= 2):
        raise ValueError("Recorte piloto limitado a 2° × 2° no domínio lon/lat do Brasil")
    df, geoms, crs, contained, exclusions = _read_car(car, bbox)
    output.mkdir(parents=True, exist_ok=False)
    if fetch:
        records = acquire_snapshots(output, bbox, intermediate_pem)
        snapshot_dir = output
    elif snapshots is not None:
        records = json.loads((snapshots / "manifest.json").read_text())["sources"]
        snapshot_dir = snapshots
    else:
        records = {}
        snapshot_dir = output
    indices = _load_indices(snapshot_dir, records, bbox)
    if snapshots is not None:
        for prefix in indices:
            name = f"{prefix}.parquet"
            shutil.copyfile(snapshot_dir / name, output / name)
    projected = project_polygons(geoms, crs)
    df["geom_valid"] = ~shapely.is_missing(projected)
    # Only contained IRU are queried, but all eligible candidates intersecting the AOI are indexed.
    add_cadastral(df, projected, queries=contained)
    out = df.loc[contained].copy()
    for prefix in ENV_PREFIXES:
        index = indices.get(prefix)
        item = records.get(prefix, {})
        reason = "snapshot_fora_do_recorte" if item.get("state") == "disponivel" else "snapshot_indisponivel"
        assessments = [index.compare(g) if index is not None else unknown(reason) for g in projected[contained]]
        write_metrics(out, prefix, assessments)
    add_pre_screening(out)
    out_table = pa.Table.from_pandas(out, preserve_index=False)
    out_table = out_table.replace_schema_metadata({
        b"geo": geo_metadata(out["geometry"].tolist(), crs), b"car_zeroload_screening": b"1",
    })
    assessment_file = output / "assessment.parquet"
    pq.write_table(out_table, assessment_file, compression="zstd")
    manifest = {
        "schema_version": 1, "generated_at_utc": utc_now(), "bbox_crs84": list(bbox),
        "car": {"file": str(car), "crs": crs.to_string(), "sha256": file_hash(car),
                "ufs": sorted(df["uf"].dropna().unique().tolist()), "candidate_rows": len(df),
                "valid_candidate_rows": int(df["geom_valid"].sum()), "emitted_rows": len(out), **exclusions},
        "assessment": {"file": assessment_file.name, "sha256": file_hash(assessment_file)},
        "area": {"crs": AREA_CRS.to_string(), "min_pair_area_m2_exclusive": MIN_AREA_M2},
        "iru_ate_4_mf_count": int(out["iru_ate_4_mf"].sum()),
        "iru_count": int(out["tipo_imovel"].eq("IRU").sum()),
        "states": {p: out[f"{p}_status"].value_counts().to_dict() for p in CAR_PREFIXES + ENV_PREFIXES},
        "pre_triagem": out["pre_triagem_status"].value_counts().to_dict(),
        "sources": records,
    }
    if intermediate_pem is not None:
        manifest["tls_intermediates_sha256"] = file_hash(intermediate_pem)
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--car", required=True, type=Path, help="GeoParquet CAR normalizado, somente leitura")
    parser.add_argument("--bbox", nargs=4, required=True, type=float, metavar=("OESTE", "SUL", "LESTE", "NORTE"))
    parser.add_argument("--output", required=True, type=Path, help="Diretório novo, sem sobrescrita")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--fetch", action="store_true", help="Consulta as três fontes oficiais")
    source.add_argument("--snapshots", type=Path, help="Reusa snapshots locais com manifest.json, sem rede")
    parser.add_argument("--ca-intermediates", type=Path, help="Cadeia PEM complementar; não desativa validação TLS")
    args = parser.parse_args()
    if args.ca_intermediates is not None and not args.fetch:
        parser.error("--ca-intermediates requer --fetch")
    manifest = run_pilot(args.car, args.bbox, args.output, fetch=args.fetch,
                         snapshots=args.snapshots, intermediate_pem=args.ca_intermediates)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
