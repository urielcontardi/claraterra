"""Teste opcional de interoperabilidade: API nativa → arquivo → PyQGIS real."""

from hashlib import sha256
import os
from pathlib import Path
import subprocess

import pytest
from test_backend_phase1 import client  # noqa: F401 — fixture sintética compartilhada


QGIS_PYTHON = os.getenv("CAR_QGIS_VALIDATION_PYTHON")


@pytest.mark.skipif(not QGIS_PYTHON, reason="Defina CAR_QGIS_VALIDATION_PYTHON (QGIS + GDAL Parquet)")
def test_qgis_geo_parquet(client, tmp_path):
    sample = {
        "all": {"uf": "AP"},
        "filtered": {
            "uf": "AP", "status_imovel": "AT", "esg_grade": "A",
            "cod_municipio_ibge": 1600303, "bbox": "-52,-1,-50,1", "limit": 2,
        },
        "empty": {"uf": "AP", "bbox": "10,10,11,11"},
    }
    exports = tmp_path / "exports"
    exports.mkdir()
    for name, filters in sample.items():
        reply = client.get("/api/v1/export", params={"format": "geoparquet", **filters})
        assert reply.status_code == 200
        assert reply.headers["content-type"] == "application/vnd.apache.parquet"
        assert reply.headers["content-disposition"] == 'attachment; filename="sicar_recorte.parquet"'
        assert int(reply.headers["x-car-zeroload-bytes"]) == len(reply.content)
        (exports / f"{name}.parquet").write_bytes(reply.content)
        print(f"{name}: {len(reply.content)} bytes; SHA-256 {sha256(reply.content).hexdigest()}")

    profile = tmp_path / "qgis-profile"
    profile.mkdir()
    result = subprocess.run(
        [QGIS_PYTHON, str(Path(__file__).with_name("qgis_check_export.py")), str(exports)],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen",
             "QGIS_CUSTOM_CONFIG_PATH": str(profile), "XDG_CONFIG_HOME": str(profile),
             "XDG_CACHE_HOME": str(profile), "XDG_DATA_HOME": str(profile)},
        check=False, capture_output=True, text=True, timeout=90,
    )
    print(result.stdout, end="")
    assert result.returncode == 0, result.stderr
