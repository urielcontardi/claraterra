"""Pipeline CLI completo: Ingestão WFS oficial -> Enriquecimento ESG/ML -> Benchmark Real."""

from __future__ import annotations

import argparse

from sicar_datahub.etl.enrich import enrich_lakehouse
from sicar_datahub.etl.ingest_wfs import ingest_ufs
from scripts.run_benchmark import run_benchmarks


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa pipeline completo do CAR-ZeroLoad")
    parser.add_argument("--ufs", nargs="+", default=["DF", "AP"], help="UFs para ingerir (ex: DF AP)")
    parser.add_argument("--max-per-layer", type=int, default=None, help="Limite opcional de features por camada")
    parser.add_argument("--skip-ingest", action="store_true", help="Pula ingestão WFS e roda apenas enriquecimento + benchmark")
    args = parser.parse_args()

    if not args.skip_ingest:
        ingest_ufs(args.ufs, include_historico=True, max_per_layer=args.max_per_layer)
    enrich_lakehouse()
    run_benchmarks()


if __name__ == "__main__":
    main()
