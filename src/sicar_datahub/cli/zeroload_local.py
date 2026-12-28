"""CLI Zero-Data-Egress do Claraterra (módulo legado compatível; alias: `claraterra_local`).

Execução:
    python -m sicar_datahub.cli.claraterra_local \\
        --input carteira.csv \\
        --output-dir ./out \\
        --source <diretorio_local | http(s)://... | s3://...> \\
        [--assessment-source <opcional>] \\
        [--mte-csv <lista_suja_mte.csv>] \\
        [--rules-dir rules/]

Garantia arquitetural de privacidade:
- Lê `carteira.csv` e `--mte-csv` 100% em memória local.
- Consulta SOMENTE as partições públicas das UFs necessárias via DuckDB
  (filesystem local ou HTTP 206 Range GETs / S3 read-only via `httpfs`).
- NENHUM byte de `carteira.csv`, NENHUM `cod_imovel` e NENHUM `cpf_cnpj`
  jamais sai da máquina local em URLs, cabeçalhos ou corpos de requisição.
- Gera `dossier.json`, `dossier.html`, `traces_nt_part_XXX.geojson` e
  `privacy_receipt.json` comprovando zero egresso de dados sensíveis.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import duckdb

from sicar_datahub.engine.dossier import build_dossier
from sicar_datahub.engine.geoid import published_geoid
from sicar_datahub.engine.rules_engine import DEFAULT_RULES_DIR, RuleEngine
from sicar_datahub.engine.storage import UF_NAMES, sql_string
from sicar_datahub.engine.traces_nt import TRACES_MAX_DDS_BYTES


_DIGITS_RE = re.compile(r"\D+")

_PREFERRED_CAR_COLS = (
    "cod_imovel",
    "geoid",
    "uf",
    "municipio",
    "cod_municipio_ibge",
    "status_imovel",
    "condicao",
    "tipo_imovel",
    "area",
    "m_fiscal",
    "dat_criacao",
    "data_atualizacao",
    "centroid_lon",
    "centroid_lat",
    "xmin",
    "ymin",
    "xmax",
    "ymax",
)


def _digits_only(value: str | None) -> str:
    if not value:
        return ""
    return _DIGITS_RE.sub("", str(value))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _infer_uf(code: str) -> str | None:
    cleaned = code.strip().upper()
    geoid = published_geoid(cleaned)
    if geoid:
        return geoid[9:11]
    if len(cleaned) >= 3 and cleaned[2] == "-" and cleaned[:2] in UF_NAMES:
        return cleaned[:2]
    return None


def _is_remote(uri: str) -> bool:
    scheme = urlsplit(uri).scheme.lower()
    return scheme in {"http", "https", "s3"}


def _read_portfolio_csv(csv_path: Path) -> list[dict[str, str]]:
    """Lê carteira.csv 100% localmente, aceitando `cod_imovel` e coluna opcional `cpf_cnpj`."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"Arquivo de carteira não encontrado: {csv_path}")

    records: list[dict[str, str]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"CSV vazio ou sem cabeçalho: {csv_path}")
        lower_map = {name.strip().lower(): name for name in reader.fieldnames if name}
        code_col = (
            lower_map.get("cod_imovel")
            or lower_map.get("car")
            or lower_map.get("codigo_imovel")
            or lower_map.get("geoid")
        )
        if not code_col:
            raise ValueError(
                f"Coluna 'cod_imovel' obrigatória não encontrada em {csv_path}. "
                f"Cabeçalhos encontrados: {reader.fieldnames}"
            )
        cpf_col = (
            lower_map.get("cpf_cnpj")
            or lower_map.get("cnpj_cpf")
            or lower_map.get("cpf")
            or lower_map.get("cnpj")
        )
        for row in reader:
            code = (row.get(code_col) or "").strip()
            if not code:
                continue
            cpf_norm = _digits_only(row.get(cpf_col)) if cpf_col else ""
            records.append({"cod_imovel": code, "cpf_cnpj_digits": cpf_norm})
    return records


def _load_mte_local_set(mte_csv: Path) -> set[str]:
    """Carrega CPF/CNPJ da Lista Suja MTE 100% em memória local (zero tráfego de rede)."""
    if not mte_csv.is_file():
        raise FileNotFoundError(f"Arquivo MTE CSV não encontrado: {mte_csv}")

    docs: set[str] = set()
    with mte_csv.open("r", encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(2048)
        fh.seek(0)
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
        reader = csv.DictReader(fh, delimiter=delimiter)
        if not reader.fieldnames:
            return docs
        lower_map = {name.strip().lower(): name for name in reader.fieldnames if name}
        doc_col = (
            lower_map.get("cpf_cnpj")
            or lower_map.get("cnpj_cpf")
            or lower_map.get("cpf/cnpj")
            or lower_map.get("cnpj/cpf")
            or lower_map.get("cpf")
            or lower_map.get("cnpj")
        )
        if not doc_col:
            raise ValueError(
                f"Coluna de CPF/CNPJ não encontrada no arquivo MTE {mte_csv}: {reader.fieldnames}"
            )
        for row in reader:
            digits = _digits_only(row.get(doc_col))
            if len(digits) in {11, 14}:
                docs.add(digits)
    return docs


def _open_duckdb(*, needs_httpfs: bool, s3_uri: str | None = None, s3_endpoint: str = "") -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:", config={
        "threads": 2,
        "autoload_known_extensions": False,
        "autoinstall_known_extensions": False,
    })
    con.execute("LOAD spatial")
    if needs_httpfs:
        con.execute("LOAD httpfs")
        if s3_uri and urlsplit(s3_uri).scheme.lower() == "s3":
            opts = ["PROVIDER config", f"SCOPE {sql_string(s3_uri.rstrip('/') + '/')}"]
            key_id = os.getenv("AWS_ACCESS_KEY_ID")
            secret = os.getenv("AWS_SECRET_ACCESS_KEY")
            if key_id and secret:
                opts.extend([f"KEY_ID {sql_string(key_id)}", f"SECRET {sql_string(secret)}"])
            if s3_endpoint:
                ep = urlsplit(s3_endpoint)
                opts.extend([
                    f"ENDPOINT {sql_string(ep.netloc)}",
                    "URL_STYLE 'path'",
                    f"USE_SSL {'true' if ep.scheme == 'https' else 'false'}",
                ])
            con.execute(f"CREATE TEMPORARY SECRET zeroload_s3 (TYPE s3, {', '.join(opts)})")
    return con


def _resolve_car_partition_uri(source: str, uf: str) -> str | None:
    if _is_remote(source):
        root = source.rstrip("/")
        if root.endswith(".parquet"):
            return root
        if root.endswith("/enriched"):
            return f"{root}/uf={uf}/data.parquet"
        return f"{root}/enriched/uf={uf}/data.parquet"

    base = Path(source)
    if base.is_file():
        return str(base)
    for candidate in (
        base / "enriched" / f"uf={uf}" / "data.parquet",
        base / f"uf={uf}" / "data.parquet",
    ):
        if candidate.is_file():
            return str(candidate)
    return None


def _load_assessment_coverage_map(assessment_source: str) -> dict[str, str]:
    """Lê `coverage_by_theme` de `manifest_v2.json` quando o sidecar local o disponibiliza."""
    if _is_remote(assessment_source):
        return {}
    base = Path(assessment_source)
    candidates = [base / "manifest_v2.json"] if base.is_dir() else [
        base.parent / "manifest_v2.json",
        base.parent.parent / "manifest_v2.json",
    ]
    for cand in candidates:
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8"))
                cov = data.get("coverage_by_theme")
                if isinstance(cov, dict):
                    return {str(k): str(v) for k, v in cov.items() if v}
            except (OSError, ValueError):
                return {}
    return {}


def _inject_assessment_coverage(
    rec: dict[str, Any],
    coverage_by_theme: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Garante `<tema>_coverage` explícito em linhas do assessment_v2 (sem coluna *_coverage)."""
    cov_map = coverage_by_theme or {}
    for col in list(rec.keys()):
        if not col.endswith("_status") or col == "asv_reconciliation_status":
            continue
        prefix = col[:-7]
        cov_key = f"{prefix}_coverage"
        if rec.get(cov_key):
            continue
        if prefix in cov_map:
            rec[cov_key] = cov_map[prefix]
        else:
            status_val = str(rec.get(col) or "").strip().lower()
            rec[cov_key] = "coberto" if status_val in {"intersecao", "sem_intersecao"} else "nao_coberto"
    return rec


def _resolve_assessment_uris(assessment_source: str, ufs: list[str]) -> list[list[str]]:
    """Retorna grupos de URIs candidatas (aceitando `uf={uf}/data.parquet` e `uf={uf}/assessment.parquet`)."""
    if _is_remote(assessment_source):
        root = assessment_source.rstrip("/")
        if root.endswith(".parquet"):
            return [[root]]
        return [
            [f"{root}/uf={uf}/data.parquet", f"{root}/uf={uf}/assessment.parquet"]
            for uf in ufs
        ]

    base = Path(assessment_source)
    if base.is_file():
        return [[str(base)]]
    single = base / "assessment.parquet"
    if single.is_file():
        return [[str(single)]]
    found: list[list[str]] = []
    for uf in ufs:
        for candidate in (
            base / f"uf={uf}" / "data.parquet",
            base / f"uf={uf}" / "assessment.parquet",
        ):
            if candidate.is_file():
                found.append([str(candidate)])
                break
    return found


def _query_partition_car_rows(
    con: duckdb.DuckDBPyConnection,
    parquet_uri: str,
    codes: list[str],
    uf_fallback: str,
) -> list[dict[str, Any]]:
    """Consulta apenas colunas necessárias em uma partição Parquet (local ou Range GET)."""
    src_sql = f"read_parquet({sql_string(parquet_uri)}, hive_partitioning=true)"
    schema_rows = con.execute(f"DESCRIBE SELECT * FROM {src_sql}").fetchall()
    available = {str(r[0]): str(r[1]) for r in schema_rows}

    select_cols: list[str] = []
    out_names: list[str] = []
    for col in _PREFERRED_CAR_COLS:
        if col in available:
            select_cols.append(col)
            out_names.append(col)

    has_geom = "geometry" in available
    if has_geom:
        geom_type = available["geometry"].upper()
        if "GEOMETRY" in geom_type:
            select_cols.append("ST_AsWKB(geometry) AS geometry_wkb")
        else:
            select_cols.append("geometry AS geometry_wkb")
        out_names.append("geometry_wkb")

    if not select_cols:
        return []

    placeholders = ", ".join(["?"] * len(codes))
    geoid_candidates = [published_geoid(c) or "" for c in codes]
    if "geoid" in available:
        where_sql = f"cod_imovel IN ({placeholders}) OR geoid IN ({placeholders})"
        params: list[Any] = [*codes, *geoid_candidates]
    else:
        where_sql = f"cod_imovel IN ({placeholders})"
        params = list(codes)

    rows = con.execute(
        f"SELECT {', '.join(select_cols)} FROM {src_sql} WHERE {where_sql}",
        params,
    ).fetchall()

    results: list[dict[str, Any]] = []
    for r in rows:
        rec = dict(zip(out_names, r))
        if not rec.get("uf"):
            rec["uf"] = uf_fallback
        if rec.get("geometry_wkb") is not None:
            rec["geometry_wkb"] = bytes(rec["geometry_wkb"])
        results.append(rec)
    return results


def _query_assessment_rows(
    con: duckdb.DuckDBPyConnection,
    parquet_uri_groups: list[list[str]] | list[str],
    codes: list[str],
    *,
    coverage_by_theme: dict[str, str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Consulta assessment/assessment_v2 em Parquet mantendo chaves por cod_imovel."""
    if not parquet_uri_groups or not codes:
        return {}
    out: dict[str, dict[str, Any]] = {}
    placeholders = ", ".join(["?"] * len(codes))
    for group in parquet_uri_groups:
        candidates = [group] if isinstance(group, str) else list(group)
        last_exc: Exception | None = None
        loaded = False
        for uri in candidates:
            src_sql = f"read_parquet({sql_string(uri)}, hive_partitioning=true)"
            try:
                cur = con.execute(f"SELECT * FROM {src_sql} WHERE cod_imovel IN ({placeholders})", codes)
            except duckdb.Error as exc:
                last_exc = exc
                continue
            cols = [d[0] for d in cur.description]
            for row in cur.fetchall():
                rec = dict(zip(cols, row))
                code = str(rec.get("cod_imovel") or "")
                if code:
                    out[code] = _inject_assessment_coverage(rec, coverage_by_theme)
            loaded = True
            break
        if not loaded and last_exc is not None:
            raise last_exc
    return out


def run_zeroload_local(
    *,
    input_csv: Path,
    output_dir: Path,
    source: str,
    assessment_source: str | None = None,
    mte_csv: Path | None = None,
    rules_dir: Path = DEFAULT_RULES_DIR,
    max_traces_bytes: int = TRACES_MAX_DDS_BYTES,
    producer_country: str = "BR",
    reference_date: str | None = None,
    s3_endpoint: str = "",
) -> dict[str, Any]:
    """Executa o fluxo completo Zero-Data-Egress e retorna o Privacy Receipt."""
    portfolio = _read_portfolio_csv(input_csv)
    codes_by_uf: dict[str, list[str]] = {}
    cpf_by_code: dict[str, str] = {}
    all_codes: list[str] = []

    for rec in portfolio:
        code = rec["cod_imovel"]
        if code not in cpf_by_code:
            all_codes.append(code)
            cpf_by_code[code] = rec["cpf_cnpj_digits"]
        uf = _infer_uf(code)
        if uf:
            codes_by_uf.setdefault(uf, [])
            if code not in codes_by_uf[uf]:
                codes_by_uf[uf].append(code)

    # Lista Suja MTE 100% local em memória — ZERO saída de CPF!
    mte_status_by_code: dict[str, str] = {}
    mte_local_checked = 0
    mte_hits_local = 0
    if mte_csv is not None:
        mte_docs = _load_mte_local_set(mte_csv)
        for code in all_codes:
            doc = cpf_by_code.get(code, "")
            if doc:
                mte_local_checked += 1
                if doc in mte_docs:
                    mte_status_by_code[code] = "impedimento_mte_local"
                    mte_hits_local += 1
                else:
                    mte_status_by_code[code] = "verificado_local_limpo"
            else:
                mte_status_by_code[code] = "nao_verificado_sem_cpf"
    else:
        for code in all_codes:
            mte_status_by_code[code] = "nao_verificado_sem_cpf"

    source_is_remote = _is_remote(source)
    assess_is_remote = bool(assessment_source and _is_remote(assessment_source))
    needs_httpfs = source_is_remote or assess_is_remote
    s3_uri = source if urlsplit(source).scheme.lower() == "s3" else (
        assessment_source if assessment_source and urlsplit(assessment_source).scheme.lower() == "s3" else None
    )

    matched_items: list[dict[str, Any]] = []
    queried_ufs = sorted(codes_by_uf.keys())
    assessments_by_code: dict[str, dict[str, Any]] = {}

    con = _open_duckdb(needs_httpfs=needs_httpfs, s3_uri=s3_uri, s3_endpoint=s3_endpoint)
    try:
        for uf in queried_ufs:
            uri = _resolve_car_partition_uri(source, uf)
            if not uri:
                continue
            rows = _query_partition_car_rows(con, uri, codes_by_uf[uf], uf)
            matched_items.extend(rows)

        if assessment_source and queried_ufs:
            assess_uris = _resolve_assessment_uris(assessment_source, queried_ufs)
            coverage_by_theme = _load_assessment_coverage_map(assessment_source)
            assessments_by_code = _query_assessment_rows(
                con,
                assess_uris,
                all_codes,
                coverage_by_theme=coverage_by_theme,
            )
    finally:
        con.close()

    # Calcula snapshot_sha256 local quando manifest.json estiver presente no source local
    snapshot_sha256: str | None = None
    if not source_is_remote:
        src_path = Path(source)
        for cand in (src_path / "manifest.json", src_path / "lakehouse" / "manifest.json"):
            if cand.is_file():
                snapshot_sha256 = _sha256_file(cand)
                break

    engine = RuleEngine(rules_dir=rules_dir)
    bundle = build_dossier(
        matched_items,
        assessments_by_code=assessments_by_code,
        mte_status_by_code=mte_status_by_code,
        rule_engine=engine,
        snapshot_sha256=snapshot_sha256,
        execution_mode="zero_data_egress_local",
        producer_country=producer_country,
        max_traces_bytes=max_traces_bytes,
        reference_date=reference_date,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    outputs_manifest: dict[str, dict[str, Any]] = {}

    dossier_json_path = output_dir / "dossier.json"
    dossier_json_bytes = json.dumps(
        bundle["dossier_json"], indent=2, ensure_ascii=False
    ).encode("utf-8")
    dossier_json_path.write_bytes(dossier_json_bytes)
    outputs_manifest[dossier_json_path.name] = {
        "byte_size": len(dossier_json_bytes),
        "sha256": hashlib.sha256(dossier_json_bytes).hexdigest(),
    }

    dossier_html_path = output_dir / "dossier.html"
    dossier_html_bytes = bundle["dossier_html"].encode("utf-8")
    dossier_html_path.write_bytes(dossier_html_bytes)
    outputs_manifest[dossier_html_path.name] = {
        "byte_size": len(dossier_html_bytes),
        "sha256": hashlib.sha256(dossier_html_bytes).hexdigest(),
    }

    for chunk in bundle["traces_nt_chunks"]:
        tpath = output_dir / chunk["filename"]
        tbytes = chunk["geojson_bytes"]
        tpath.write_bytes(tbytes)
        outputs_manifest[tpath.name] = {
            "byte_size": len(tbytes),
            "feature_count": chunk["feature_count"],
            "sha256": chunk["sha256"],
        }

    scheme = urlsplit(source).scheme.lower()
    source_mode = (
        "remote_http_range_readonly" if scheme in {"http", "https"}
        else "remote_s3_range_readonly" if scheme == "s3"
        else "local_filesystem"
    )

    privacy_receipt: dict[str, Any] = {
        "schema_version": "1.0.0",
        "execution_mode": "zero_data_egress_local",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "portfolio_bytes_uploaded": 0,
        "cpf_fields_transmitted": 0,
        "portfolio_codes_transmitted": 0,
        "raw_cpf_persisted_in_outputs": False,
        "portfolio_records_read_locally": len(all_codes),
        "portfolio_records_matched": len(matched_items),
        "ufs_queried": queried_ufs,
        "source_mode": source_mode,
        "mte_local_check_performed": mte_csv is not None,
        "mte_records_checked_locally": mte_local_checked,
        "mte_hits_local": mte_hits_local,
        "ruleset_sha256": engine.ruleset_sha256,
        "dossier_sha256": bundle["dossier_json"]["dossier_sha256"],
        "outputs": outputs_manifest,
    }

    receipt_path = output_dir / "privacy_receipt.json"
    receipt_path.write_text(
        json.dumps(privacy_receipt, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return privacy_receipt


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m sicar_datahub.cli.claraterra_local",
        description="Claraterra — CLI Zero-Data-Egress (triagem 100% local sobre Parquets públicos).",
    )
    parser.add_argument("--input", required=True, type=Path, help="CSV local da carteira (cod_imovel e opcional cpf_cnpj).")
    parser.add_argument("--output-dir", required=True, type=Path, help="Diretório de saída para dossiê, TRACES NT e privacy_receipt.")
    parser.add_argument("--source", required=True, help="Diretório local ou URL http(s):// / s3:// do snapshot Parquet público.")
    parser.add_argument("--assessment-source", default=None, help="Diretório, Parquet ou URL opcional de assessment/assessment_v2.")
    parser.add_argument("--mte-csv", default=None, type=Path, help="CSV local opcional da Lista Suja MTE (verificado 100% em memória local).")
    parser.add_argument("--rules-dir", default=DEFAULT_RULES_DIR, type=Path, help="Diretório dos arquivos YAML do motor Rule-as-Code.")
    parser.add_argument("--max-traces-bytes", default=TRACES_MAX_DDS_BYTES, type=int, help="Teto em bytes por chunk GeoJSON TRACES NT (padrão 25 MB).")
    parser.add_argument("--producer-country", default="BR", help="Código ISO-3166-1 alpha-2 do ProducerCountry no TRACES NT (padrão BR).")
    parser.add_argument("--reference-date", default=None, help="Data de referência YYYY-MM-DD para cálculos de prazo (padrão: hoje UTC).")
    parser.add_argument("--s3-endpoint", default="", help="Endpoint HTTP(S) opcional para storage S3 compatível (ex.: SeaweedFS).")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    receipt = run_zeroload_local(
        input_csv=args.input,
        output_dir=args.output_dir,
        source=args.source,
        assessment_source=args.assessment_source,
        mte_csv=args.mte_csv,
        rules_dir=args.rules_dir,
        max_traces_bytes=args.max_traces_bytes,
        producer_country=args.producer_country,
        reference_date=args.reference_date,
        s3_endpoint=args.s3_endpoint,
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
