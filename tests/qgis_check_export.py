"""Executado pelo Python do runtime QGIS, não pelo venv da API."""

from math import isclose
import os
from pathlib import Path
import sys

from osgeo import gdal
from qgis.core import (
    Qgis, QgsApplication, QgsFeatureRequest, QgsGeometry, QgsRectangle, QgsVectorLayer,
    QgsWkbTypes,
)


def check(samples: Path):
    print(f"QGIS {Qgis.QGIS_VERSION}; GDAL {gdal.VersionInfo('RELEASE_NAME')}")
    gdal.UseExceptions()
    assert gdal.GetDriverByName("Parquet") is not None, "GDAL sem driver Parquet"
    refs = {
        "all": {f"AP-1600303-{n:032X}" for n in range(5)} | {"AP-1600303-TRIANGULO"},
        "filtered": {f"AP-1600303-{n:032X}" for n in range(2)},
        "empty": set(),
    }
    for name, expected in refs.items():
        source = str(samples / f"{name}.parquet")
        layer = QgsVectorLayer(source, name, "ogr")
        assert layer.isValid(), layer.error().summary()
        if expected or layer.isSpatial():
            assert layer.isSpatial() and layer.crs().authid() == "EPSG:4674"
        else:
            # Sem tipo geométrico inferível, QGIS 4.4.1 trata o vazio como
            # tabela; confirme que o CRS continua presente no arquivo.
            dataset = gdal.OpenEx(source, gdal.OF_VECTOR)
            spatial_ref = dataset.GetLayer(0).GetSpatialRef()
            assert spatial_ref is not None
            assert spatial_ref.GetAuthorityName(None) == "EPSG"
            assert spatial_ref.GetAuthorityCode(None) == "4674"
        assert layer.featureCount() == len(expected)
        features = {feature["cod_imovel"]: feature for feature in layer.getFeatures()}
        assert features.keys() == expected
        for code, feature in features.items():
            geom = feature.geometry()
            assert not geom.isNull() and not geom.isEmpty() and geom.isGeosValid()
            assert geom.wkbType() == QgsWkbTypes.Polygon
            assert feature["uf"] == "AP" and feature["cod_municipio_ibge"] == 1600303
            expected_area = 0.02 if code.endswith("TRIANGULO") else 0.04
            assert isclose(geom.area(), expected_area, abs_tol=1e-10)
            for actual, value in zip(
                (geom.boundingBox().xMinimum(), geom.boundingBox().yMinimum(),
                 geom.boundingBox().xMaximum(), geom.boundingBox().yMaximum()),
                (-51.2, 0.0, -51.0, 0.2),
            ):
                assert isclose(actual, value, abs_tol=1e-10)
        if name == "filtered":
            assert all(f["status_imovel"] == "AT" and f["esg_grade"] == "A" for f in features.values())
        if name == "all":
            selection = QgsFeatureRequest().setFilterExpression(
                "\"status_imovel\" = 'AT' AND \"esg_grade\" = 'A'"
            )
            assert {f["cod_imovel"] for f in layer.getFeatures(selection)} == {
                f"AP-1600303-{n:032X}" for n in range(3)
            }
            rect = QgsRectangle(-51.19, 0.15, -51.18, 0.18)
            box = QgsGeometry.fromRect(rect)
            assert {code for code, f in features.items() if f.geometry().intersects(box)} == expected - {
                "AP-1600303-TRIANGULO"
            }
        crs = layer.crs().authid() or "sem CRS de camada (EPSG:4674 no GDAL)"
        print(f"{name}: {layer.providerType()}, {crs}, {len(features)} feições")


if __name__ == "__main__":
    QgsApplication.setPrefixPath(os.getenv("QGIS_PREFIX_PATH", sys.prefix), True)
    app = QgsApplication([], False)
    app.initQgis()
    try:
        check(Path(sys.argv[1]))
    finally:
        app.exitQgis()
