"""Endpoint cloud-native HTTP 206 Partial Content (RFC 7233) para servir PMTiles.

Permite ao MapLibre GL JS + pmtiles.js ler `car_brasil.pmtiles` (8,45M imóveis) diretamente
via Range GETs sub-segundo, fazendo streaming chunked sem carregar o arquivo em RAM.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from email.utils import formatdate
from pathlib import Path

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

from sicar_datahub.config import PMTILES_FILENAME, resolve_pmtiles_path

router = APIRouter(tags=["Vector Tiles (PMTiles)"])

TILES_PUBLIC_URL = f"/tiles/{PMTILES_FILENAME}"
CHUNK_SIZE = 64 * 1024  # 64 KiB por chunk de streaming
CACHE_CONTROL_HEADER = "public, max-age=86400, no-transform"
EXPOSE_HEADERS = "Accept-Ranges, Content-Range, Content-Length, ETag"


def _build_etag(stat: os.stat_result) -> str:
    return f'"{stat.st_size:x}-{stat.st_mtime_ns:x}"'


def _common_headers(stat: os.stat_result, content_length: int) -> dict[str, str]:
    return {
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "ETag": _build_etag(stat),
        "Last-Modified": formatdate(stat.st_mtime, usegmt=True),
        "Cache-Control": CACHE_CONTROL_HEADER,
        "Access-Control-Expose-Headers": EXPOSE_HEADERS,
    }


def _parse_single_byte_range(range_header: str, total_size: int) -> tuple[int, int] | None:
    """Faz parsing RFC 7233 de `Range: bytes=...` para um único intervalo [start, end] inclusivo.

    Suporta:
    - `bytes=START-END`
    - `bytes=START-`
    - `bytes=-SUFFIX`

    Retorna `(start, end)` quando satisfazível ou `None` quando inválido / fora do limite (416).
    """
    if total_size <= 0:
        return None
    raw = range_header.strip()
    if not raw.lower().startswith("bytes="):
        return None
    spec = raw[6:].strip()
    if not spec or "," in spec:
        return None
    if "-" not in spec:
        return None

    start_str, end_str = spec.split("-", 1)
    start_str = start_str.strip()
    end_str = end_str.strip()

    try:
        if start_str == "":
            # bytes=-SUFFIX
            if not end_str:
                return None
            suffix = int(end_str)
            if suffix <= 0:
                return None
            if suffix >= total_size:
                return (0, total_size - 1)
            return (total_size - suffix, total_size - 1)

        start = int(start_str)
        if start < 0 or start >= total_size:
            return None

        if end_str == "":
            # bytes=START-
            return (start, total_size - 1)

        end = int(end_str)
        if end < start:
            return None
        if end >= total_size:
            end = total_size - 1
        return (start, end)
    except ValueError:
        return None


def _stream_file_range(path: Path, start: int, length: int, chunk_size: int = CHUNK_SIZE) -> Iterator[bytes]:
    """Lê e envia `[start, start + length)` em streaming constante de RAM."""
    remaining = length
    with path.open("rb") as fh:
        fh.seek(start)
        while remaining > 0:
            data = fh.read(min(chunk_size, remaining))
            if not data:
                break
            remaining -= len(data)
            yield data


def _read_pmtiles_info(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {
            "tiles_available": False,
            "tiles_url": TILES_PUBLIC_URL,
            "size_bytes": 0,
            "magic_valid": False,
        }
    stat = path.stat()
    magic = b""
    try:
        with path.open("rb") as fh:
            magic = fh.read(8)
    except OSError:
        magic = b""
    return {
        "tiles_available": True,
        "tiles_url": TILES_PUBLIC_URL,
        "size_bytes": stat.st_size,
        "etag": _build_etag(stat),
        "magic_valid": magic.startswith(b"PMTiles"),
        "pmtiles_version": magic[7] if len(magic) >= 8 and magic.startswith(b"PMTiles") else None,
    }


def get_tiles_status_payload() -> dict[str, object]:
    """Resumo rápido da disponibilidade do arquivo PMTiles nacional (usado em `/api/v1/tiles/status` e `/health`)."""
    return _read_pmtiles_info(resolve_pmtiles_path())


@router.get("/api/v1/tiles/status")
def tiles_status() -> JSONResponse:
    """Informa se o arquivo vetorial PMTiles nacional está disponível para streaming HTTP 206."""
    return JSONResponse(get_tiles_status_payload())


@router.head(TILES_PUBLIC_URL)
def head_pmtiles() -> Response:
    """Responde metadados de tamanho, ETag e `Accept-Ranges: bytes` para `car_brasil.pmtiles`."""
    path = resolve_pmtiles_path()
    if not path.is_file():
        return JSONResponse(
            status_code=404,
            content={"detail": "Arquivo PMTiles não encontrado.", "tiles_available": False},
        )
    stat = path.stat()
    headers = _common_headers(stat, stat.st_size)
    return Response(
        status_code=200,
        media_type="application/octet-stream",
        headers=headers,
    )


@router.get(TILES_PUBLIC_URL)
def get_pmtiles(request: Request) -> Response:
    """Serve `car_brasil.pmtiles` com suporte completo a RFC 7233 `206 Partial Content` Range GET."""
    path = resolve_pmtiles_path()
    if not path.is_file():
        return JSONResponse(
            status_code=404,
            content={"detail": "Arquivo PMTiles não encontrado.", "tiles_available": False},
        )

    stat = path.stat()
    total_size = stat.st_size
    range_header = request.headers.get("range")

    if not range_header:
        headers = _common_headers(stat, total_size)
        return StreamingResponse(
            _stream_file_range(path, 0, total_size),
            status_code=200,
            media_type="application/octet-stream",
            headers=headers,
        )

    parsed = _parse_single_byte_range(range_header, total_size)
    if parsed is None:
        return Response(
            status_code=416,
            headers={
                "Accept-Ranges": "bytes",
                "Content-Range": f"bytes */{total_size}",
                "Access-Control-Expose-Headers": EXPOSE_HEADERS,
            },
        )

    start, end = parsed
    length = end - start + 1
    headers = _common_headers(stat, length)
    headers["Content-Range"] = f"bytes {start}-{end}/{total_size}"

    return StreamingResponse(
        _stream_file_range(path, start, length),
        status_code=206,
        media_type="application/octet-stream",
        headers=headers,
    )
