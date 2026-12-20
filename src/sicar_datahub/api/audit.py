"""Trilha operacional sem IP bruto, parâmetros, corpos ou IDs cadastrais."""

from __future__ import annotations

import hmac
import json
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, repr=False)
class AuditIdentity:
    key: bytes
    key_id: str

    @classmethod
    def from_env(cls) -> AuditIdentity | None:
        key = os.getenv("CAR_AUDIT_HMAC_KEY", "").encode()
        if not key:
            return None
        key_id = os.getenv("CAR_AUDIT_KEY_ID", "")
        if len(key) < 32 or not re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", key_id):
            raise ValueError("Auditoria requer CAR_AUDIT_HMAC_KEY (>=32 bytes) e CAR_AUDIT_KEY_ID (identificador público)")
        return cls(key, key_id)

    def fields(self, host: str) -> dict[str, str]:
        return {
            "client_hash": hmac.digest(self.key, b"car-audit-ip:v1\0" + host.encode(), "sha256").hex(),
            "client_hash_key_id": self.key_id,
        }


def append_event(path: Path, entry: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        line = (json.dumps(entry, separators=(",", ":"), ensure_ascii=True) + "\n").encode()
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            if os.write(fd, line) != len(line):
                raise OSError("gravação parcial")
        finally:
            os.close(fd)
    except OSError:
        logging.getLogger(__name__).warning("Falha na escrita da trilha de auditoria")
