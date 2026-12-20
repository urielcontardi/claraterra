"""Benchmark local: motor CAR-ZeroLoad vs DuckDB SQL direto no mesmo snapshot."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from queue import LifoQueue
from tempfile import NamedTemporaryFile
from threading import Barrier, Lock
from typing import Any

import duckdb
import pyarrow
import pyarrow.parquet as pq
import shapely
from shapely.geometry import Point, shape

from sicar_datahub.config import BENCHMARKS_DIR, ENRICHED_DIR, LAKEHOUSE_DIR
from sicar_datahub.engine import query
from sicar_datahub.engine.query import CarQueryEngine, QueryFilters

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "scripts/fixtures/zeroload_benchmark.json"
OUTPUT = BENCHMARKS_DIR / "benchmark_results.json"
THREADS_SQL = 2
CONNECTIONS_SQL = 4
QUERY_COLUMNS = """
cod_imovel geoid uf municipio cod_municipio_ibge status_imovel condicao tipo_imovel
area m_fiscal is_small_property dat_criacao data_atualizacao centroid_lon centroid_lat
xmin ymin xmax ymax geom_valid overlap_count overlap_pct rectification_count iso19157_score
iso19157_notes esg_grade esg_score esg_reason score_scope cluster_id cluster_name
""".split()
BATCH_COLUMNS = """
cod_imovel geoid uf municipio status_imovel condicao tipo_imovel area m_fiscal is_small_property
overlap_count overlap_pct rectification_count iso19157_score esg_grade esg_score esg_reason score_scope
cluster_name data_atualizacao
""".split()


# Independent SQL/reference projection: do not call the engine's serializer/lookup.
THEMES = ("ibama_embargo", "funai_ti", "icmbio_uc", "overlap_iru_iru", "overlap_iru_ast_pct")
METRICS = ("coverage", "status", "count", "area_ha", "pct", "reason")
LEGACY = "esg_grade IN ('A', 'B', 'C', 'D') AND esg_score IS NOT NULL"
EXPR = {
    "score_scope": f"CASE WHEN {LEGACY} THEN 'heuristica_legada' ELSE 'sem_score' END",
    "esg_reason": (
        f"CASE WHEN {LEGACY} THEN 'Nota cadastral histórica; não avalia regularidade ambiental nem elegibilidade a crédito.' "
        "ELSE 'Sem nota cadastral; consulte a cobertura e os resultados da pré-triagem quando disponíveis.' END"
    ),
    "is_small_property": "COALESCE(tipo_imovel = 'IRU' AND m_fiscal > 0 AND m_fiscal <= 4, false)",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def encoded(result: Any) -> bytes:
    return json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def sha_file(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot_stat(path: Path) -> tuple[int, int, int]:
    st = path.stat()
    return st.st_size, st.st_mtime_ns, st.st_ino


def code_revision() -> dict[str, Any]:
    paths = [Path(query.__file__).resolve(), Path(__file__).resolve(), FIXTURE,
             ROOT / "src/sicar_datahub/config.py"]
    for name in ("storage.py", "geoid.py", "geoparquet.py", "assessment.py", "screening.py"):
        dependency = Path(query.__file__).with_name(name)
        if dependency.exists():
            paths.append(dependency)
    return {
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "code_sha256": {str(p.relative_to(ROOT)): sha_file(p) for p in paths},
    }


class DirectSQL:
    """Cliente direto, referência sem cache de resultados nem chamada ao motor."""
    def __init__(self, paths: dict[str, Path], assessment_dir: Path | None, pool_size: int = CONNECTIONS_SQL):
        self.paths = paths
        self.sidecar = assessment_dir / "assessment.parquet" if assessment_dir is not None else None
        self.provenance = None
        if assessment_dir is not None:
            m = json.loads((assessment_dir / "manifest.json").read_text())
            self.provenance = {
                "scope": "recorte_offline", "uf": m["car"]["ufs"][0], "bbox_crs84": m["bbox_crs84"],
                "generated_at_utc": m["generated_at_utc"], "area_crs": m["area"]["crs"],
                "car_sha256": m["car"]["sha256"], "assessment_sha256": m["assessment"]["sha256"],
                "sources": {
                    theme: dict(official_catalog=source.get("official_catalog"), layer=source.get("layer"),
                                state=source.get("state"), geoparquet_sha256=source.get("geoparquet_sha256"),
                                retrieved_at_utc=max([r["retrieved_at_utc"] for r in source.get("requests", ())
                                                      if "retrieved_at_utc" in r], default=None))
                    for theme, source in m["sources"].items()
                },
            }
        self.pool = LifoQueue()
        try:
            for _ in range(pool_size):
                con = duckdb.connect(config={"threads": THREADS_SQL,
                                              "autoload_known_extensions": "false",
                                              "autoinstall_known_extensions": "false"})
                self.pool.put(con)
                con.execute("LOAD spatial")
        except duckdb.Error as exc:
            self.close()
            raise RuntimeError("DuckDB Spatial compatível precisa estar instalado localmente; "
                               "o runner não instala extensões nem acessa a rede.") from exc

    @contextmanager
    def connection(self):
        con = self.pool.get()
        try:
            yield con
        finally:
            self.pool.put(con)

    def close(self):
        while not self.pool.empty():
            self.pool.get_nowait().close()

    def fetch(self, sql, params):
        with self.connection() as con:
            return con.execute(sql, params).fetchall()

    def list(self, f: QueryFilters, *, assessment: bool = False) -> dict:
        # Implementação separada dos filtros SQL do motor. Mesma projeção/ordenação/paginação.
        conditions, params = ["uf = ?"], [str(f.uf)]
        if f.cod_municipio_ibge is not None:
            conditions.append("cod_municipio_ibge = ?")
            params.append(f.cod_municipio_ibge)
        if f.status_imovel is not None:
            conditions.append("status_imovel = ?")
            params.append(f.status_imovel)
        if f.max_mf is not None:
            conditions.append("m_fiscal <= ?")
            params.append(f.max_mf)
        if f.lon is not None and f.lat is not None:
            conditions.extend([
                "xmin <= ? AND xmax >= ? AND ymin <= ? AND ymax >= ?",
                "ST_Contains(geometry, ST_Point(?, ?))",
            ])
            params.extend([f.lon, f.lon, f.lat, f.lat, f.lon, f.lat])
        from_where = ("FROM read_parquet(?, hive_partitioning=true) WHERE " + " AND ".join(conditions))
        args = [str(self.paths[str(f.uf)]), *params]
        cols = QUERY_COLUMNS + (["geometry"] if f.include_geometry else [])
        exprs = [EXPR.get(c, c) for c in QUERY_COLUMNS] + (["ST_AsWKB(geometry)"] if f.include_geometry else [])
        with self.connection() as con:
            count = con.execute(f"SELECT COUNT(*) {from_where}", args).fetchone()[0]
            rows = con.execute(
                f"SELECT {', '.join(exprs)} {from_where} "
                "ORDER BY esg_score DESC, area DESC, cod_imovel ASC, geoid ASC LIMIT ? OFFSET ?",
                [*args, f.limit, f.offset],
            ).fetchall()
        items = [dict(zip(cols, row, strict=True)) for row in rows]
        if f.include_geometry:
            for row in items:
                row["geometry"] = shapely.geometry.mapping(shapely.from_wkb(bytes(row["geometry"])))
        if assessment:
            self.add_assessment(items)
        return {"items": items, "total_matched": count, "returned": len(items),
                "limit": f.limit, "offset": f.offset}

    def add_assessment(self, items: list[dict]) -> None:
        by_identity = {}
        if self.sidecar is not None and items:
            cols = [f"{theme}_{metric}" for theme in THEMES for metric in METRICS]
            rows = self.fetch(
                f"SELECT cod_imovel, geoid, uf, pre_triagem_status, {', '.join(cols)} "
                "FROM read_parquet(?) WHERE cod_imovel IN (SELECT unnest(?))",
                [str(self.sidecar), [item["cod_imovel"] for item in items]],
            )
            by_identity = {tuple(row[:3]): (row[3], dict(zip(cols, row[4:], strict=True))) for row in rows}
        for item in items:
            hit = by_identity.get((item["cod_imovel"], item["geoid"], item["uf"]))
            if hit is None:
                themes = {theme: dict(coverage="nao_coberto", status="nao_avaliado", count=None, area_ha=None,
                                      pct=None, reason="sidecar_nao_configurado" if self.sidecar is None else
                                      "sem_linha_no_recorte") for theme in THEMES}
            else:
                themes = {theme: {metric: hit[1][f"{theme}_{metric}"] for metric in METRICS} for theme in THEMES}
            item["assessment"] = dict(schema_version=1, matched=hit is not None, themes=themes,
                                      pre_triagem_status=hit[0] if hit else "dados_insuficientes",
                                      provenance=self.provenance if hit else None)

    def batch(self, by_uf: dict[str, list[str]]) -> dict:
        recommendations = {"A": "Triagem inicial", "B": "Acompanhamento sugerido",
                           "C": "Revisão recomendada", "D": "Prioridade de revisão"}
        results = []
        with self.connection() as con:
            for uf, codes in by_uf.items():
                placeholders = ", ".join(["?"] * len(codes))
                rows = con.execute(
                    f"SELECT {', '.join(EXPR.get(c, c) for c in BATCH_COLUMNS)} "
                    "FROM read_parquet(?, hive_partitioning=true) "
                    f"WHERE cod_imovel IN ({placeholders}) OR geoid IN ({placeholders})",
                    [str(self.paths[uf]), *codes, *codes],
                ).fetchall()
                for row in rows:
                    item = dict(zip(BATCH_COLUMNS, row, strict=True))
                    item["credit_recommendation"] = recommendations.get(
                        item["esg_grade"], "Sem classificação") if item["score_scope"] == "heuristica_legada" else "Sem classificação"
                    item["lgpd_personal_data_exposed"] = False
                    results.append(item)
        self.add_assessment(results)
        return {"requested": sum(map(len, by_uf.values())), "found": len(results), "results": results}


def sample_inputs(sql: DirectSQL, fixture: dict) -> tuple[dict, list[QueryFilters]]:
    by_uf = {}
    for uf, n in fixture["batch_distribution"].items():
        by_uf[uf] = [r[0] for r in sql.fetch(
            "SELECT cod_imovel FROM read_parquet(?) WHERE starts_with(cod_imovel, ?) "
            "GROUP BY cod_imovel HAVING COUNT(*) = 1 ORDER BY cod_imovel LIMIT ?",
            [str(sql.paths[uf]), f"{uf}-", n],
        )]
        require(len(by_uf[uf]) == n, f"Lote: amostra insuficiente na partição {uf}")
    if sql.sidecar is not None:
        n = fixture["batch_distribution"]["MT"]
        by_uf["MT"] = [r[0] for r in sql.fetch(
            "SELECT a.cod_imovel FROM read_parquet(?) a JOIN read_parquet(?) p USING(cod_imovel, geoid, uf) "
            "GROUP BY a.cod_imovel HAVING COUNT(*) = 1 ORDER BY a.cod_imovel LIMIT ?",
            [str(sql.sidecar), str(sql.paths["MT"]), n],
        )]
        require(len(by_uf["MT"]) == n, "Amostra MT incompleta no recorte")
    require(len(by_uf) == 3 and sum(map(len, by_uf.values())) == 50, "Lote não tem 50 / 3 UFs")
    workload = []
    config = fixture["concurrency"]
    for uf, n in config["municipalities_per_uf"].items():
        rows = sql.fetch(
            "SELECT cod_municipio_ibge FROM read_parquet(?) WHERE cod_municipio_ibge IS NOT NULL "
            "AND status_imovel = ? AND m_fiscal <= ? GROUP BY 1 HAVING COUNT(*) >= ? ORDER BY 1 LIMIT ?",
            [str(sql.paths[uf]), config["filters"]["status_imovel"], config["filters"]["max_mf"],
             config["filters"]["limit"], n],
        )
        require(len(rows) == n, f"Concorrência: municípios elegíveis insuficientes em {uf}")
        workload.extend(QueryFilters(uf=uf, cod_municipio_ibge=r[0], **config["filters"]) for r in rows)
    require(len(workload) == len({encoded(asdict(f)) for f in workload}) == 40,
            "Concorrência requer 40 filtros distintos")
    return by_uf, workload


def measure(operation, *, batch: bool = False):
    started = time.perf_counter_ns()
    result = operation()
    cache = result.get("telemetry", {}).get("cache_hit")
    if batch:
        result = {"requested": result["requested"], "found": result["found"],
                  "results": sorted(result["results"], key=lambda row: row["cod_imovel"])}
    else:
        result = {k: v for k, v in result.items() if k != "telemetry"}
    payload = encoded(result)
    return ((time.perf_counter_ns() - started) / 1e6, payload, cache)


def timing(ms: list[float]) -> dict:
    ordered = sorted(ms)
    return {"samples": len(ms), "median_ms": round(statistics.median(ms), 3),
            "p95_ms": round(ordered[math.ceil(len(ordered) * .95) - 1], 3)}


def run_wave(workload, call, workers):
    start_gate = Barrier(workers, timeout=30)
    lock, active, peak = Lock(), 0, 0

    def one(pair):
        nonlocal active, peak
        idx, f = pair
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            if idx < workers:
                start_gate.wait()
            return measure(lambda: call(f))
        finally:
            with lock:
                active -= 1

    started = time.perf_counter_ns()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        samples = list(pool.map(one, enumerate(workload)))
    return samples, (time.perf_counter_ns() - started) / 1e6, peak


@contextmanager
def open_engine(assessment_dir: Path | None):
    engine = CarQueryEngine(enriched_dir=ENRICHED_DIR, lakehouse_dir=LAKEHOUSE_DIR,
                            remote=None, pool_size=CONNECTIONS_SQL, threads=THREADS_SQL,
                            assessment_dir=assessment_dir)
    try:
        # Pré-abre todas as sessões sem executar consulta de dados ou povoar o cache.
        with ExitStack() as stack:
            for _ in range(CONNECTIONS_SQL):
                stack.enter_context(engine.connection())
        yield engine
    finally:
        engine.close()


def run_benchmarks(repeats: int = 3, output: Path = OUTPUT, *, require_assets: bool = False,
                   assessment_dir: Path | None = None) -> dict:
    revision = code_revision()
    fixture = json.loads(FIXTURE.read_text())
    paths = {uf: ENRICHED_DIR / f"uf={uf}" / "data.parquet" for uf in fixture["batch_distribution"]}
    missing = [uf for uf, p in paths.items() if not p.is_file()]
    if missing:
        msg = "Partições enriquecidas locais ausentes: " + ", ".join(missing)
        if require_assets:
            raise RuntimeError(msg)
        # Compatibilidade com run_pipeline, cujo conjunto padrão é DF/AP.
        print(f"Benchmark não executado: {msg}. Relatório anterior preservado.")
        return {"status": "not_run_yet", "scenarios": []}
    require(repeats > 0, "Repetições devem ser positivas")
    original_stat = {uf: snapshot_stat(p) for uf, p in paths.items()}
    snapshot = {
        uf: {"rows": pq.ParquetFile(p).metadata.num_rows, "local_file_bytes": p.stat().st_size,
             "sha256": sha_file(p)} for uf, p in paths.items()
    }
    bundle_paths = [assessment_dir / name for name in ("manifest.json", "assessment.parquet")] if assessment_dir else []
    bundle_hashes = {p.name: sha_file(p) for p in bundle_paths}
    baseline = DirectSQL(paths, assessment_dir)

    def spatial_engine(engine, filters):
        result = engine.query_imoveis(filters)
        for item in result["items"]:
            item["assessment"] = engine.assessment_for(item)
        return result
    try:
        by_uf, workload = sample_inputs(baseline, fixture)
        codes = [c for group in by_uf.values() for c in group]
        mg = QueryFilters(**fixture["analytical_mg"])
        mt = QueryFilters(**fixture["spatial_mt"])
        workers = fixture["concurrency"]["workers"]
        cases = [
            ("analytical_mg", "Recorte analítico · MG", lambda e: e.query_imoveis(mg),
             lambda: baseline.list(mg), False, ["MG"]),
            ("spatial_mt", "Ponto em polígono · MT", lambda e: spatial_engine(e, mt),
             lambda: baseline.list(mt, assessment=True), False, ["MT"]),
            ("batch_50", "Lote cadastral · 50 imóveis / 3 UFs", lambda e: e.esg_check_batch(codes),
             lambda: baseline.batch(by_uf), True, list(by_uf)),
        ]
        measured = {case[0]: {"direct_sql": [], "engine_cold": []} for case in cases}
        waves = {label: {"wall": [], "requests": [], "peaks": [], "hits": 0, "bytes": None}
                 for label in ("direct_sql_first", "direct_sql_repeat", "engine_cold", "engine_warm")}
        for trial in range(repeats):
            with open_engine(assessment_dir) as engine:
                for key, _, engine_op, direct_op, batch, _ in cases:
                    ops = [("direct_sql", direct_op), ("engine_cold", lambda: engine_op(engine))]
                    if trial % 2:
                        ops.reverse()
                    results = {label: measure(op, batch=batch) for label, op in ops}
                    _, expected, _ = results["direct_sql"]
                    _, obtained, hit = results["engine_cold"]
                    require(obtained == expected, f"{key}: resposta diferente da referência SQL")
                    require(hit is False, f"{key}: consulta fria não indicou cache miss")
                    core = json.loads(obtained)
                    if batch:
                        found = [r["cod_imovel"] for r in core["results"]]
                        require(core["requested"] == core["found"] == len(found) == 50
                                and set(found) == set(codes), "Lote incompleto ou duplicado")
                        require(all(r["uf"] == r["cod_imovel"][:2] for r in core["results"]),
                                "Lote contém UF incompatível")
                        require(sum(r["assessment"]["matched"] for r in core["results"]) ==
                                (len(by_uf["MT"]) if assessment_dir else 0), "Cobertura inesperada no lote")
                    else:
                        require(core["returned"] > 0, f"{key}: recorte vazio")
                        if key == "spatial_mt":
                            point = Point(mt.lon, mt.lat)
                            require(core["total_matched"] == core["returned"]
                                    and all(shape(r["geometry"]).contains(point) for r in core["items"]),
                                    "MT: geometria faltante ou predicado point-in-polygon inválido")
                            if assessment_dir is not None:
                                bbox = baseline.provenance["bbox_crs84"]
                                require(bbox[0] < mt.lon < bbox[2] and bbox[1] < mt.lat < bbox[3],
                                        "MT: ponto de controle fora do recorte")
                                require(all(item["assessment"]["matched"] for item in core["items"])
                                        and any(item["assessment"]["themes"]["ibama_embargo"]["status"] == "intersecao"
                                                for item in core["items"])
                                        and any(item["assessment"]["themes"]["icmbio_uc"]["status"] == "sem_intersecao"
                                                for item in core["items"]), "MT: resultado do ponto de controle divergente")
                            if trial == repeats - 1:
                                # Verificação sem BBOX: também detecta falsos negativos do pré-filtro.
                                hits = baseline.fetch(
                                    "SELECT cod_imovel FROM read_parquet(?) "
                                    "WHERE ST_Contains(geometry, ST_Point(?, ?))",
                                    [str(paths["MT"]), mt.lon, mt.lat],
                                )
                                require(sorted(r[0] for r in hits)
                                        == sorted(r["cod_imovel"] for r in core["items"]),
                                        "MT: pré-filtro por BBOX omitiu ou adicionou resultados")
                    for label, (ms, payload, _) in results.items():
                        measured[key][label].append((ms, len(payload), core.get("returned", core.get("found")),
                                                     core.get("total_matched")))

            # Engine novo: nenhum dos 40 filtros foi previamente consultado. Mantemos a mesma
            # instância para a onda warm, com uma barreira entre as ondas.
            with open_engine(assessment_dir) as engine:
                legs = [("direct_sql", baseline.list, "first", "repeat"),
                        ("engine", engine.query_imoveis, "cold", "warm")]
                if trial % 2:
                    legs.reverse()
                trial_runs = {}
                for name, call, phase1, phase2 in legs:
                    for phase in (phase1, phase2):
                        trial_runs[f"{name}_{phase}"] = run_wave(workload, call, workers)
                direct = [p for _, p, _ in trial_runs["direct_sql_first"][0]]
                require(len(set(direct)) == 40, "Respostas de referência não são distintas")
                for label, (samples, wall, peak) in trial_runs.items():
                    require(peak == workers, f"{label}: clientes não chegaram a {workers} em voo")
                    require([p for _, p, _ in samples] == direct, f"{label}: respostas divergentes")
                    hits = [h for _, _, h in samples]
                    if label.startswith("engine"):
                        expected_hit = label == "engine_warm"
                        require(all(h is expected_hit for h in hits), f"{label}: cache inesperado")
                    wave_bytes = sum(len(p) for _, p, _ in samples)
                    stats = waves[label]
                    require(stats["bytes"] is None or stats["bytes"] == wave_bytes,
                            "Quantidade de bytes mudou entre repetições")
                    stats["bytes"] = wave_bytes
                    stats["wall"].append(wall)
                    stats["requests"].extend(ms for ms, _, _ in samples)
                    stats["peaks"].append(peak)
                    stats["hits"] += hits.count(True)
    finally:
        baseline.close()

    require(code_revision() == revision, "A revisão do código mudou durante a execução")
    require(all(snapshot_stat(p) == original_stat[uf] for uf, p in paths.items()),
            "Partição mudou durante a execução")
    require({p.name: sha_file(p) for p in bundle_paths} == bundle_hashes, "Sidecar mudou durante a execução")
    scenarios = []
    for key, name, _, _, _, ufs in cases:
        stats = measured[key]
        _, size, returned, matched = stats["engine_cold"][0]
        require(all((b, r, m) == (size, returned, matched)
                    for entries in stats.values() for _, b, r, m in entries),
                f"{key}: tamanho ou cardinalidade mudou entre repetições")
        scenarios.append({
            "id": key, "name": name, "returned": returned, "total_matched": matched,
            "local_input_file_bytes": sum(snapshot[uf]["local_file_bytes"] for uf in ufs),
            "canonical_json_bytes": size, "verified_equal": True,
            **{k: timing([entry[0] for entry in v]) for k, v in stats.items()},
        })
    report = {
        "schema_version": 2, "status": "measured",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": "local_same_snapshot", "revision": revision,
        "runtime": {"python": platform.python_version(), "duckdb": duckdb.__version__,
                    "pyarrow": pyarrow.__version__, "shapely": shapely.__version__,
                    "machine": platform.machine(), "platform": platform.system(),
                    "visible_logical_cpus": os.cpu_count(),
                    "affinity_logical_cpus": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
                    "sql_threads_per_connection": THREADS_SQL, "sql_connections_per_variant": CONNECTIONS_SQL,
                    "repeats": repeats},
        "snapshot": snapshot, "fixture": fixture, "scenarios": scenarios,
        "environmental_scope": ("MT: sidecar offline validado no recorte; não mede o ETL espacial nem cobertura nacional."
                                if assessment_dir else "Sidecar não configurado: cruzamentos não avaliados."),
        "assessment_bundle": {
            **baseline.provenance,
            "manifest_sha256": bundle_hashes["manifest.json"],
            "local_file_bytes": (assessment_dir / "assessment.parquet").stat().st_size,
            "spatial_rows_matched": next(s["returned"] for s in scenarios if s["id"] == "spatial_mt"),
            "batch_rows_matched": len(by_uf["MT"]),
        } if assessment_dir else None,
        "concurrency": {
            "distinct_queries": len(workload), "workers": workers, "verified_equal": True,
            "municipalities": {uf: [f.cod_municipio_ibge for f in workload if f.uf == uf] for uf in by_uf},
            "phases": {
                name: {
                    "wave_wall": timing(stats["wall"]), "request": timing(stats["requests"]),
                    "max_in_flight": max(stats["peaks"]), "canonical_json_bytes_per_wave": stats["bytes"],
                    "cache_hits": stats["hits"] if name.startswith("engine") else None,
                } for name, stats in waves.items()
            },
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as f:
        stage = Path(f.name)
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
    stage.replace(output)
    print(f"Benchmark local verificado: {output}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--assessment", type=Path, help="Bundle offline v1 do recorte piloto MT")
    args = parser.parse_args()
    try:
        run_benchmarks(args.repeats, args.output, require_assets=True, assessment_dir=args.assessment)
    except (RuntimeError, duckdb.Error) as exc:
        parser.exit(1, f"Benchmark não concluído: {exc}\n")
