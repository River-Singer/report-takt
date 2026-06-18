from __future__ import annotations

from typing import Any

from .artifact_store import ArtifactRecord, ArtifactStore


class RemoteObjectArtifactStore(ArtifactStore):
    """Interface placeholder for S3/OSS/COS/R2-backed artifact storage."""

    def __init__(self, base_uri: str, run_id: str, workspace_id: str | None = None):
        super().__init__(run_id=run_id, workspace_id=workspace_id)
        self.base_uri = base_uri.rstrip("/")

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
        raise NotImplementedError("Remote object storage adapter must be implemented per provider.")

    def read_json(self, logical_path: str) -> dict[str, Any]:
        raise NotImplementedError("Remote object storage adapter must be implemented per provider.")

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
        raise NotImplementedError("Remote object storage adapter must be implemented per provider.")

    def manifest(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0.0",
            "run_id": self.run_id,
            "workspace_id": self.workspace_id,
            "store_provider": "remote_object_store",
            "base_uri": self.base_uri,
            "artifacts": [],
        }
