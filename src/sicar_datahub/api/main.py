"""Aplicação principal FastAPI — CAR-ZeroLoad (InovaCAR Desafio 3)."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from sicar_datahub.api.routes_data import router as data_router
from sicar_datahub.api.routes_intel import router as intel_router
from sicar_datahub.api.routes_ogc import router as ogc_router
from sicar_datahub.config import APP_TITLE, APP_VERSION, LGPD_AUDIT_LOG, WEB_DIR

app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=(
        "Módulo Cloud-Native Geospatial (GPL-3.0) plug-and-play para o ecossistema "
        "RER-DSP / SICAR: GeoParquet + DuckDB Spatial + OGC API Features + Passaporte GeoID ESG "
        "+ Dashboard Linha do Tempo de Gargalos + NL-to-Spatial-SQL + Hub de Conhecimento."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def lgpd_and_perf_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    response.headers["X-CAR-ZeroLoad-Version"] = APP_VERSION
    response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
    response.headers["X-LGPD-Personal-Data"] = "none"
    response.headers["X-Interoperability-Standard"] = "e-PING; OGC-API-Features-1.0; ISO-19157"

    if request.url.path.startswith(("/api/", "/ogc")):
        try:
            LGPD_AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
            ip_hash = hashlib.sha256(
                (request.client.host if request.client else "local").encode("utf-8")
            ).hexdigest()[:12]
            entry = {
                "ts": datetime.now(timezone.utc).isoformat(),
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "latency_ms": elapsed_ms,
                "client_hash": ip_hash,
                "personal_data_exposed": False,
            }
            with LGPD_AUDIT_LOG.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")
        except Exception:
            pass
    return response


app.include_router(data_router)
app.include_router(ogc_router)
app.include_router(intel_router)


@app.get("/health", tags=["Sistema"])
def health() -> JSONResponse:
    return JSONResponse(
        {
            "status": "ok",
            "service": "car-zeroload",
            "version": APP_VERSION,
            "license": "GPL-3.0",
            "rer_dsp_compatible": True,
        }
    )


if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")
