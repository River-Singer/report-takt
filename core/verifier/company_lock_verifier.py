from __future__ import annotations

from typing import Any


def validate_company_lock(company_ir: dict[str, Any], brand_chrome_ir: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    company = company_ir.get("company", {})
    company_id = company.get("company_id")

    if not company.get("chrome_lock", False):
        issues.append({"severity": "error", "code": "CHROME_LOCK_DISABLED"})
    if brand_chrome_ir.get("company_id") != company_id:
        issues.append({
            "severity": "error",
            "code": "COMPANY_ID_MISMATCH",
            "company_id": company_id,
            "chrome_company_id": brand_chrome_ir.get("company_id"),
        })
    return issues
