"""Kurulmuş bir tasarımı yeni ekranda açar, görüntü alır: tümü, seçim, ayırma ve kesit.

  ADRES=http://127.0.0.1:8771 .venv/bin/python testler/ui_bak.py cikti/<ad>/<seçenek>/ [PARCA_ADI] [etiket]
"""
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

ADRES = os.environ.get("ADRES", "http://127.0.0.1:8770")
CIKTI = pathlib.Path(__file__).parent / "ui"
CIKTI.mkdir(exist_ok=True)
klasor = sys.argv[1]
parca = sys.argv[2] if len(sys.argv) > 2 else None
etiket = sys.argv[3] if len(sys.argv) > 3 else "bak"
hatalar = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True,
                          args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    s = b.new_page(viewport={"width": 1680, "height": 1000})
    s.on("console", lambda m: hatalar.append(m.text) if m.type == "error" else None)
    s.on("pageerror", lambda e: hatalar.append(str(e)))
    s.goto(f"{ADRES}/?ac={klasor}", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=60000)
    s.wait_for_timeout(1500)
    print("model", s.evaluate("window.__model"), "çağrı", s.evaluate("window.__model.cagri()"), "üçgen", s.evaluate("window.__model.ucgen()"), "| durum", s.locator("#durum").inner_text())
    s.screenshot(path=str(CIKTI / f"{etiket}-1-tum.png"))
    s.click("#kesitac")
    s.wait_for_timeout(700)
    s.locator("#orta").screenshot(path=str(CIKTI / f"{etiket}-1b-tumkesit.png"))
    print("tüm makine kesiti", s.evaluate("window.__incele.durum()"), "çağrı", s.evaluate("window.__model.cagri()"))
    s.evaluate("window.__incele.ayarla(null)")
    if parca:
        s.evaluate(f"window.__incele.sec('{parca}')")
        s.wait_for_timeout(600)
        s.screenshot(path=str(CIKTI / f"{etiket}-2-secili.png"))
        s.evaluate(f"window.__incele.yaklas('{parca}', 4)")
        s.wait_for_timeout(600)
        s.locator("#orta").screenshot(path=str(CIKTI / f"{etiket}-2b-yakin.png"))
        s.evaluate(f"window.__incele.ayir('{parca}')")
        s.wait_for_timeout(600)
        s.screenshot(path=str(CIKTI / f"{etiket}-3-ayrik.png"))
        s.evaluate("window.__incele.ayarla('yan', 50, 'goster')")
        s.wait_for_timeout(600)
        s.locator("#orta").screenshot(path=str(CIKTI / f"{etiket}-4-kesit.png"))
        print("inceleme", s.evaluate("window.__incele.durum()"))
        k0 = s.evaluate("window.__incele.kare()")
        s.wait_for_timeout(1000)
        print("boşta çizilen kare (1 sn):", s.evaluate("window.__incele.kare()") - k0)
    b.close()
print("konsol hataları:", hatalar or "yok")
