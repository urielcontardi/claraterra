"""Aplicação principal FastAPI — Claraterra (InovaCAR Desafio 3)."""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.gzip import DEFAULT_EXCLUDED_CONTENT_TYPES
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from sicar_datahub.api.audit import AuditIdentity, append_event

from sicar_datahub.api.routes_data import router as data_router
from sicar_datahub.api.routes_intel import router as intel_router
from sicar_datahub.api.routes_ogc import router as ogc_router
from sicar_datahub.api.routes_tiles import get_tiles_status_payload, router as tiles_router
from sicar_datahub.config import APP_TITLE, APP_VERSION, LGPD_AUDIT_LOG, WEB_DIR
from sicar_datahub.engine.query import close_engine, get_engine


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.audit_identity = AuditIdentity.from_env()
    await run_in_threadpool(get_engine)
    try:
        yield
    finally:
        await run_in_threadpool(close_engine)


app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    lifespan=lifespan,
    description=(
        "Protótipo independente para consulta e exportação de recortes de snapshots cadastrais. "
        "Inclui GeoParquet, DuckDB Spatial, rotas geográficas experimentais (/ogc), GeoID legado "
        "e pré-triagem cadastral. Não é integração oficial, certificação nem parecer de crédito. "
        "A ausência de campos de CPF ou titular nas projeções públicas não implica anonimato."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "HEAD", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Accept-Ranges", "Content-Range", "Content-Length", "ETag"],
)
app.add_middleware(
    GZipMiddleware,
    minimum_size=1024,
    exclude_content_types=(*DEFAULT_EXCLUDED_CONTENT_TYPES, "application/octet-stream"),
)


@app.middleware("http")
async def lgpd_and_perf_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    response.headers["X-Claraterra-Version"] = APP_VERSION
    response.headers["X-Response-Time-Ms"] = str(elapsed_ms)
    # Nome legado; não infere ausência de dados pessoais nem conformidade.
    response.headers["X-LGPD-Personal-Data"] = "not-assessed"

    if request.url.path.startswith(("/api/", "/ogc")):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "method": request.method,
            "route": getattr(request.scope.get("route"), "path", "(unmatched)"),
            "status": response.status_code,
            "latency_ms": elapsed_ms,
        }
        identity = getattr(request.app.state, "audit_identity", None)
        if identity is not None and request.client is not None:
            entry.update(identity.fields(request.client.host))
        await run_in_threadpool(append_event, LGPD_AUDIT_LOG, entry)
    return response


app.include_router(data_router)
app.include_router(ogc_router)
app.include_router(intel_router)
app.include_router(tiles_router)


@app.get("/health", tags=["Sistema"])
def health() -> JSONResponse:
    tiles_info = get_tiles_status_payload()
    return JSONResponse(
        {
            "status": "ok",
            "service": "claraterra",
            "version": APP_VERSION,
            "license": "GPL-3.0",
            "rer_dsp_compatible": False,  # Integração oficial não validada.
            "tiles_available": tiles_info["tiles_available"],
            "tiles_url": tiles_info["tiles_url"],
            "official_tiles_available": tiles_info["official_tiles_available"],
            "official_tiles_url": tiles_info["official_tiles_url"],
        }
    )


if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")
