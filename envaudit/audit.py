"""Audit .env files against a required-key schema."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
LINE_RE = re.compile(r"^(?P<key>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<value>.*)$")


class SchemaError(ValueError):
    """Raised when a schema file is malformed."""


@dataclass(frozen=True)
class Finding:
    key: str
    status: str
    detail: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"key": self.key, "status": self.status, "detail": self.detail}


@dataclass
class Report:
    env_path: str
    schema_path: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def missing(self) -> list[str]:
        return [f.key for f in self.findings if f.status == "missing"]

    @property
    def empty(self) -> list[str]:
        return [f.key for f in self.findings if f.status == "empty"]

    @property
    def ok(self) -> bool:
        return not self.missing and not self.empty

    def as_dict(self) -> dict[str, object]:
        return {
            "env": self.env_path,
            "schema": self.schema_path,
            "ok": self.ok,
            "findings": [f.as_dict() for f in self.findings],
        }


def parse_env(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = LINE_RE.match(line)
        if not match:
            continue
        key = match.group("key")
        if key in values:
            continue
        value = match.group("value").strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def load_schema(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        keys = data.get("required", [])
    elif isinstance(data, list):
        keys = data
    else:
        raise SchemaError("schema must be a list or an object with a required list")
    if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
        raise SchemaError("required keys must be strings")
    cleaned: list[str] = []
    for key in keys:
        if not KEY_RE.match(key):
            raise SchemaError(f"invalid key: {key}")
        if key not in cleaned:
            cleaned.append(key)
    return cleaned


def audit(
    env_values: dict[str, str],
    schema_keys: list[str],
    env_path: str = "",
    schema_path: str = "",
) -> Report:
    report = Report(env_path=env_path, schema_path=schema_path)
    for key in schema_keys:
        if key not in env_values:
            report.findings.append(Finding(key, "missing", "not present in env file"))
        elif env_values[key] == "":
            report.findings.append(Finding(key, "empty", "present but empty"))
        else:
            report.findings.append(Finding(key, "ok", ""))
    return report
