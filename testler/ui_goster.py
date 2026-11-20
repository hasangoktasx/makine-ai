"""Ekranı kullanıcının önünde, görünür pencerede açar ve bir cümleyi yazıp tasarlatır. Pencere açık kalır.

  ADRES=http://127.0.0.1:8770 .venv/bin/python testler/ui_goster.py ["<cümle>"]
"""
import os
import sys

from playwright.sync_api import sync_playwright

ADRES = os.environ.get("ADRES", "http://127.0.0.1:8770")
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=False, args=["--start-maximized"])
    s = b.new_context(no_viewport=True).new_page()
    s.goto(ADRES + "/", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=60000)
    cumle = sys.argv[1] if len(sys.argv) > 1 else s.locator("#ornekler button").first.get_attribute("data-ornek")
    s.fill("#cumle", cumle)
    s.click("#gonder")
    s.wait_for_selector("#durum.iyi, #durum.kotu", timeout=600000)
    print(s.locator("#durum").inner_text())
    s.wait_for_timeout(3600 * 1000)
