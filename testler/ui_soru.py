"""Önce sor, sonra kur akışı: cümle → sorular (görüntü) → bir cevabı serbest yaz → cevapla → hazır olunca kur.

  ADRES=http://127.0.0.1:8770 .venv/bin/python testler/ui_soru.py "<cümle>" [etiket] [serbest cevap]
"""
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

ADRES = os.environ.get("ADRES", "http://127.0.0.1:8770")
CIKTI = pathlib.Path(__file__).parent / "ui"
cumle = sys.argv[1]
etiket = sys.argv[2] if len(sys.argv) > 2 else "soru"
serbest = sys.argv[3] if len(sys.argv) > 3 else None
hatalar = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    s = b.new_page(viewport={"width": 1680, "height": 1300})
    s.on("pageerror", lambda e: hatalar.append(str(e)))
    s.goto(ADRES + "/", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=60000)
    s.fill("#cumle", cumle)
    s.click("#gonder")
    for tur in range(1, 5):
        s.wait_for_selector("#cevapla, #kur_onay", timeout=300000)
        s.wait_for_timeout(500)
        s.screenshot(path=str(CIKTI / f"{etiket}-tur{tur}.png"))
        sorular = [e.inner_text().split("\n")[0] for e in s.locator(".soru").all()]
        print(f"tur {tur}: {len(sorular)} soru:", sorular)
        if s.locator("#kur_onay").count():
            print("kararlar:", s.locator("#secenekler ul").inner_text().replace("\n", " | ")[:600])
            s.click("#kur_onay")
            break
        if serbest and tur == 1:                      # ilk soruya şık yerine serbest cevap yaz
            s.locator(".soru").first.locator("input.diger").fill(serbest)
        s.click("#cevapla")
        s.wait_for_selector("#cevapla", state="detached", timeout=60000)
    for h in range(1, 4):                             # hesap tutmazsa sistem seçenek sorar: önerilenle cevapla
        s.wait_for_selector("#durum.iyi, #durum.kotu, #cevapla", timeout=900000)
        if not s.locator("#cevapla").count():
            break
        s.wait_for_timeout(500)
        s.screenshot(path=str(CIKTI / f"{etiket}-hesap{h}.png"))
        print(f"hesap sorusu {h}:", [e.inner_text().replace("\n", " / ")[:300] for e in s.locator(".soru").all()])
        s.click("#cevapla")
        s.wait_for_selector("#cevapla", state="detached", timeout=60000)
    s.wait_for_selector("#durum.iyi, #durum.kotu", timeout=900000)
    s.wait_for_timeout(1500)
    print("durum:", s.locator("#durum").inner_text())
    s.screenshot(path=str(CIKTI / f"{etiket}-son.png"))
    b.close()
print("sayfa hataları:", hatalar or "yok")
