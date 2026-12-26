"""Exportador e Validador Estrito EUDR TRACES NT (RFC 7946 / EPSG:4326).

Garante conformidade técnica do GeoJSON submetido ao sistema europeu TRACES NT:
- Reprojeção/normalização garantida para EPSG:4326 (lon, lat);
- Coordenadas serializadas com >= 6 casas decimais;
- Polygon/MultiPolygon obrigatório para area_ha > 4.0; Point permitido apenas <= 4.0 ha;
- Anéis fechados, orientação RFC 7946 (exterior anti-horário / furos horários),
  sem auto-interseção (make_valid + is_valid);
- Propriedade Area obrigatoriamente numérica (float), nunca string, + ProducerCountry;
- Chunking automático sob o teto de 25 MB por DDS.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from typing import Any

import shapely
from pyproj import CRS, Transformer
from shapely import force_2d, from_wkb, from_wkt, make_valid
from shapely.geometry import MultiPolygon, Point, Polygon, mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.geometry.polygon import orient


TRACES_MAX_DDS_BYTES = 25 * 1024 * 1024
TRACES_POLYGON_THRESHOLD_HA = 4.0
TRACES_MIN_COORD_DECIMALS = 6

_ISO2_RE = re.compile(r"^[A-Z]{2}$")
_NUM_TOKEN_RE = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
_COORD_KEY_RE = re.compile(r'"coordinates"\s*:\s*\[')


@dataclass
class TracesValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    byte_size: int = 0
    feature_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "byte_size": self.byte_size,
            "feature_count": self.feature_count,
        }


def _signed_ring_area(ring: list[list[float]]) -> float:
    """Área assinada (Shoelace) em lon/lat: > 0 indica anti-horário (CCW), < 0 horário (CW)."""
    area2 = 0.0
    for i in range(len(ring) - 1):
        x1, y1 = float(ring[i][0]), float(ring[i][1])
        x2, y2 = float(ring[i + 1][0]), float(ring[i + 1][1])
        area2 += (x1 * y2) - (x2 * y1)
    return 0.5 * area2


def _parse_geometry(geom_input: Any) -> BaseGeometry:
    if isinstance(geom_input, BaseGeometry):
        return geom_input
    if isinstance(geom_input, (bytes, bytearray, memoryview)):
        return from_wkb(bytes(geom_input))
    if isinstance(geom_input, str):
        stripped = geom_input.strip()
        if stripped.startswith("{"):
            return shape(json.loads(stripped))
        return from_wkt(stripped)
    if isinstance(geom_input, dict):
        if geom_input.get("type") == "Feature" and isinstance(geom_input.get("geometry"), dict):
            return shape(geom_input["geometry"])
        return shape(geom_input)
    raise TypeError(f"Tipo de geometria não suportado: {type(geom_input).__name__}")


def _extract_polygonal(geom: BaseGeometry) -> BaseGeometry:
    if geom.geom_type in {"Polygon", "MultiPolygon"}:
        return geom
    if geom.geom_type == "GeometryCollection":
        polys: list[Polygon] = []
        for part in geom.geoms:
            if part.geom_type == "Polygon" and not part.is_empty:
                polys.append(part)
            elif part.geom_type == "MultiPolygon" and not part.is_empty:
                polys.extend(p for p in part.geoms if not p.is_empty)
        if len(polys) == 1:
            return polys[0]
        if len(polys) > 1:
            return MultiPolygon(polys)
    return geom


def _round_coords_geom(geom: BaseGeometry, precision: int) -> BaseGeometry:
    def _round_xy(coords):
        return coords.round(precision)

    return shapely.transform(geom, _round_xy)


def _orient_rfc7946(geom: BaseGeometry) -> BaseGeometry:
    if geom.geom_type == "Polygon":
        return orient(geom, sign=1.0)
    if geom.geom_type == "MultiPolygon":
        return MultiPolygon([orient(poly, sign=1.0) for poly in geom.geoms])
    return geom


def _geom_to_geojson_lists(geom: BaseGeometry, precision: int) -> dict[str, Any]:
    raw = mapping(geom)

    def _clean(obj: Any) -> Any:
        if isinstance(obj, tuple):
            return [_clean(v) for v in obj]
        if isinstance(obj, list):
            return [_clean(v) for v in obj]
        if isinstance(obj, float):
            return round(obj, precision)
        return obj

    out = {"type": raw["type"], "coordinates": _clean(raw["coordinates"])}
    # Garante fechamento explícito de todos os anéis
    if out["type"] == "Polygon":
        for ring in out["coordinates"]:
            if ring and ring[0] != ring[-1]:
                ring.append(list(ring[0]))
    elif out["type"] == "MultiPolygon":
        for poly in out["coordinates"]:
            for ring in poly:
                if ring and ring[0] != ring[-1]:
                    ring.append(list(ring[0]))
    return out


def normalize_geometry_to_epsg4326(
    geom_input: Any,
    *,
    source_crs: str = "EPSG:4674",
    area_ha: float | None = None,
    repair: bool = True,
    precision: int = TRACES_MIN_COORD_DECIMALS,
) -> BaseGeometry:
    """Reprojeta para EPSG:4326, corrige topologia e aplica orientação RFC 7946."""
    if precision < TRACES_MIN_COORD_DECIMALS:
        raise ValueError(f"precision deve ser >= {TRACES_MIN_COORD_DECIMALS} para TRACES NT")

    geom = force_2d(_parse_geometry(geom_input))
    if geom is None or geom.is_empty:
        raise ValueError("Geometria vazia não é válida para TRACES NT")

    src = CRS.from_user_input(source_crs)
    dst = CRS.from_epsg(4326)
    if src != dst:
        transformer = Transformer.from_crs(src, dst, always_xy=True)

        def _reproj(coords):
            xs, ys = transformer.transform(coords[:, 0], coords[:, 1])
            coords[:, 0] = xs
            coords[:, 1] = ys
            return coords

        geom = shapely.transform(geom, _reproj)

    if repair and not geom.is_valid:
        geom = make_valid(geom)

    if area_ha is not None and area_ha > TRACES_POLYGON_THRESHOLD_HA:
        geom = _extract_polygonal(geom)
        if geom.geom_type not in {"Polygon", "MultiPolygon"}:
            raise ValueError(
                f"Imóveis com área > {TRACES_POLYGON_THRESHOLD_HA} ha exigem Polygon/MultiPolygon "
                f"no TRACES NT (recebido: {geom.geom_type})."
            )
    else:
        if geom.geom_type == "GeometryCollection":
            geom = _extract_polygonal(geom)
        if geom.geom_type not in {"Point", "Polygon", "MultiPolygon"}:
            raise ValueError(
                f"Tipo de geometria não aceito no TRACES NT: {geom.geom_type}"
            )

    geom = _round_coords_geom(geom, precision)
    if repair and not geom.is_valid:
        geom = _extract_polygonal(make_valid(geom))
    if not geom.is_valid or geom.is_empty:
        raise ValueError("Geometria permanece inválida após normalização para TRACES NT")

    geom = _orient_rfc7946(geom)
    minx, miny, maxx, maxy = geom.bounds
    if not (-180.0 <= minx <= maxx <= 180.0 and -90.0 <= miny <= maxy <= 90.0):
        raise ValueError(
            f"Coordenadas fora dos limites EPSG:4326: bbox=({minx}, {miny}, {maxx}, {maxy})"
        )
    return geom


def build_traces_nt_feature(
    geometry: Any,
    *,
    area_ha: float,
    cod_imovel: str | None = None,
    geoid: str | None = None,
    producer_country: str = "BR",
    producer_name: str | None = None,
    source_crs: str = "EPSG:4674",
    extra_properties: dict[str, Any] | None = None,
    repair: bool = True,
    precision: int = TRACES_MIN_COORD_DECIMALS,
) -> dict[str, Any]:
    """Constrói uma Feature GeoJSON estritamente compatível com EUDR TRACES NT."""
    if isinstance(area_ha, bool) or not isinstance(area_ha, (int, float)):
        raise ValueError("area_ha deve ser numérico (float), nunca string ou booleano")
    area_val = float(area_ha)
    if not math.isfinite(area_val) or area_val <= 0:
        raise ValueError("area_ha deve ser um número finito positivo")

    country = str(producer_country).strip().upper()
    if not _ISO2_RE.fullmatch(country):
        raise ValueError(f"ProducerCountry inválido (esperado ISO-3166-1 alpha-2): '{producer_country}'")

    norm_geom = normalize_geometry_to_epsg4326(
        geometry,
        source_crs=source_crs,
        area_ha=area_val,
        repair=repair,
        precision=precision,
    )
    geojson_geom = _geom_to_geojson_lists(norm_geom, precision)

    props: dict[str, Any] = {}
    if extra_properties:
        for k, v in extra_properties.items():
            if k not in {"Area", "ProducerCountry"}:
                props[k] = v
    if cod_imovel:
        props["ProductionPlace"] = str(cod_imovel)
    if geoid:
        props["GeoID"] = str(geoid)
    if producer_name:
        props["ProducerName"] = str(producer_name)
    props["ProducerCountry"] = country
    props["Area"] = round(area_val, 4)

    feature: dict[str, Any] = {
        "type": "Feature",
        "geometry": geojson_geom,
        "properties": props,
    }
    if cod_imovel:
        feature["id"] = str(cod_imovel)
    return feature


def _format_coord_number(value: float | int, min_decimals: int) -> str:
    val = float(value)
    if not math.isfinite(val):
        raise ValueError(f"Coordenada não finita: {value}")
    # Preserva precisão adicional se > min_decimals, garantindo no mínimo min_decimals casas.
    candidate = f"{val:.8f}".rstrip("0")
    if "." not in candidate:
        candidate += "."
    frac = candidate.split(".", 1)[1]
    if len(frac) < min_decimals:
        return f"{val:.{min_decimals}f}"
    return candidate


def _serialize_coords(node: Any, min_decimals: int) -> str:
    if isinstance(node, (int, float)) and not isinstance(node, bool):
        return _format_coord_number(node, min_decimals)
    if isinstance(node, (list, tuple)):
        return "[" + ",".join(_serialize_coords(child, min_decimals) for child in node) + "]"
    raise TypeError(f"Elemento inválido em coordinates: {type(node).__name__}")


def _serialize_geometry(geom: dict[str, Any], min_decimals: int) -> str:
    gtype = json.dumps(geom["type"], ensure_ascii=False)
    coords = _serialize_coords(geom["coordinates"], min_decimals)
    return f'{{"type":{gtype},"coordinates":{coords}}}'


def _serialize_feature(feature: dict[str, Any], min_decimals: int) -> str:
    parts = ['"type":"Feature"']
    if "id" in feature and feature["id"] is not None:
        parts.append(f'"id":{json.dumps(feature["id"], ensure_ascii=False)}')
    geom = feature.get("geometry")
    if geom is None:
        parts.append('"geometry":null')
    else:
        parts.append(f'"geometry":{_serialize_geometry(geom, min_decimals)}')
    props = feature.get("properties")
    parts.append(f'"properties":{json.dumps(props if props is not None else {}, ensure_ascii=False, separators=(",", ":"))}')
    return "{" + ",".join(parts) + "}"


def serialize_traces_nt_geojson(
    payload: dict[str, Any],
    *,
    min_decimals: int = TRACES_MIN_COORD_DECIMALS,
) -> bytes:
    """Serializa Feature ou FeatureCollection com >= 6 casas decimais em todas as coordenadas."""
    ptype = payload.get("type")
    if ptype == "Feature":
        return _serialize_feature(payload, min_decimals).encode("utf-8")
    if ptype == "FeatureCollection":
        features = payload.get("features") or []
        serialized_feats = ",".join(_serialize_feature(f, min_decimals) for f in features)
        extra_fields = []
        for key, val in payload.items():
            if key in {"type", "features"}:
                continue
            extra_fields.append(
                f"{json.dumps(key, ensure_ascii=False)}:{json.dumps(val, ensure_ascii=False, separators=(',', ':'))}"
            )
        prefix = ['"type":"FeatureCollection"', *extra_fields, f'"features":[{serialized_feats}]']
        return ("{" + ",".join(prefix) + "}").encode("utf-8")
    raise ValueError(f"Objeto GeoJSON não suportado para serialização TRACES NT: {ptype}")


def _validate_ring_coords(
    ring: Any,
    *,
    is_exterior: bool,
    errors: list[str],
    ctx: str,
) -> None:
    if not isinstance(ring, list) or len(ring) < 4:
        errors.append(f"{ctx}: anel deve conter pelo menos 4 posições")
        return
    for idx, pt in enumerate(ring):
        if (
            not isinstance(pt, list)
            or len(pt) < 2
            or isinstance(pt[0], bool)
            or isinstance(pt[1], bool)
            or not isinstance(pt[0], (int, float))
            or not isinstance(pt[1], (int, float))
        ):
            errors.append(f"{ctx}: posição {idx} inválida")
            return
        lon, lat = float(pt[0]), float(pt[1])
        if not (math.isfinite(lon) and math.isfinite(lat)):
            errors.append(f"{ctx}: coordenada não finita na posição {idx}")
            return
        if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
            errors.append(
                f"{ctx}: coordenada [{lon}, {lat}] fora dos limites EPSG:4326"
            )
            return
    if ring[0][:2] != ring[-1][:2]:
        errors.append(f"{ctx}: anel não está fechado (primeiro vértice != último vértice)")
        return
    signed = _signed_ring_area(ring)
    if is_exterior and signed <= 0:
        errors.append(f"{ctx}: anel exterior deve ser anti-horário (CCW, RFC 7946)")
    elif not is_exterior and signed >= 0:
        errors.append(f"{ctx}: anel interior (furo) deve ser horário (CW, RFC 7946)")


def validate_traces_nt_feature(feature: dict[str, Any]) -> TracesValidationResult:
    """Valida estritamente uma Feature GeoJSON contra as regras EUDR TRACES NT."""
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(feature, dict) or feature.get("type") != "Feature":
        return TracesValidationResult(valid=False, errors=["Objeto não é uma Feature GeoJSON válida"], feature_count=0)

    if "crs" in feature and feature["crs"] is not None:
        errors.append("Membro legado 'crs' não é permitido no GeoJSON RFC 7946 / EPSG:4326")

    props = feature.get("properties")
    area_val: float | None = None
    if not isinstance(props, dict):
        errors.append("Feature sem objeto 'properties'")
    else:
        raw_area = props.get("Area")
        if raw_area is None:
            errors.append("Propriedade obrigatória 'Area' ausente")
        elif isinstance(raw_area, bool) or not isinstance(raw_area, (int, float)):
            errors.append(
                f"Propriedade 'Area' deve ser numérica (float), não {type(raw_area).__name__}"
            )
        elif not math.isfinite(float(raw_area)) or float(raw_area) <= 0:
            errors.append("Propriedade 'Area' deve ser um número finito positivo")
        else:
            area_val = float(raw_area)

        country = props.get("ProducerCountry")
        if not isinstance(country, str) or not _ISO2_RE.fullmatch(country):
            errors.append("Propriedade 'ProducerCountry' deve ser código ISO-3166-1 alpha-2 maiúsculo (ex: 'BR')")

    geom = feature.get("geometry")
    if not isinstance(geom, dict):
        errors.append("Feature sem geometria válida")
    else:
        if "crs" in geom and geom["crs"] is not None:
            errors.append("Membro legado 'crs' não é permitido na geometria RFC 7946")
        gtype = geom.get("type")
        coords = geom.get("coordinates")

        if gtype not in {"Point", "Polygon", "MultiPolygon"}:
            errors.append(f"Tipo de geometria '{gtype}' não aceito pelo TRACES NT")
        else:
            if area_val is not None and area_val > TRACES_POLYGON_THRESHOLD_HA and gtype == "Point":
                errors.append(
                    f"Geometria Point proibida para área > {TRACES_POLYGON_THRESHOLD_HA} ha "
                    f"(Area={area_val} ha exige Polygon/MultiPolygon)"
                )

            if gtype == "Point":
                if (
                    not isinstance(coords, list)
                    or len(coords) < 2
                    or isinstance(coords[0], bool)
                    or isinstance(coords[1], bool)
                    or not isinstance(coords[0], (int, float))
                    or not isinstance(coords[1], (int, float))
                ):
                    errors.append("Point com coordenadas inválidas")
                else:
                    lon, lat = float(coords[0]), float(coords[1])
                    if not (-180.0 <= lon <= 180.0 and -90.0 <= lat <= 90.0):
                        errors.append(f"Point [{lon}, {lat}] fora dos limites EPSG:4326")
            elif gtype == "Polygon":
                if not isinstance(coords, list) or not coords:
                    errors.append("Polygon sem anéis")
                else:
                    for r_idx, ring in enumerate(coords):
                        _validate_ring_coords(
                            ring,
                            is_exterior=(r_idx == 0),
                            errors=errors,
                            ctx=f"Polygon.ring[{r_idx}]",
                        )
            elif gtype == "MultiPolygon":
                if not isinstance(coords, list) or not coords:
                    errors.append("MultiPolygon vazio")
                else:
                    for p_idx, poly in enumerate(coords):
                        if not isinstance(poly, list) or not poly:
                            errors.append(f"MultiPolygon[{p_idx}] sem anéis")
                            continue
                        for r_idx, ring in enumerate(poly):
                            _validate_ring_coords(
                                ring,
                                is_exterior=(r_idx == 0),
                                errors=errors,
                                ctx=f"MultiPolygon[{p_idx}].ring[{r_idx}]",
                            )

            # Verificação topológica (auto-interseções / validade OGC)
            if not errors:
                try:
                    shp = shape(geom)
                    if shp.is_empty:
                        errors.append("Geometria vazia")
                    elif not shp.is_valid:
                        errors.append(f"Geometria inválida (ex.: auto-interseção): {shapely.is_valid_reason(shp)}")
                except Exception as exc:
                    errors.append(f"Falha ao construir geometria topológica: {exc}")

    return TracesValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        feature_count=1,
    )


def _extract_coordinate_blocks(raw_text: str) -> list[str]:
    blocks: list[str] = []
    pos = 0
    while True:
        match = _COORD_KEY_RE.search(raw_text, pos)
        if not match:
            break
        start = match.end() - 1  # posição do '[' inicial
        depth = 0
        idx = start
        n = len(raw_text)
        while idx < n:
            ch = raw_text[idx]
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    blocks.append(raw_text[start : idx + 1])
                    pos = idx + 1
                    break
            idx += 1
        else:
            break
    return blocks


def _check_raw_coordinate_decimals(raw_text: str, min_decimals: int) -> list[str]:
    errors: list[str] = []
    blocks = _extract_coordinate_blocks(raw_text)
    if not blocks:
        return errors
    for b_idx, block in enumerate(blocks):
        for token in _NUM_TOKEN_RE.findall(block):
            if "e" in token.lower():
                errors.append(
                    f"Coordenada em notação científica não recomendada no bloco {b_idx}: {token}"
                )
                break
            if "." not in token or len(token.split(".", 1)[1]) < min_decimals:
                errors.append(
                    f"Coordenada com menos de {min_decimals} casas decimais no bloco {b_idx}: '{token}'"
                )
                break
    return errors


def validate_traces_nt_geojson(
    payload: dict[str, Any] | str | bytes,
    *,
    max_bytes: int = TRACES_MAX_DDS_BYTES,
    min_decimals: int = TRACES_MIN_COORD_DECIMALS,
) -> TracesValidationResult:
    """Valida FeatureCollection (dict ou bytes/str JSON) para submissão TRACES NT."""
    errors: list[str] = []
    warnings: list[str] = []
    raw_bytes: bytes | None = None
    raw_text: str | None = None

    if isinstance(payload, (bytes, bytearray)):
        raw_bytes = bytes(payload)
        raw_text = raw_bytes.decode("utf-8")
        obj = json.loads(raw_text)
    elif isinstance(payload, str):
        raw_text = payload
        raw_bytes = payload.encode("utf-8")
        obj = json.loads(raw_text)
    elif isinstance(payload, dict):
        obj = payload
    else:
        return TracesValidationResult(valid=False, errors=["Payload deve ser dict, str ou bytes"])

    if not isinstance(obj, dict) or obj.get("type") != "FeatureCollection":
        return TracesValidationResult(valid=False, errors=["Raiz deve ser uma FeatureCollection GeoJSON"])

    if "crs" in obj and obj["crs"] is not None:
        errors.append("Membro legado 'crs' não é permitido na FeatureCollection RFC 7946")

    features = obj.get("features")
    if not isinstance(features, list):
        return TracesValidationResult(valid=False, errors=["Campo 'features' deve ser uma lista"])

    if raw_text is not None:
        errors.extend(_check_raw_coordinate_decimals(raw_text, min_decimals))

    for idx, feat in enumerate(features):
        res = validate_traces_nt_feature(feat)
        for err in res.errors:
            errors.append(f"features[{idx}]: {err}")
        warnings.extend(res.warnings)

    if raw_bytes is None:
        try:
            raw_bytes = serialize_traces_nt_geojson(obj, min_decimals=min_decimals)
        except Exception:
            raw_bytes = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    byte_size = len(raw_bytes)
    if byte_size > max_bytes:
        errors.append(
            f"Tamanho do GeoJSON ({byte_size} bytes) excede o teto TRACES NT ({max_bytes} bytes)"
        )

    return TracesValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        byte_size=byte_size,
        feature_count=len(features),
    )


def chunk_traces_nt_features(
    features: list[dict[str, Any]],
    *,
    max_bytes: int = TRACES_MAX_DDS_BYTES,
    min_decimals: int = TRACES_MIN_COORD_DECIMALS,
    validate_each: bool = True,
    filename_prefix: str = "traces_nt_part",
) -> list[dict[str, Any]]:
    """Particiona features em FeatureCollections válidas <= max_bytes (padrão 25 MB/DDS)."""
    if max_bytes <= 64:
        raise ValueError("max_bytes deve ser suficiente para conter o envelope FeatureCollection")

    if not features:
        empty_fc = {"type": "FeatureCollection", "features": []}
        empty_bytes = serialize_traces_nt_geojson(empty_fc, min_decimals=min_decimals)
        return [{
            "part_number": 1,
            "total_parts": 1,
            "filename": f"{filename_prefix}_001.geojson",
            "byte_size": len(empty_bytes),
            "feature_count": 0,
            "sha256": hashlib.sha256(empty_bytes).hexdigest(),
            "geojson": empty_fc,
            "geojson_bytes": empty_bytes,
        }]

    envelope_overhead = len(b'{"type":"FeatureCollection","features":[]}')
    serialized_items: list[tuple[dict[str, Any], bytes]] = []
    for idx, feat in enumerate(features):
        if validate_each:
            vres = validate_traces_nt_feature(feat)
            if not vres.valid:
                raise ValueError(f"Feature[{idx}] inválida para TRACES NT: {'; '.join(vres.errors)}")
        feat_bytes = _serialize_feature(feat, min_decimals).encode("utf-8")
        if envelope_overhead + len(feat_bytes) > max_bytes:
            raise ValueError(
                f"Feature[{idx}] isolada ({envelope_overhead + len(feat_bytes)} bytes) "
                f"excede o limite de {max_bytes} bytes por DDS"
            )
        serialized_items.append((feat, feat_bytes))

    grouped: list[list[tuple[dict[str, Any], bytes]]] = []
    current_group: list[tuple[dict[str, Any], bytes]] = []
    current_size = envelope_overhead

    for item in serialized_items:
        add_size = len(item[1]) + (1 if current_group else 0)
        if current_group and current_size + add_size > max_bytes:
            grouped.append(current_group)
            current_group = [item]
            current_size = envelope_overhead + len(item[1])
        else:
            current_group.append(item)
            current_size += add_size
    if current_group:
        grouped.append(current_group)

    total_parts = len(grouped)
    chunks: list[dict[str, Any]] = []
    for part_idx, group in enumerate(grouped, start=1):
        feats = [g[0] for g in group]
        fc_bytes = (
            b'{"type":"FeatureCollection","features":['
            + b",".join(g[1] for g in group)
            + b"]}"
        )
        assert len(fc_bytes) <= max_bytes
        chunks.append({
            "part_number": part_idx,
            "total_parts": total_parts,
            "filename": f"{filename_prefix}_{part_idx:03d}.geojson",
            "byte_size": len(fc_bytes),
            "feature_count": len(feats),
            "sha256": hashlib.sha256(fc_bytes).hexdigest(),
            "geojson": {"type": "FeatureCollection", "features": feats},
            "geojson_bytes": fc_bytes,
        })
    return chunks
