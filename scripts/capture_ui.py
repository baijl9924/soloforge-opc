"""Headless Chrome visual verification script (desktop 1280x800 + mobile 390x844)."""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from soloforge.server import SoloForgeHandler, SoloForgeServer  # noqa: E402

SHOTS = ROOT / "screenshots"


def start_server() -> tuple[SoloForgeServer, str]:
    srv = SoloForgeServer(("127.0.0.1", 0), SoloForgeHandler, db_path=":memory:")
    host, port = srv.server_address
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://{host}:{port}"


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    srv, base = start_server()
    console_errors: list[str] = []
    page_errors: list[str] = []
    report: dict = {"url": base, "checks": {}}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage", "--font-render-hinting=none"],
            )

            # Desktop 1280x800
            ctx_d = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
            page = ctx_d.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.goto(base, wait_until="networkidle")
            page.wait_for_timeout(400)

            def check_overflow(label: str) -> None:
                dims = page.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, sh: document.body.scrollHeight })")
                report["checks"][label] = dims
                if dims["sw"] > dims["iw"] + 1:
                    raise RuntimeError(f"Horizontal overflow on {label}: {dims}")

            # Tab 1: Quoting & PERT
            check_overflow("desktop_tab1")
            page.screenshot(path=str(SHOTS / "tab1_desktop.png"), full_page=True)
            page.screenshot(path=str(SHOTS / "tab1_desktop_fold.png"), full_page=False)

            # Trigger 3-Agent Pipeline banner
            page.click("#btn-run-pipeline")
            page.wait_for_timeout(300)
            check_overflow("desktop_pipeline")
            page.screenshot(path=str(SHOTS / "pipeline_desktop_fold.png"), full_page=False)
            page.click("#btn-close-pipeline")

            # Tab 2: Contract Audit
            page.click("#tab-audit")
            page.wait_for_timeout(300)
            check_overflow("desktop_tab2")
            page.screenshot(path=str(SHOTS / "tab2_desktop.png"), full_page=True)

            # Tab 3: Cashflow stressed (+30d largest)
            page.click("#tab-cashflow")
            page.wait_for_timeout(250)
            page.click('#cf-preset-chips button[data-delay="30"]')
            page.wait_for_timeout(350)
            check_overflow("desktop_tab3")
            page.screenshot(path=str(SHOTS / "tab3_desktop.png"), full_page=True)

            # Tab 4: Benchmark & Arch
            page.click("#tab-bench")
            page.wait_for_timeout(350)
            check_overflow("desktop_tab4")
            page.screenshot(path=str(SHOTS / "tab4_desktop.png"), full_page=True)

            # EN toggle check
            page.click("#btn-lang-toggle")
            page.wait_for_timeout(250)
            page.click("#tab-quote")
            page.wait_for_timeout(250)
            check_overflow("desktop_en_tab1")
            page.screenshot(path=str(SHOTS / "tab1_desktop_en_fold.png"), full_page=False)
            ctx_d.close()

            # Mobile 390x844
            ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            mp = ctx_m.new_page()
            mp.on("console", lambda m: console_errors.append("mobile:" + m.text) if m.type == "error" else None)
            mp.on("pageerror", lambda e: page_errors.append("mobile:" + str(e)))
            mp.goto(base, wait_until="networkidle")
            mp.wait_for_timeout(400)

            def check_m_overflow(label: str) -> None:
                dims = mp.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, sh: document.body.scrollHeight })")
                report["checks"][label] = dims
                if dims["sw"] > dims["iw"] + 1:
                    raise RuntimeError(f"Horizontal overflow on {label}: {dims}")

            check_m_overflow("mobile_tab1")
            mp.screenshot(path=str(SHOTS / "tab1_mobile_fold.png"), full_page=False)

            mp.click("#tab-audit")
            mp.wait_for_timeout(300)
            check_m_overflow("mobile_tab2")
            mp.screenshot(path=str(SHOTS / "tab2_mobile_fold.png"), full_page=False)

            mp.click("#tab-cashflow")
            mp.wait_for_timeout(300)
            mp.click('#cf-preset-chips button[data-delay="30"]')
            mp.wait_for_timeout(300)
            check_m_overflow("mobile_tab3")
            mp.screenshot(path=str(SHOTS / "tab3_mobile_fold.png"), full_page=False)

            mp.click("#tab-bench")
            mp.wait_for_timeout(300)
            check_m_overflow("mobile_tab4")
            mp.screenshot(path=str(SHOTS / "tab4_mobile_fold.png"), full_page=False)

            ctx_m.close()
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()

    report["console_errors"] = console_errors
    report["page_errors"] = page_errors
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if console_errors or page_errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
