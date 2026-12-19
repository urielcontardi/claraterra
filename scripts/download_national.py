"""Download acelerado (8 conexões HTTP Range paralelas) do GeoParquet nacional do CAR
(8,45 milhões de imóveis · 27 UFs · 3,25 GB) da Source Cooperative para NVMe local.
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

URL = "https://data.source.coop/tristangruppwri/cadastral/brazil-car-area-imovel/brazil_car_area_imovel.parquet"
OUT = Path(__file__).resolve().parents[2] / "data" / "raw" / "brazil_car_area_imovel.parquet"
WORKERS = 8


def download_chunk(idx: int, start: int, end: int, part_path: Path) -> int:
    expected = end - start + 1
    if part_path.exists() and part_path.stat().st_size == expected:
        return expected
    headers = {"Range": f"bytes={start}-{end}"}
    for attempt in range(4):
        try:
            with httpx.Client(timeout=180.0, follow_redirects=True) as client:
                with client.stream("GET", URL, headers=headers) as resp:
                    resp.raise_for_status()
                    written = 0
                    with part_path.open("wb") as fh:
                        for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                            fh.write(chunk)
                            written += len(chunk)
                    if written == expected:
                        print(f"  [parte {idx+1}/{WORKERS}] concluída ({written / (1024*1024):.1f} MB)", flush=True)
                        return written
        except Exception as exc:
            print(f"  [parte {idx+1}] tentativa {attempt+1} falhou: {exc}", flush=True)
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Falha ao baixar parte {idx+1}")


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        head = client.head(URL)
        head.raise_for_status()
        total = int(head.headers["content-length"])

    if OUT.exists() and OUT.stat().st_size == total:
        print(f"Arquivo nacional já existe completo ({total / (1024**3):.2f} GB): {OUT}", flush=True)
        return

    print(f"Baixando Brasil inteiro ({total / (1024**3):.2f} GB) com {WORKERS} conexões paralelas...", flush=True)
    t0 = time.perf_counter()
    chunk_size = total // WORKERS
    ranges = []
    parts = []
    for i in range(WORKERS):
        s = i * chunk_size
        e = total - 1 if i == WORKERS - 1 else (i + 1) * chunk_size - 1
        p = OUT.parent / f".part_{i}"
        ranges.append((i, s, e, p))
        parts.append(p)

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = [pool.submit(download_chunk, i, s, e, p) for i, s, e, p in ranges]
        for f in futs:
            f.result()

    print("Concatenando partes no arquivo final...", flush=True)
    with OUT.open("wb") as out_fh:
        for p in parts:
            with p.open("rb") as in_fh:
                while True:
                    buf = in_fh.read(8 * 1024 * 1024)
                    if not buf:
                        break
                    out_fh.write(buf)
            p.unlink(missing_ok=True)

    dt = time.perf_counter() - t0
    print(f"Download completo em {dt:.1f}s ({(total / (1024*1024)) / max(1, dt):.1f} MB/s): {OUT}", flush=True)


if __name__ == "__main__":
    main()
