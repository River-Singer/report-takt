from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import os
from pathlib import Path
import random
import time
from typing import Any, BinaryIO, Callable


DEFAULT_BASE_URL = "https://aihubmix.com/v1"
DEFAULT_MODEL = "gpt-image-2"


def _positive_int_env(name: str, default: int, *, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return max(1, min(value, maximum))


def _nonnegative_int_env(name: str, default: int, *, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return max(0, min(value, maximum))


def _client(*, timeout_seconds: int | None = None):
    api_key = os.getenv("AIHUBMIX_API_KEY", "").strip()
    if not api_key or api_key in {"<your-key>", "<AIHUBMIX_API_KEY>"}:
        raise RuntimeError(
            "AIHUBMIX_API_KEY is not configured in .env or the process environment."
        )
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError(
            "The 'openai' package is required for AiHubMix image generation."
        ) from exc
    return OpenAI(
        api_key=api_key,
        base_url=os.getenv("AIHUBMIX_BASE_URL", DEFAULT_BASE_URL),
        timeout=timeout_seconds
        or _positive_int_env(
            "AIHUBMIX_IMAGE_TIMEOUT_SECONDS",
            180,
            maximum=1800,
        ),
    )


def _write_base64_image(image_base64: str, output_path: Path) -> dict[str, Any]:
    image_bytes = base64.b64decode(image_base64, validate=True)
    if len(image_bytes) < 32:
        raise RuntimeError("Image API returned an empty or invalid payload.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image_bytes)
    return {
        "path": str(output_path),
        "bytes": len(image_bytes),
        "sha256": hashlib.sha256(image_bytes).hexdigest(),
    }


def generate_image(
    *,
    prompt: str,
    output_path: Path,
    model: str = DEFAULT_MODEL,
    size: str = "auto",
    quality: str = "auto",
    n: int = 1,
    client: Any | None = None,
) -> dict[str, Any]:
    api = client or _client()
    response = api.images.generate(
        model=model,
        prompt=prompt,
        n=n,
        size=size,
        quality=quality,
    )
    result = _write_base64_image(response.data[0].b64_json, output_path)
    return result | {
        "operation": "generate",
        "model": model,
        "size": size,
        "quality": quality,
    }


def edit_image(
    *,
    image: BinaryIO,
    prompt: str,
    output_path: Path,
    mask: BinaryIO | None = None,
    model: str = DEFAULT_MODEL,
    size: str = "auto",
    quality: str = "auto",
    n: int = 1,
    client: Any | None = None,
) -> dict[str, Any]:
    api = client or _client()
    request: dict[str, Any] = {
        "model": model,
        "image": image,
        "prompt": prompt,
        "n": n,
        "size": size,
        "quality": quality,
    }
    if mask is not None:
        request["mask"] = mask
    response = api.images.edit(**request)
    result = _write_base64_image(response.data[0].b64_json, output_path)
    return result | {
        "operation": "edit",
        "model": model,
        "size": size,
        "quality": quality,
    }


def execute_image_action_manifest(
    manifest: dict[str, Any],
    *,
    client: Any | None = None,
    client_factory: Callable[[], Any] | None = None,
    concurrency: int | None = None,
    max_retries: int | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    actions = manifest.get("actions", [])
    results: list[dict[str, Any] | None] = [None] * len(actions)
    workers = concurrency or _positive_int_env(
        "AIHUBMIX_IMAGE_CONCURRENCY",
        3,
        maximum=10,
    )
    retries = (
        max_retries
        if max_retries is not None
        else _nonnegative_int_env(
            "AIHUBMIX_IMAGE_MAX_RETRIES",
            2,
            maximum=6,
        )
    )

    def execute_one(
        index: int,
        action: dict[str, Any],
    ) -> tuple[int, dict[str, Any]]:
        if action.get("provider") != "aihubmix":
            return index, {
                "action_id": action.get("action_id"),
                "status": action.get("status", "skipped"),
                "provider": action.get("provider"),
                "attempts": 0,
            }
        if action.get("operation", "generate") != "generate":
            return index, {
                "action_id": action.get("action_id"),
                "asset_id": action.get("asset_id"),
                "provider": "aihubmix",
                "status": "failed",
                "attempts": 0,
                "error_type": "RuntimeError",
                "error": (
                    "Manifest execution currently supports generate actions; "
                    "use edit_image() for explicit edit jobs."
                ),
            }

        last_error: Exception | None = None
        for attempt in range(1, retries + 2):
            try:
                api = (
                    client
                    if client is not None
                    else client_factory()
                    if client_factory is not None
                    else _client()
                )
                generated = generate_image(
                    prompt=action["prompt"],
                    output_path=Path(action["expected_path"]),
                    model=action.get("model", DEFAULT_MODEL),
                    size=action.get("size", "auto"),
                    quality=action.get("quality", "auto"),
                    client=api,
                )
                action["status"] = "completed"
                return index, {
                    "action_id": action["action_id"],
                    "asset_id": action["asset_id"],
                    "provider": "aihubmix",
                    "status": "completed",
                    "attempts": attempt,
                } | generated
            except Exception as exc:
                last_error = exc
                if attempt <= retries:
                    delay = min(
                        8.0,
                        (0.75 * (2 ** (attempt - 1)))
                        + random.uniform(0.0, 0.25),
                    )
                    sleep_fn(delay)

        action["status"] = "failed"
        error_text = str(last_error)
        secret = os.getenv("AIHUBMIX_API_KEY", "")
        if secret:
            error_text = error_text.replace(secret, "[REDACTED]")
        return index, {
            "action_id": action.get("action_id"),
            "asset_id": action.get("asset_id"),
            "provider": "aihubmix",
            "status": "failed",
            "attempts": retries + 1,
            "error_type": type(last_error).__name__,
            "error": error_text,
        }

    aihubmix_count = sum(
        1 for action in actions if action.get("provider") == "aihubmix"
    )
    if actions:
        with ThreadPoolExecutor(
            max_workers=min(workers, max(1, aihubmix_count))
        ) as executor:
            futures = [
                executor.submit(execute_one, index, action)
                for index, action in enumerate(actions)
            ]
            for future in as_completed(futures):
                index, result = future.result()
                results[index] = result

    completed_results = [
        result
        for result in results
        if result is not None
    ]
    return {
        "schema_version": "1.0.0",
        "provider": manifest.get("provider"),
        "concurrency": workers,
        "max_retries": retries,
        "passed": not any(
            item["status"] == "failed" for item in completed_results
        ),
        "results": completed_results,
    }


def apply_execution_results(
    document: dict[str, Any],
    execution_report: dict[str, Any],
) -> None:
    results = {
        item.get("asset_id"): item
        for item in execution_report.get("results", [])
        if item.get("asset_id")
    }
    for slide in document.get("slides", []):
        assets = slide.get("visual_asset_refs")
        if assets is None:
            assets = slide.get("assets", [])
        for asset in assets:
            result = results.get(asset.get("asset_id"))
            if not result:
                continue
            asset["status"] = result["status"]
            if result["status"] == "completed":
                asset["resolved_path"] = result["path"]
                asset["sha256"] = result["sha256"]
