from __future__ import annotations

import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
ATOMIC_REGISTRY = ROOT / "skills/ppt-json-authoring/atomic_registry.yaml"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def load_registered_expert_roles(
    registry_path: Path = ATOMIC_REGISTRY,
) -> dict[str, str]:
    text = registry_path.read_text(encoding="utf-8")
    roles: dict[str, str] = {}
    current_role: str | None = None
    in_atomic_skills = False
    for line in text.splitlines():
        if line.strip() == "atomic_skills:":
            in_atomic_skills = True
            continue
        if not in_atomic_skills:
            continue
        role_match = re.match(r"^  ([a-zA-Z0-9_]+):\s*$", line)
        if role_match:
            current_role = role_match.group(1)
            roles[current_role] = ""
            continue
        prompt_match = re.match(r"^    prompt:\s+(.+?)\s*$", line)
        if current_role and prompt_match:
            roles[current_role] = prompt_match.group(1)
    return roles


class ExpertRuntimeTracer:
    def __init__(
        self,
        run_id: str,
        registered_roles: dict[str, str] | None = None,
    ):
        self.run_id = run_id
        role_registry = registered_roles or load_registered_expert_roles()
        self._traces: dict[str, dict[str, Any]] = {
            role_id: {
                "role_id": role_id,
                "prompt_file": prompt_file,
                "registered": True,
                "callable": False,
                "invoked": False,
                "output_valid": False,
                "output_consumed": False,
                "affected_final_json": False,
                "input_artifact_ids": [],
                "output_artifact_ids": [],
                "started_at": None,
                "ended_at": None,
                "changed_fields": [],
                "decision": "skipped",
                "reason": "not_wired_to_runtime",
            }
            for role_id, prompt_file in role_registry.items()
        }

    def begin(
        self,
        role_id: str,
        *,
        input_artifact_ids: list[str] | None = None,
    ) -> None:
        trace = self._trace(role_id)
        trace.update(
            {
                "callable": True,
                "invoked": True,
                "input_artifact_ids": list(input_artifact_ids or []),
                "started_at": _now(),
                "ended_at": None,
                "decision": "used",
                "reason": "",
            }
        )

    def complete(
        self,
        role_id: str,
        *,
        output_artifact_ids: list[str] | None = None,
        output_valid: bool = True,
        output_consumed: bool = False,
        affected_final_json: bool = False,
        changed_fields: list[str] | None = None,
        reason: str = "",
    ) -> None:
        trace = self._trace(role_id)
        if not trace["invoked"]:
            self.begin(role_id)
        trace.update(
            {
                "output_artifact_ids": list(output_artifact_ids or []),
                "output_valid": output_valid,
                "output_consumed": output_consumed,
                "affected_final_json": affected_final_json,
                "ended_at": _now(),
                "changed_fields": list(changed_fields or []),
                "decision": "used" if output_valid else "failed",
                "reason": reason,
            }
        )

    def mark_consumed(
        self,
        role_id: str,
        *,
        affected_final_json: bool,
        changed_fields: list[str] | None = None,
    ) -> None:
        trace = self._trace(role_id)
        trace["output_consumed"] = True
        trace["affected_final_json"] = affected_final_json
        if changed_fields:
            trace["changed_fields"] = list(
                dict.fromkeys([*trace["changed_fields"], *changed_fields])
            )

    def skip(
        self,
        role_id: str,
        reason: str,
        *,
        callable: bool = False,
    ) -> None:
        trace = self._trace(role_id)
        trace.update(
            {
                "callable": callable,
                "invoked": False,
                "output_valid": False,
                "output_consumed": False,
                "affected_final_json": False,
                "started_at": None,
                "ended_at": None,
                "decision": "skipped",
                "reason": reason,
            }
        )

    def fail(self, role_id: str, error: str) -> None:
        trace = self._trace(role_id)
        if not trace["invoked"]:
            self.begin(role_id)
        trace.update(
            {
                "output_valid": False,
                "output_consumed": False,
                "affected_final_json": False,
                "ended_at": _now(),
                "decision": "failed",
                "reason": "runtime_error",
                "error": error,
            }
        )

    def report(self) -> dict[str, Any]:
        traces = [
            deepcopy(self._traces[role_id])
            for role_id in sorted(self._traces)
        ]
        return {
            "schema_version": "1.0.0",
            "run_id": self.run_id,
            "registered_role_count": len(self._traces),
            "trace_count": len(traces),
            "all_registered_roles_traced": len(traces) == len(self._traces),
            "metrics": {
                "invoked_role_count": sum(
                    1 for item in traces if item["invoked"]
                ),
                "consumed_output_role_count": sum(
                    1 for item in traces if item["output_consumed"]
                ),
                "final_json_effect_role_count": sum(
                    1 for item in traces if item["affected_final_json"]
                ),
                "skipped_role_count": sum(
                    1 for item in traces if item["decision"] == "skipped"
                ),
                "failed_role_count": sum(
                    1 for item in traces if item["decision"] == "failed"
                ),
            },
            "traces": traces,
        }

    def _trace(self, role_id: str) -> dict[str, Any]:
        if role_id not in self._traces:
            raise KeyError(f"Unregistered expert role: {role_id}")
        return self._traces[role_id]


def derive_skill_state(
    runtime_trace: dict[str, Any],
) -> dict[str, str]:
    states: dict[str, str] = {}
    for trace in runtime_trace.get("traces", []):
        role_id = trace["role_id"]
        if trace.get("decision") == "failed":
            states[role_id] = "failed"
        elif not trace.get("invoked"):
            states[role_id] = "skipped"
        elif not trace.get("output_valid"):
            states[role_id] = "output_invalid"
        elif not trace.get("output_consumed"):
            states[role_id] = "output_not_consumed"
        elif not trace.get("affected_final_json"):
            states[role_id] = "no_final_effect"
        else:
            states[role_id] = "completed"
    return states


def merge_render_runtime_trace(
    runtime_trace: dict[str, Any],
    repair_audit: dict[str, Any],
) -> dict[str, Any]:
    merged = deepcopy(runtime_trace)
    traces = {
        item["role_id"]: item for item in merged.get("traces", [])
    }
    attempts = repair_audit.get("attempts", [])
    actions = repair_audit.get("repair_actions_applied", [])
    now = _now()

    def mark(
        role_id: str,
        *,
        invoked: bool,
        output_artifact_ids: list[str],
        changed_fields: list[str],
        affected_final_json: bool,
        reason: str,
    ) -> None:
        trace = traces.get(role_id)
        if trace is None:
            return
        if not invoked:
            trace.update(
                {
                    "callable": True,
                    "invoked": False,
                    "decision": "skipped",
                    "reason": reason,
                }
            )
            return
        trace.update(
            {
                "callable": True,
                "invoked": True,
                "output_valid": True,
                "output_consumed": True,
                "affected_final_json": affected_final_json,
                "input_artifact_ids": [
                    "renderer/page_quality_review.json"
                ],
                "output_artifact_ids": output_artifact_ids,
                "started_at": now,
                "ended_at": now,
                "changed_fields": changed_fields,
                "decision": "used",
                "reason": reason,
            }
        )

    mark(
        "repair_planner",
        invoked=bool(attempts),
        output_artifact_ids=["renderer/layout_repair.json"],
        changed_fields=["repair_actions"],
        affected_final_json=bool(actions),
        reason=(
            "structured_repair_actions_generated"
            if attempts
            else "first_pass_quality_gate_approved"
        ),
    )
    mark(
        "layout_repair",
        invoked=bool(actions),
        output_artifact_ids=[
            "renderer/final_deck_json.repaired.json",
            "renderer/layout_ir.json",
        ],
        changed_fields=sorted(
            {
                field
                for action in actions
                for field in action.get("changed_fields", [])
            }
        ),
        affected_final_json=bool(actions),
        reason=(
            "repair_actions_applied_and_layout_regenerated"
            if actions
            else "no_layout_repair_required"
        ),
    )
    mark(
        "page_quality_critic_second_pass",
        invoked=bool(attempts),
        output_artifact_ids=[
            "renderer/page_quality_review.second_pass.json"
        ],
        changed_fields=["quality_gate.final_decision"],
        affected_final_json=bool(attempts),
        reason=(
            "repaired_artifacts_rechecked"
            if attempts
            else "no_second_pass_required"
        ),
    )
    trace_values = list(traces.values())
    merged["metrics"] = {
        "invoked_role_count": sum(
            1 for item in trace_values if item["invoked"]
        ),
        "consumed_output_role_count": sum(
            1 for item in trace_values if item["output_consumed"]
        ),
        "final_json_effect_role_count": sum(
            1 for item in trace_values if item["affected_final_json"]
        ),
        "skipped_role_count": sum(
            1 for item in trace_values if item["decision"] == "skipped"
        ),
        "failed_role_count": sum(
            1 for item in trace_values if item["decision"] == "failed"
        ),
    }
    return merged
