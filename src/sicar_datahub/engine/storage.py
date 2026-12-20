"""Leitura de snapshots imutáveis e conexões DuckDB exclusivas por operação."""

from __future__ import annotations

import os
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import duckdb


UF_NAMES = dict(zip(
    "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split(),
    "Acre|Alagoas|Amazonas|Amapá|Bahia|Ceará|Distrito Federal|Espírito Santo|Goiás|Maranhão|Minas Gerais|Mato Grosso do Sul|Mato Grosso|Pará|Paraíba|Pernambuco|Piauí|Paraná|Rio de Janeiro|Rio Grande do Norte|Rondônia|Roraima|Rio Grande do Sul|Santa Catarina|Sergipe|São Paulo|Tocantins".split("|"),
    strict=True,
))


def sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def read_parquet(paths: list[str]) -> str:
    if not paths:
        raise ValueError("Nenhuma partição Parquet configurada")
    source = sql_string(paths[0]) if len(paths) == 1 else "[" + ",".join(map(sql_string, paths)) + "]"
    return f"read_parquet({source}, hive_partitioning=true)"


def parse_ufs(value: str) -> frozenset[str]:
    ufs = frozenset(s.strip().upper() for s in value.split(",") if s.strip())
    if ufs.difference(UF_NAMES):
        raise ValueError("Sigla inválida na configuração de partições remotas")
    return ufs


@dataclass(frozen=True)
class RemoteSnapshot:
    root: str
    ufs: frozenset[str]
    history_ufs: frozenset[str]
    s3_endpoint: str = ""
    s3_auth: str = "anonymous"

    def __post_init__(self) -> None:
        url = urlsplit(self.root)
        if (url.scheme not in {"http", "https", "s3"} or not url.hostname
                or url.username or url.password or url.query or url.fragment):
            raise ValueError("CAR_PARQUET_URI deve ser uma URI http(s):// ou s3:// sem credenciais/query")
        if not self.ufs or (self.ufs | self.history_ufs).difference(UF_NAMES):
            raise ValueError("CAR_PARQUET_UFS deve enumerar as UFs publicadas")
        if not self.history_ufs <= self.ufs:
            raise ValueError("CAR_HISTORY_UFS deve ser um subconjunto de CAR_PARQUET_UFS")
        if self.s3_auth not in {"anonymous", "env"}:
            raise ValueError("CAR_S3_AUTH deve ser anonymous ou env")
        if self.s3_endpoint:
            ep = urlsplit(self.s3_endpoint)
            if (url.scheme != "s3" or ep.scheme not in {"http", "https"} or not ep.hostname
                    or ep.username or ep.password or ep.path not in {"", "/"} or ep.query or ep.fragment):
                raise ValueError("CAR_S3_ENDPOINT deve ser http(s)://host[:port] sem credenciais")

    @classmethod
    def from_env(cls) -> RemoteSnapshot | None:
        root = os.getenv("CAR_PARQUET_URI", "").strip().rstrip("/")
        if not root:
            return None
        return cls(root, parse_ufs(os.getenv("CAR_PARQUET_UFS", "")),
                   parse_ufs(os.getenv("CAR_HISTORY_UFS", "")),
                   os.getenv("CAR_S3_ENDPOINT", "").strip(),
                   os.getenv("CAR_S3_AUTH", "anonymous"))

    def configure(self, con: duckdb.DuckDBPyConnection) -> None:
        con.execute("LOAD httpfs")
        url = urlsplit(self.root)
        if url.scheme != "s3":
            return
        opts = ["PROVIDER config", f"SCOPE {sql_string(self.root.rstrip('/') + '/')}"]
        if self.s3_auth == "env":
            id_, key = os.getenv("AWS_ACCESS_KEY_ID"), os.getenv("AWS_SECRET_ACCESS_KEY")
            if not id_ or not key:
                raise ValueError("CAR_S3_AUTH=env requer AWS_ACCESS_KEY_ID e AWS_SECRET_ACCESS_KEY")
            opts.extend([f"KEY_ID {sql_string(id_)}", f"SECRET {sql_string(key)}"])
            token = os.getenv("AWS_SESSION_TOKEN")
            if token:
                opts.append(f"SESSION_TOKEN {sql_string(token)}")
        region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION")
        if region:
            opts.append(f"REGION {sql_string(region)}")
        if self.s3_endpoint:
            ep = urlsplit(self.s3_endpoint)
            opts.extend([f"ENDPOINT {sql_string(ep.netloc)}", "URL_STYLE 'path'",
                         f"USE_SSL {'true' if ep.scheme == 'https' else 'false'}"])
        con.execute(f"CREATE TEMPORARY SECRET car_snapshot (TYPE s3, {', '.join(opts)})")


class DuckDBPool:
    """Pool por processo; o semáforo limita sessões inclusive na partida fria."""

    def __init__(self, remote: RemoteSnapshot | None, size: int, threads: int) -> None:
        if size < 1 or threads < 1:
            raise ValueError("O tamanho do pool e o número de threads devem ser positivos")
        self._remote = remote
        self._threads = threads
        self._limit = threading.BoundedSemaphore(size)
        self._lock = threading.Lock()
        self._idle: list[duckdb.DuckDBPyConnection] = []
        self._closed = False

    def _open(self) -> duckdb.DuckDBPyConnection:
        con = duckdb.connect(":memory:", config={
            "threads": self._threads,
            "autoload_known_extensions": False,
            "autoinstall_known_extensions": False,
        })
        try:
            con.execute("LOAD spatial")
            if self._remote:
                self._remote.configure(con)
        except BaseException:
            con.close()
            raise
        return con

    @contextmanager
    def connection(self):
        with self._limit:
            with self._lock:
                if self._closed:
                    raise RuntimeError("Pool DuckDB encerrado")
                con = self._idle.pop() if self._idle else None
            if con is None:
                con = self._open()
            cur: duckdb.DuckDBPyConnection | None = None
            try:
                cur = con.cursor()
                yield cur
            finally:
                try:
                    if cur is not None:
                        cur.close()
                finally:
                    with self._lock:
                        if not self._closed:
                            self._idle.append(con)
                            con = None
                    if con is not None:
                        con.close()

    def close(self) -> None:
        with self._lock:
            self._closed = True
            idle, self._idle = self._idle, []
        for con in idle:
            con.close()


def partition_paths(root: Path) -> dict[str, str]:
    return {
        p.parent.name.removeprefix("uf="): str(p)
        for p in root.glob("uf=*/data.parquet")
        if p.is_file() and p.parent.name.removeprefix("uf=") in UF_NAMES
    }
