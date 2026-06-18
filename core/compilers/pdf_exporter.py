from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


def _find_chromium_browsers() -> list[str]:
    candidates = [
        shutil.which("chrome"),
        shutil.which("chromium"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    browsers: list[str] = []
    for candidate in candidates:
        if (
            candidate
            and Path(candidate).is_file()
            and candidate not in browsers
        ):
            browsers.append(candidate)
    return browsers


def _export_with_browser_cli(
    browser_path: str,
    html_path: Path,
    pdf_path: Path,
) -> None:
    with tempfile.TemporaryDirectory(prefix="report-takt-pdf-") as profile_dir:
        result = subprocess.run(
            [
                browser_path,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--user-data-dir={profile_dir}",
                f"--print-to-pdf={pdf_path.resolve()}",
                html_path.resolve().as_uri(),
            ],
            check=False,
            capture_output=True,
            timeout=60,
        )
    if result.returncode != 0 or not pdf_path.exists():
        raw_details = result.stderr or result.stdout
        details = raw_details.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Chromium PDF export failed with exit code {result.returncode}"
            + (f": {details}" if details else ".")
        )


def export_html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError:
        browsers = _find_chromium_browsers()
        if not browsers:
            raise RuntimeError(
                "PDF export requires Playwright or a local Edge/Chrome/Chromium "
                "installation."
            ) from None
        failures: list[str] = []
        for browser_path in browsers:
            try:
                _export_with_browser_cli(browser_path, html_path, pdf_path)
                return
            except RuntimeError as exc:
                failures.append(f"{browser_path}: {exc}")
        raise RuntimeError(
            "All local Chromium PDF exporters failed:\n"
            + "\n".join(failures)
        ) from None

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
            page.pdf(
                path=str(pdf_path),
                width="13.333in",
                height="7.5in",
                print_background=True,
                margin={
                    "top": "0",
                    "right": "0",
                    "bottom": "0",
                    "left": "0",
                },
            )
        finally:
            browser.close()
