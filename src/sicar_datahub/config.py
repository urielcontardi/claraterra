from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("CAR_DATA_DIR", str(BASE_DIR / "data")))
LAKEHOUSE_DIR = DATA_DIR / "lakehouse"
ENRICHED_DIR = DATA_DIR / "enriched"
BENCHMARKS_DIR = DATA_DIR / "benchmarks"
RULES_DIR = BASE_DIR / "rules"
DPG_INTERNATIONAL_DIR = DATA_DIR / "dpg_international"
TILES_DIR = DATA_DIR / "tiles"
PMTILES_FILENAME = "car_brasil.pmtiles"
OFFICIAL_PMTILES_FILENAME = "camadas_oficiais.pmtiles"
OFFICIAL_LAYERS: tuple[str, ...] = (
    "inpe_prodes",
    "ibama_embargo",
    "openasv_sinaflor",
    "icmbio_uc",
    "funai_ti",
    "incra_quilombola",
    "sfb_cnfp_b",
)
WEB_DIR = Path(__file__).resolve().parent / "web"


def resolve_pmtiles_path() -> Path:
    """Resolve o caminho do arquivo PMTiles nacional (`CAR_PMTILES_PATH` ou `DATA_DIR/tiles/car_brasil.pmtiles`)."""
    env_val = os.getenv("CAR_PMTILES_PATH")
    if env_val is not None and env_val.strip():
        return Path(env_val.strip())
    return TILES_DIR / PMTILES_FILENAME


def resolve_official_pmtiles_path() -> Path:
    """Resolve o caminho do arquivo PMTiles das 7 camadas oficiais (`CAR_OFFICIAL_PMTILES_PATH` ou `DATA_DIR/tiles/camadas_oficiais.pmtiles`)."""
    env_val = os.getenv("CAR_OFFICIAL_PMTILES_PATH")
    if env_val is not None and env_val.strip():
        return Path(env_val.strip())
    return TILES_DIR / OFFICIAL_PMTILES_FILENAME


def resolve_assessment_v2_dir() -> Path | None:
    """Resolve o diretório do sidecar nacional Assessment v2 (27 UFs x 7 camadas).

    Usa `CAR_ASSESSMENT_V2_DIR` quando definido (string vazia desabilita explicitamente);
    caso contrário, detecta automaticamente `DATA_DIR / "assessment_v2"` se `manifest_v2.json` existir.
    """
    env_val = os.getenv("CAR_ASSESSMENT_V2_DIR")
    if env_val is not None:
        cleaned = env_val.strip()
        if not cleaned:
            return None
        candidate = Path(cleaned)
        return candidate if (candidate / "manifest_v2.json").is_file() else None
    default_dir = DATA_DIR / "assessment_v2"
    return default_dir if (default_dir / "manifest_v2.json").is_file() else None


CAR_ASSESSMENT_V2_DIR: Path | None = resolve_assessment_v2_dir()

SICAR_WFS_URL = os.getenv(
    "SICAR_WFS_URL",
    "https://geoserver.car.gov.br/geoserver/sicar/wfs",
)

LGPD_AUDIT_LOG = DATA_DIR / "lgpd_audit_v2.jsonl"
APP_VERSION = "2.0.0"
APP_TITLE = "Claraterra — Acesso sub-segundo ao CAR e triagem socioambiental aberta para crédito verde (CMN) e exportação (EUDR)"
