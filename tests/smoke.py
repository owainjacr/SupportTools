"""Browser smoke tests for the static site; no real support data is used."""
import os
from pathlib import Path
from html.parser import HTMLParser
import subprocess
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]

class Inspect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.scripts = []
        self.script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate ID: {attrs['id']}"
            self.ids.add(attrs["id"])
        if tag == "script":
            self.script = []

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            self.scripts.append("".join(self.script))
            self.script = None

def main():
    inspector = Inspect()
    inspector.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        for i, source in enumerate(inspector.scripts):
            path = Path(tmp) / f"script-{i}.mjs"
            path.write_text(source, encoding="utf-8")
            subprocess.run(["node", "--check", str(path)], check=True)

    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as playwright:
            opts = {"executable_path": os.environ["CHROMIUM_PATH"]} if os.getenv("CHROMIUM_PATH") else {}
            browser = playwright.chromium.launch(**opts)
            context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            # Test the existing viewer end-to-end against deterministic parser fixtures.
            # The real CDN libraries are not contacted by this regression suite.
            page.route("https://cdn.jsdelivr.net/npm/postal-mime@*/dist/esm/postal-mime.js",
                       lambda route: route.fulfill(status=200, content_type="application/javascript",
                       headers={"Access-Control-Allow-Origin":"*"},
                       body='export default class { static async parse(){return {subject:"Fixture email",from:{name:"Example",address:"fixture@example.com"},to:[],headers:[{key:"subject",value:"Fixture email"}],text:"Fixture body",attachments:[]};} }'))
            page.route("https://cdn.jsdelivr.net/npm/@kenjiuno/msgreader-web-ng@*/+esm",
                       lambda route: route.fulfill(status=200, content_type="application/javascript",
                       headers={"Access-Control-Allow-Origin":"*"},
                       body='export default class {getFileData(){return {subject:"Fixture MSG",body:"Fixture MSG body",senderName:"Example",attachments:[],recipients:[]};}}'))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            nav = page.get_by_role("navigation")
            expect(page.locator("#home-tool")).to_be_visible()
            nav.get_by_role("button", name="Email viewer").click()
            page.locator("#file").set_input_files({"name":"fixture.eml","mimeType":"message/rfc822","buffer":b"Subject: Fixture email\r\n\r\nFixture body"})
            expect(page.locator("#subject")).to_have_text("Fixture email")
            page.locator("#tab-text").click()
            expect(page.locator("#textBody")).to_have_text("Fixture body")
            page.locator("#clear").click()
            page.locator("#file").set_input_files({"name":"fixture.msg","mimeType":"application/vnd.ms-outlook","buffer":bytes([208,207,17,224,161,177,26,225])})
            expect(page.locator("#subject")).to_have_text("Fixture MSG")
            page.locator("#clear").click()
            nav.get_by_role("button", name="Text anonymiser").click()
            page.locator("#r-source").fill("Participants\n  Alice Jones (alice@example.com)\n\nTicket assigned to: Owen Smith\n\n10:35 AM | Owen from Example: Hello Alice")
            expect(page.locator("#r-output")).to_have_value(__import__("re").compile("Operator O"))
            assert "alice@example.com" not in page.locator("#r-output").input_value()
            assert "Alice" not in page.locator("#r-output").input_value()
            nav.get_by_role("button", name="Markdown visualiser").click()
            page.locator("#md-example").click()
            expect(page.locator("#md-preview table")).to_be_visible()
            expect(page.locator("#md-preview input[type=checkbox]")).to_have_count(2)
            expect(page.locator("#md-preview pre")).to_contain_text("SELECT * FROM Example;")
            page.locator("#md-file").set_input_files({"name":"fixture.md","mimeType":"text/markdown","buffer":b"# Uploaded\n\n**Bold**\n\n<script>alert(1)</script>\n\n[bad](javascript:alert(1))\n\n![remote](https://example.com/test.png)"})
            expect(page.locator("#md-preview h1")).to_have_text("Uploaded")
            expect(page.locator("#md-preview strong")).to_have_text("Bold")
            assert page.locator("#md-preview script, #md-preview img, #md-preview a[href^=javascript]").count() == 0
            with page.expect_download() as download:
                page.locator("#md-save").click()
            assert download.value.suggested_filename == "fixture.md"
            assert download.value.path().read_bytes().startswith(b"# Uploaded")
            page.locator("[data-md-view=preview]").click()
            expect(page.locator("#md-source-pane")).to_be_hidden()
            page.locator("[data-md-view=split]").click()
            expect(page.locator("#md-source-pane")).to_be_visible()
            nav.get_by_role("button", name="Text anonymiser").click()
            expect(page.locator("#r-copy")).to_be_enabled()
            nav.get_by_role("button", name="Markdown visualiser").click()
            expect(page.locator("#md-preview h1")).to_have_text("Uploaded")
            for width in (390, 1440):
                page.set_viewport_size({"width":width,"height":900})
                for name in ("Home", "Email viewer", "Text anonymiser", "Markdown visualiser"):
                    nav.get_by_role("button", name=name, exact=True).click()
                    page.wait_for_timeout(100)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, name)
            assert not errors, errors
            browser.close()
            print("All syntax, navigation, email fixture, anonymisation and Markdown smoke tests passed.")
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
