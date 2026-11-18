"""Yalnızca formla hızlı görünüm denetimi (dil modeli çağrılmaz)."""
import pathlib
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
CIKTI = pathlib.Path(__file__).parent / "ui"
CIKTI.mkdir(exist_ok=True)
hatalar = []
DEGER = {"boy_mm": "12000", "genislik_mm": "1000", "yukseklik_mm": "600", "yuk_kutle_kg": "800",
         "yuk_boy_mm": "1200", "yuk_en_mm": "1000", "kapasite_adet_saat": "120"}

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True,
                          args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    s = b.new_page(viewport={"width": 1680, "height": 950})
    s.on("console", lambda m: hatalar.append(f"[{m.type}] {m.text}") if m.type in ("error", "warning") else None)
    s.on("pageerror", lambda e: hatalar.append(f"[sayfa hatası] {e}"))
    s.goto("http://127.0.0.1:8770/", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=30000)
    for k, v in DEGER.items():
        s.fill("#f_" + k, v)
    s.click("#yeniden")
    s.wait_for_selector(".msj.iyi, .msj.hata", timeout=240000)
    s.wait_for_timeout(2500)
    print(s.locator(".msj").last.inner_text())
    print([t.replace("\n", " ") for t in s.locator("#sag .tur").all_inner_texts()])
    print(s.locator("#sag table").first.inner_text().replace("\n", " | ")[:700])
    s.screenshot(path=str(CIKTI / "6-palet.png"))
    b.close()
print("KONSOL/HATA:", len(hatalar), hatalar[:5])
