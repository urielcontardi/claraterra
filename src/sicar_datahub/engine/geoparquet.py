"""Metadados GeoParquet do recorte público em SIRGAS 2000."""

import json

import pyarrow as pa
from shapely import from_wkb


# EPSG:4674 PROJJSON. GeoParquet WKB usa sempre x/y (lon/lat), mesmo
# quando a definição EPSG prescreve a ordem oficial latitude/longitude.
SIRGAS_2000 = {
    "$schema": "https://proj.org/schemas/v0.7/projjson.schema.json",
    "type": "GeographicCRS",
    "name": "SIRGAS 2000",
    "datum": {
        "type": "GeodeticReferenceFrame",
        "name": "Sistema de Referencia Geocentrico para las AmericaS 2000",
        "ellipsoid": {"name": "GRS 1980", "semi_major_axis": 6378137, "inverse_flattening": 298.257222101},
    },
    "coordinate_system": {
        "subtype": "ellipsoidal",
        "axis": [
            {"name": "Geodetic latitude", "abbreviation": "Lat", "direction": "north", "unit": "degree"},
            {"name": "Geodetic longitude", "abbreviation": "Lon", "direction": "east", "unit": "degree"},
        ],
    },
    "id": {"authority": "EPSG", "code": 4674},
}


def attach_geo_metadata(table: pa.Table) -> pa.Table:
    geometry_types = set()
    for geom in from_wkb(table["geometry"].to_numpy(), on_invalid="ignore"):
        if geom is not None:
            geometry_types.add(geom.geom_type + (" Z" if geom.has_z else ""))
    geo = {
        "version": "1.1.0",
        "primary_column": "geometry",
        "columns": {"geometry": {
            "encoding": "WKB",
            "geometry_types": sorted(geometry_types),
            "crs": SIRGAS_2000,
        }},
    }
    return table.replace_schema_metadata({**(table.schema.metadata or {}), b"geo": json.dumps(geo).encode()})
