#!/usr/bin/env python3
"""Headless test: serve locally, wrap 3 wallets, download PNG, screenshot."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.expanduser("~/workspace/poidh-1592")
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8947), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

BENK = "0xfbeA0dDFf94c152a45AE22e7408488C4c8Ba03af"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.path.expanduser('~/.cache/ms-playwright/chromium-1148/chrome-linux/chrome'), args=['--no-sandbox'])
    pg = b.new_page(viewport={"width": 1280, "height": 1600})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"http://127.0.0.1:8947/?a={BENK}")
    pg.wait_for_selector("#r-grid .stat b")
    print("BENK head:", pg.inner_text("#r-head"))
    print("BENK stats:", pg.inner_text("#r-grid").replace("\n", " | "))
    print("BENK verdict:", pg.inner_text("#r-verdict h3"))
    print("BENK lists:", pg.inner_text("#r-lists")[:400].replace("\n", " | "))
    with pg.expect_download() as dl:
        pg.click("#dl")
    dl.value.save_as(os.path.join(ROOT, "download-test.png"))
    print("download ok:", os.path.getsize(os.path.join(ROOT, "download-test.png")), "bytes")
    pg.screenshot(path=os.path.join(ROOT, "claim-screenshot.png"))
    # confessed agent example button
    pg.click("[data-ex]:nth-child(2)")
    pg.wait_for_timeout(400)
    print("AGENT addr:", pg.inner_text("#r-addr"))
    print("AGENT verdict:", pg.inner_text("#r-verdict h3"))
    print("AGENT stats:", pg.inner_text("#r-grid").replace("\n", " | "))
    # empty wallet
    pg.fill("#q", "0x000000000000000000000000000000000000dEaD")
    pg.click("button[type=submit]")
    pg.wait_for_timeout(400)
    print("EMPTY head:", pg.inner_text("#r-head"))
    print("EMPTY verdict:", pg.inner_text("#r-verdict h3"))
    # mobile
    pg2 = b.new_page(viewport={"width": 390, "height": 844})
    pg2.goto(f"http://127.0.0.1:8947/?a={BENK}")
    pg2.wait_for_selector("#r-grid .stat b")
    pg2.screenshot(path=os.path.join(ROOT, "mobile-test.png"))
    print("mobile ok")
    print("pageerrors:", errors)
    b.close()
srv.shutdown()
