"""Check the live metadata UI and report download without live GitHub calls."""
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(folder)))
    Thread(target=server.serve_forever, daemon=True).start()
    data = {"changed_files": 2, "additions": 2, "deletions": 1,
            "body": ("## Summary\nFix the incorrect calculation when the input value is empty.\n\n"
                     "## Reproduction\nOn main, the wrong answer fails on zero inputs.\n"
                     "## Evidence\nThe targeted test now passes with the fix.\nNo AI was used.")}
    entries = [{"filename": "calc.py", "status": "modified", "additions": 1, "patch": "-x=1\n+x=2"},
               {"filename": "test_calc.py", "status": "added", "additions": 1, "patch": "+assert calc() == 2"}]
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=os.getenv("PULLFLIGHT_TEST_BROWSER") or None)
            page = browser.new_page(viewport={"width": 1440, "height": 900},
                                    permissions=["clipboard-read", "clipboard-write"])
            page.context.route("https://api.github.com/**", lambda route: route.fulfill(
                status=200, json=entries if "/files?" in route.request.url else data,
                headers={"access-control-allow-origin": "*"}))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.wait_for_function("document.querySelector('#mode').textContent === 'Saved example'")
            assert page.locator("#result").inner_text() == "4 of 5 signals present"
            assert page.locator("#status").inner_text().startswith("Captured ")
            assert page.evaluate("document.fonts.ready.then(() => document.fonts.check('700 24px Space Grotesk'))")
            for width, height in ((1440, 900), (1024, 768), (768, 1024), (375, 812)):
                page.set_viewport_size({"width": width, "height": height})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator(".example").first.click()
            page.wait_for_function("!document.querySelector('#run').disabled", timeout=90000)
            result = page.locator("#result").inner_text()
            assert result == "5 of 5 signals present", page.locator("#status").inner_text()
            assert page.locator("#mode").inner_text() == "Live preview"
            assert page.locator("#score").inner_text() == "5"
            assert page.locator("#checks .check").count() == 5
            with page.expect_download() as download:
                page.locator("#download").click()
            assert download.value.suggested_filename == "pullflight-report.md"
            page.locator("#share").click()
            assert "pr=" in page.evaluate("navigator.clipboard.readText()")
            page.locator("#copy").click()
            assert page.evaluate("navigator.clipboard.readText()").startswith("pipx install")
            page.locator("#pr").fill("https://example.com")
            page.locator("#run").click()
            assert page.locator("#result").inner_text() == "Could not analyze PR"
            assert not page.locator("#actions").is_visible()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            print("Static browser preview and report download passed")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
