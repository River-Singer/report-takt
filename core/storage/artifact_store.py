from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any


SENSITIVE_KEYS = {"authorization", "api_key", "apikey", "aihubmix_api_key", "openai_api_key"}


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "<REDACTED>" if key.lower() in SENSITIVE_KEYS else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def hash_json(value: Any) -> str:
    payload = json.dumps(redact(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class ArtifactRecord:
    artifact_id: str
    logical_path: str
    artifact_type: str
    version: int
    content_hash: str
    uri: str
    created_by: str
    depends_on: list[str] = field(default_factory=list)
    status: str = "active"
    visibility: str = "internal"
    delivery: bool = False

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


class ArtifactStore(ABC):
    def __init__(self, run_id: str, workspace_id: str | None = None):
        self.run_id = run_id
        self.workspace_id = workspace_id

    @abstractmethod
    def write_json(
        self,
        logical_path: str,
        data: dict[str, Any],
        *,
        artifact_type: str,
        created_by: str,
        depends_on: list[str] | None = None,
        visibility: str = "internal",
        delivery: bool = False,
    ) -> ArtifactRecord:
        """Persist JSON and return a manifest record."""

    @abstractmethod
    def read_json(self, logical_path: str) -> dict[str, Any]:
        """Load JSON by logical path."""

    @abstractmethod
    def write_text(
        self,
        logical_path: str,
        text: str,
        *,
        artifact_type: str,
        created_by: str,
        depends_on: list[str] | None = None,
        visibility: str = "internal",
        delivery: bool = False,
    ) -> ArtifactRecord:
        """Persist text and return a manifest record."""

    @abstractmethod
    def manifest(self) -> dict[str, Any]:
        """Return an artifact_manifest-compatible object."""
