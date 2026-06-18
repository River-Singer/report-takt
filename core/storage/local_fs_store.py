from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .artifact_store import ArtifactRecord, ArtifactStore, hash_json, redact


class LocalFsArtifactStore(ArtifactStore):
    def __init__(self, root: Path, run_id: str, workspace_id: str | None = None):
        super().__init__(run_id=run_id, workspace_id=workspace_id)
        self.root = Path(root)
        self.run_dir = self.root / run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._records: list[ArtifactRecord] = []

    def _next_artifact_id(self, artifact_type: str) -> str:
        sequence = 1 + sum(
            1
            for item in self._records
            if item.artifact_type == artifact_type
        )
        return f"art-{artifact_type}-{sequence}"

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
        clean = redact(data)
        path = self.run_dir / logical_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
        version = 1 + sum(1 for item in self._records if item.logical_path == logical_path)
        record = ArtifactRecord(
            artifact_id=self._next_artifact_id(artifact_type),
            logical_path=logical_path,
            artifact_type=artifact_type,
            version=version,
            content_hash=hash_json(clean),
            uri=str(path),
            created_by=created_by,
            depends_on=depends_on or [],
            visibility=visibility,
            delivery=delivery,
        )
        self._records.append(record)
        self._write_manifest()
        return record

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
        path = self.run_dir / logical_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        version = 1 + sum(1 for item in self._records if item.logical_path == logical_path)
        record = ArtifactRecord(
            artifact_id=self._next_artifact_id(artifact_type),
            logical_path=logical_path,
            artifact_type=artifact_type,
            version=version,
            content_hash=hash_json({"text": text}),
            uri=str(path),
            created_by=created_by,
            depends_on=depends_on or [],
            visibility=visibility,
            delivery=delivery,
        )
        self._records.append(record)
        self._write_manifest()
        return record

    def register_file(
        self,
        logical_path: str,
        *,
        artifact_type: str,
        created_by: str,
        depends_on: list[str] | None = None,
        visibility: str = "internal",
        delivery: bool = False,
    ) -> ArtifactRecord:
        path = self.run_dir / logical_path
        data = path.read_bytes()
        version = 1 + sum(1 for item in self._records if item.logical_path == logical_path)
        record = ArtifactRecord(
            artifact_id=self._next_artifact_id(artifact_type),
            logical_path=logical_path,
            artifact_type=artifact_type,
            version=version,
            content_hash="sha256:" + __import__("hashlib").sha256(data).hexdigest(),
            uri=str(path),
            created_by=created_by,
            depends_on=depends_on or [],
            visibility=visibility,
            delivery=delivery,
        )
        self._records.append(record)
        self._write_manifest()
        return record

    def read_json(self, logical_path: str) -> dict[str, Any]:
        path = self.run_dir / logical_path
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError(f"Artifact is not a JSON object: {logical_path}")
        return data

    def manifest(self) -> dict[str, Any]:
        return {
            "schema_version": "1.0.0",
            "run_id": self.run_id,
            "workspace_id": self.workspace_id,
            "store_provider": "local_fs",
            "artifacts": [record.to_json() for record in self._records],
        }

    def _write_manifest(self) -> None:
        path = self.run_dir / "artifact_manifest.json"
        path.write_text(json.dumps(self.manifest(), ensure_ascii=False, indent=2), encoding="utf-8")
        index = {
            "schema_version": "1.0.0",
            "run_id": self.run_id,
            "workspace_id": self.workspace_id,
            "latest_by_logical_path": {
                record.logical_path: record.to_json()
                for record in self._records
                if record.status == "active"
            },
        }
        (self.run_dir / "artifact_index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
