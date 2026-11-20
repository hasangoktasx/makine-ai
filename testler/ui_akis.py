"""Yeni ekranda uçtan uca akış: cümle yaz, tasarla, parça ağacı, çizim sekmesi.

  ADRES=http://127.0.0.1:8771 .venv/bin/python testler/ui_akis.py "<cümle>" [etiket]
"""
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

ADRES = os.environ.get("ADRES", "http://127.0.0.1:8770")
CIKTI = pathlib.Path(__file__).parent / "ui"
CIKTI.mkdir(exist_ok=True)
cumle = sys.argv[1]
etiket = sys.argv[2] if len(sys.argv) > 2 else "akis"
hatalar = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True,
                          args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    s = b.new_page(viewport={"width": 1680, "height": 1000})
    s.on("pageerror", lambda e: hatalar.append(str(e)))
    s.goto(ADRES + "/", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=60000)
    s.screenshot(path=str(CIKTI / f"{etiket}-0-bos.png"))
    s.fill("#cumle", cumle)
    s.click("#gonder")
    try:
        s.wait_for_selector("#durum.iyi, #durum.kotu, .msj.hata, .msj.uyari", timeout=400000)
        s.wait_for_selector("#durum.iyi, #durum.kotu", timeout=400000)
    except Exception as e:
        print("beklerken:", str(e)[:120])
    s.wait_for_timeout(1500)
    print("durum:", s.locator("#durum").inner_text() if s.locator("#durum").is_visible() else "-")
    print("notlar:", [e.inner_text() for e in s.locator(".msj").all()])
    s.screenshot(path=str(CIKTI / f"{etiket}-1-tasarim.png"))
    if s.evaluate("!!window.__model"):
        s.click("#sol [data-sekme=agac]")
        s.locator("#s_agac .yaprak").first.click()
        s.wait_for_timeout(500)
        s.screenshot(path=str(CIKTI / f"{etiket}-2-agac.png"))
        s.click("#sag [data-sekme=dosya]")
        s.wait_for_timeout(800)
        s.screenshot(path=str(CIKTI / f"{etiket}-3-dosya.png"))
    b.close()
print("sayfa hataları:", hatalar or "yok")
