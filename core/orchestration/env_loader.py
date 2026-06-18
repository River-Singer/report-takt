from __future__ import annotations

import os
from pathlib import Path
import tempfile
from typing import Any


def _parse_env_line(line: str) -> tuple[str, str] | None:
    stripped = line.lstrip("\ufeff").strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None
    key, value = stripped.split("=", 1)
    key = key.strip()
    value = value.strip()
    if not key:
        return None
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
    return key, value


def load_dotenv(root: Path, file_name: str = ".env") -> dict[str, Any]:
    path = root / file_name
    report: dict[str, Any] = {
        "schema_version": "1.0.0",
        "path": str(path),
        "exists": path.exists(),
        "loaded_keys": [],
        "skipped_existing_keys": [],
    }
    if not path.exists():
        return report

    for line in path.read_text(encoding="utf-8").splitlines():
        parsed = _parse_env_line(line)
        if parsed is None:
            continue
        key, value = parsed
        if key in os.environ:
            report["skipped_existing_keys"].append(key)
            continue
        os.environ[key] = value
        report["loaded_keys"].append(key)
    return report


def save_env_secret(
    root: Path,
    key: str,
    value: str,
    *,
    file_name: str = ".env",
) -> dict[str, Any]:
    allowed_keys = {"AIHUBMIX_API_KEY"}
    if key not in allowed_keys:
        raise ValueError(f"Unsupported secret key: {key}")
    cleaned = value.strip()
    if (
        not cleaned
        or cleaned in {"<your-key>", "<AIHUBMIX_API_KEY>"}
        or "\n" in cleaned
        or "\r" in cleaned
    ):
        raise ValueError(f"Invalid value for {key}")

    path = root / file_name
    existing_lines = (
        path.read_text(encoding="utf-8-sig").splitlines()
        if path.exists()
        else []
    )
    output_lines: list[str] = []
    replaced = False
    for line in existing_lines:
        parsed = _parse_env_line(line)
        if parsed and parsed[0] == key:
            if not replaced:
                output_lines.append(f"{key}={cleaned}")
                replaced = True
            continue
        output_lines.append(line)
    if not replaced:
        if output_lines and output_lines[-1].strip():
            output_lines.append("")
        output_lines.append(f"{key}={cleaned}")

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=".env.",
        suffix=".tmp",
        dir=path.parent,
        text=True,
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write("\n".join(output_lines).rstrip() + "\n")
        Path(temp_name).replace(path)
    finally:
        temp_path = Path(temp_name)
        if temp_path.exists():
            temp_path.unlink()

    os.environ[key] = cleaned
    return {
        "schema_version": "1.0.0",
        "path": str(path),
        "updated_key": key,
        "created_file": not existing_lines,
        "secret_value_returned": False,
    }
