"""CLI Zero-Data-Egress do Claraterra (alias oficial de `sicar_datahub.cli.zeroload_local`).

Execução:
    python -m sicar_datahub.cli.claraterra_local \\
        --input carteira.csv \\
        --output-dir ./out \\
        --source <diretorio_local | http(s)://... | s3://...> \\
        [--assessment-source <opcional>] \\
        [--mte-csv <lista_suja_mte.csv>] \\
        [--rules-dir rules/]
"""

from __future__ import annotations

import sys

from sicar_datahub.cli.zeroload_local import (
    build_arg_parser,
    main,
    run_zeroload_local,
)

run_claraterra_local = run_zeroload_local

__all__ = [
    "build_arg_parser",
    "main",
    "run_claraterra_local",
    "run_zeroload_local",
]


if __name__ == "__main__":
    sys.exit(main())
