"""IDs publicados (v1) e algoritmo candidato v2; sem migração implícita."""

from __future__ import annotations

import hashlib
import re

from shapely import from_wkb, normalize, to_wkb

from sicar_datahub.engine.storage import UF_NAMES


_PUBLISHED = re.compile(r"GEOID-BR-([A-Z]{2})-([0-9A-F]{16})")


def published_geoid(value: str) -> str | None:
    """Normalização de borda para o identificador já armazenado no snapshot."""
    key = value.strip().upper()
    match = _PUBLISHED.fullmatch(key)
    return key if match and match[1] in UF_NAMES else None


def canonical_geoid_v2(value: bytes, uf: str) -> str:
    """Candidato v2, não publicado: WKB poligonal 2D normalizado em SIRGAS 2000 lon/lat.

    A canonicalização ordena partes/anéis/vértices iniciais; não arredonda nem
    identifica polígonos topologicamente equivalentes com vértices diferentes.
    """
    code = uf.strip().upper()
    if code not in UF_NAMES:
        raise ValueError("UF inválida")
    geom = from_wkb(value)
    if geom is None or geom.is_empty or not geom.is_valid or geom.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("GeoID v2 requer uma geometria poligonal válida em SIRGAS 2000")
    canonical = to_wkb(normalize(geom), byte_order=1, output_dimension=2, flavor="iso")
    digest = hashlib.sha256(b"CAR-GeoID:v2:EPSG4674:lonlat\0" + canonical).hexdigest().upper()
    return f"GEOID-V2-BR-{code}-{digest[:32]}"
