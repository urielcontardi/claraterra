from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("CAR_DATA_DIR", str(BASE_DIR / "data")))
LAKEHOUSE_DIR = DATA_DIR / "lakehouse"
ENRICHED_DIR = DATA_DIR / "enriched"
BENCHMARKS_DIR = DATA_DIR / "benchmarks"
WEB_DIR = Path(__file__).resolve().parent / "web"

SICAR_WFS_URL = os.getenv(
    "SICAR_WFS_URL",
    "https://geoserver.car.gov.br/geoserver/sicar/wfs",
)

LGPD_AUDIT_LOG = DATA_DIR / "lgpd_audit_v2.jsonl"
APP_VERSION = "1.0.0"
APP_TITLE = "CAR-ZeroLoad — Motor Cloud-Native, Passaporte GeoID ESG e Observabilidade do SICAR"
