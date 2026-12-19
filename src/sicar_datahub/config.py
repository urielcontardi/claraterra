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

# Optional external OpenAI-compatible LLM (e.g. local Ollama / vLLM).
# System works 100% offline/open-source without any paid API.
OPTIONAL_LLM_URL = os.getenv("CAR_LLM_URL", "")
OPTIONAL_LLM_MODEL = os.getenv("CAR_LLM_MODEL", "")
OPTIONAL_LLM_KEY = os.getenv("CAR_LLM_API_KEY", "")

# LGPD governance defaults
LGPD_AUDIT_LOG = DATA_DIR / "lgpd_audit.jsonl"
APP_VERSION = "1.0.0"
APP_TITLE = "CAR-ZeroLoad — Motor Cloud-Native, Passaporte GeoID ESG e Observabilidade do SICAR"
