#!/usr/bin/env python3
"""Capture 1440x900 Playwright Chrome screenshots of the OpenFour Sealed Launch WebCrypto verifier & proof pages."""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DEMO_DIR = DOCS_DIR / "demo"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def main() -> int:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"

        errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)

            page.goto(f"{base_url}/index.html", wait_until="networkidle", timeout=20000)
            page.wait_for_function(
                "() => document.getElementById('verify-status')?.textContent?.includes('BROWSER WEBCRYPTO PASS')",
                timeout=10000,
            )
            page.wait_for_timeout(200)

            top_out = DEMO_DIR / "dashboard_top.png"
            page.screenshot(path=str(top_out), full_page=False)
            print(f"[ok] Saved {top_out} ({top_out.stat().st_size} bytes)")

            dash_full = DEMO_DIR / "openfour_dashboard.png"
            page.screenshot(path=str(dash_full), full_page=True)
            print(f"[ok] Saved {dash_full} ({dash_full.stat().st_size} bytes)")

            # Click Verify Proof on the 4th bidder row and scroll to show table + WebCrypto verifier output
            buttons = page.locator("button.btn-sm")
            if buttons.count() >= 4:
                buttons.nth(3).click()
            else:
                buttons.first.click()
            page.wait_for_function(
                "() => document.getElementById('verify-status')?.textContent?.includes('BROWSER WEBCRYPTO PASS')",
                timeout=10000,
            )
            verifier_el = page.locator(".verifier")
            verifier_el.scroll_into_view_if_needed()
            page.evaluate("window.scrollBy(0, -140)")
            page.wait_for_timeout(250)
            ver_out = DEMO_DIR / "dashboard_verifier.png"
            page.screenshot(path=str(ver_out), full_page=False)
            print(f"[ok] Saved {ver_out} ({ver_out.stat().st_size} bytes)")

            page.goto(f"{base_url}/proof.html", wait_until="networkidle", timeout=20000)
            page.wait_for_timeout(250)
            proof_top = DEMO_DIR / "proof_top.png"
            page.screenshot(path=str(proof_top), full_page=False)
            print(f"[ok] Saved {proof_top} ({proof_top.stat().st_size} bytes)")

            proof_full = DEMO_DIR / "openfour_proof.png"
            page.screenshot(path=str(proof_full), full_page=True)
            print(f"[ok] Saved {proof_full} ({proof_full.stat().st_size} bytes)")

            browser.close()
        httpd.shutdown()
        if errors:
            raise RuntimeError(f"Browser errors encountered: {errors}")
        print("[ok] 0 console/page errors during WebCrypto verification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
