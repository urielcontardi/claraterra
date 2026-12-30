"""Testes do endpoint HTTP 206 Partial Content (RFC 7233) para PMTiles."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sicar_datahub.api.main import app


@pytest.fixture()
def sample_pmtiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, bytes]:
    """Cria um arquivo binário sintético com header mágico PMTiles v3 (> 4 KiB) isolado em tmp_path."""
    # PMTiles v3 header começa com b"PMTiles\x03" e tem 127 bytes no cabeçalho raiz
    header = b"PMTiles\x03" + bytes(range(119))
    body = bytes((i * 31 + 7) % 256 for i in range(8192))
    payload = header + body
    pmtiles_file = tmp_path / "car_brasil.pmtiles"
    pmtiles_file.write_bytes(payload)
    monkeypatch.setenv("CAR_PMTILES_PATH", str(pmtiles_file))
    return pmtiles_file, payload


def test_head_pmtiles_headers(sample_pmtiles: tuple[Path, bytes]) -> None:
    _, payload = sample_pmtiles
    client = TestClient(app)

    r = client.head("/tiles/car_brasil.pmtiles")
    assert r.status_code == 200
    assert r.content == b""
    assert r.headers["accept-ranges"] == "bytes"
    assert r.headers["content-length"] == str(len(payload))
    assert r.headers["content-type"] == "application/octet-stream"
    assert "max-age=86400" in r.headers["cache-control"]
    assert r.headers.get("etag")
    expose = r.headers.get("access-control-expose-headers", "")
    for required_hdr in ("Accept-Ranges", "Content-Range", "Content-Length", "ETag"):
        assert required_hdr in expose


def test_get_full_pmtiles_without_range(sample_pmtiles: tuple[Path, bytes]) -> None:
    _, payload = sample_pmtiles
    client = TestClient(app)

    r = client.get("/tiles/car_brasil.pmtiles", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200
    assert r.headers["accept-ranges"] == "bytes"
    assert r.headers["content-type"] == "application/octet-stream"
    assert "content-encoding" not in r.headers
    assert r.content == payload


def test_get_range_header_magic_bytes_206(sample_pmtiles: tuple[Path, bytes]) -> None:
    _, payload = sample_pmtiles
    client = TestClient(app)

    # Header PMTiles v3 padrão (bytes 0..126 = 127 bytes), incluindo Accept-Encoding: gzip
    r = client.get(
        "/tiles/car_brasil.pmtiles",
        headers={"Range": "bytes=0-126", "Accept-Encoding": "gzip, deflate"},
    )
    assert r.status_code == 206
    assert r.headers["accept-ranges"] == "bytes"
    assert r.headers["content-type"] == "application/octet-stream"
    assert r.headers["content-range"] == f"bytes 0-126/{len(payload)}"
    assert r.headers["content-length"] == "127"
    assert "content-encoding" not in r.headers
    assert r.content == payload[:127]
    assert r.content[:8] == b"PMTiles\x03"


def test_get_various_valid_ranges(sample_pmtiles: tuple[Path, bytes]) -> None:
    _, payload = sample_pmtiles
    total = len(payload)
    client = TestClient(app)

    # Intervalo no meio do arquivo
    r_mid = client.get("/tiles/car_brasil.pmtiles", headers={"Range": "bytes=1000-2047"})
    assert r_mid.status_code == 206
    assert r_mid.headers["content-range"] == f"bytes 1000-2047/{total}"
    assert r_mid.headers["content-length"] == "1048"
    assert r_mid.content == payload[1000:2048]

    # Intervalo aberto (START-)
    start_open = total - 256
    r_open = client.get("/tiles/car_brasil.pmtiles", headers={"Range": f"bytes={start_open}-"})
    assert r_open.status_code == 206
    assert r_open.headers["content-range"] == f"bytes {start_open}-{total - 1}/{total}"
    assert r_open.headers["content-length"] == "256"
    assert r_open.content == payload[start_open:]

    # Sufixo (-SUFFIX)
    r_suffix = client.get("/tiles/car_brasil.pmtiles", headers={"Range": "bytes=-64"})
    assert r_suffix.status_code == 206
    assert r_suffix.headers["content-range"] == f"bytes {total - 64}-{total - 1}/{total}"
    assert r_suffix.headers["content-length"] == "64"
    assert r_suffix.content == payload[-64:]

    # End além do total deve ser clampeado para total - 1 (RFC 7233)
    r_clamp = client.get("/tiles/car_brasil.pmtiles", headers={"Range": f"bytes={total - 10}-{total + 999}"})
    assert r_clamp.status_code == 206
    assert r_clamp.headers["content-range"] == f"bytes {total - 10}-{total - 1}/{total}"
    assert r_clamp.content == payload[total - 10:]


@pytest.mark.parametrize(
    "bad_range",
    [
        "bytes=999999-1000000",
        "bytes=500-100",
        "bytes=-0",
        "bytes=abc-def",
        "items=0-10",
        "bytes=0-10,20-30",
        "bytes=",
    ],
)
def test_get_invalid_ranges_return_416(sample_pmtiles: tuple[Path, bytes], bad_range: str) -> None:
    _, payload = sample_pmtiles
    client = TestClient(app)

    r = client.get("/tiles/car_brasil.pmtiles", headers={"Range": bad_range})
    assert r.status_code == 416
    assert r.headers["content-range"] == f"bytes */{len(payload)}"
    assert r.headers["accept-ranges"] == "bytes"


def test_missing_pmtiles_returns_404_and_status_reports_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = tmp_path / "does_not_exist.pmtiles"
    monkeypatch.setenv("CAR_PMTILES_PATH", str(missing))
    client = TestClient(app)

    assert client.head("/tiles/car_brasil.pmtiles").status_code == 404
    r_get = client.get("/tiles/car_brasil.pmtiles", headers={"Range": "bytes=0-126"})
    assert r_get.status_code == 404

    r_status = client.get("/api/v1/tiles/status")
    assert r_status.status_code == 200
    body = r_status.json()
    assert body["tiles_available"] is False
    assert body["tiles_url"] == "/tiles/car_brasil.pmtiles"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["tiles_available"] is False
    assert r_health.json()["tiles_url"] == "/tiles/car_brasil.pmtiles"


def test_tiles_status_and_health_when_available(sample_pmtiles: tuple[Path, bytes]) -> None:
    _, payload = sample_pmtiles
    client = TestClient(app)

    r_status = client.get("/api/v1/tiles/status")
    assert r_status.status_code == 200
    body = r_status.json()
    assert body["tiles_available"] is True
    assert body["tiles_url"] == "/tiles/car_brasil.pmtiles"
    assert body["size_bytes"] == len(payload)
    assert body["magic_valid"] is True
    assert body["pmtiles_version"] == 3

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["tiles_available"] is True
    assert r_health.json()["tiles_url"] == "/tiles/car_brasil.pmtiles"
