"""Arayüzü bu bilgisayardaki Chrome ile (görünmez kipte) uçtan uca dener."""
import pathlib
import sys
import time

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
CIKTI = pathlib.Path(__file__).parent / "ui"
CIKTI.mkdir(exist_ok=True)
hatalar = []

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True,
                          args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    s = b.new_page(viewport={"width": 1680, "height": 950})
    s.on("console", lambda m: hatalar.append(f"[{m.type}] {m.text}") if m.type in ("error", "warning") else None)
    s.on("pageerror", lambda e: hatalar.append(f"[sayfa hatası] {e}"))
    s.on("requestfailed", lambda r: hatalar.append(f"[istek başarısız] {r.url}"))

    s.goto("http://127.0.0.1:8770/", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=30000)
    print("form alanı:", s.locator("#form input").count())
    s.screenshot(path=str(CIKTI / "1-bos.png"))

    # 1) eksik cümle
    s.fill("#cumle", "5 metre rulolu konveyör lazım, 30 kiloluk koliler taşınacak")
    t = time.time()
    s.click("#gonder")
    s.wait_for_selector(".msj.uyari, .msj.hata", timeout=180000)
    print("1) eksik cümle", round(time.time() - t), "sn ->", s.locator(".msj").last.inner_text().replace("\n", " | "))
    s.screenshot(path=str(CIKTI / "2-eksik.png"))

    # 2) tam cümle
    s.fill("#cumle", "6 metre boyunda, 60 cm genişlikte, 80 cm yüksekte motorlu rulolu konveyör. "
                     "50 kiloluk 40x60 koliler taşınacak, saatte 600 koli.")
    t = time.time()
    s.click("#gonder")
    s.wait_for_selector(".msj.iyi, .msj.hata >> nth=-1", timeout=240000)
    s.wait_for_function("window.__model && document.querySelector('#resim')", timeout=60000)
    s.wait_for_timeout(2500)
    print("2) tam cümle", round(time.time() - t), "sn ->", s.locator(".msj").last.inner_text())
    print("   form:", {i.get_attribute("id"): i.input_value() for i in s.locator("#form input").all()})
    print("   model:", s.evaluate("window.__model"), "| durum:", s.locator("#durum").inner_text())
    print("   sağ panel başlıkları:", s.locator("#sag h2").all_inner_texts())
    print("   dosya bağlantısı:", s.locator("#sag a.dosya").count(), "| düğme:", s.locator("#gonder").inner_text())
    s.screenshot(path=str(CIKTI / "3-tasarim.png"))

    # bağlantılar gerçekten açılıyor mu
    for a in s.locator("#sag a.dosya").all():
        url = "http://127.0.0.1:8770/" + a.get_attribute("href")
        y = s.request.get(url)
        print("   ", y.status, len(y.body()), "bayt", a.inner_text())

    # 3) değişiklik
    s.fill("#cumle", "yüksekliği 100 cm yap")
    t = time.time()
    s.click("#gonder")
    s.wait_for_function("document.querySelectorAll('.msj.iyi').length >= 2 || document.querySelectorAll('.msj.hata').length > 0",
                        timeout=240000)
    s.wait_for_timeout(2500)
    print("3) değişiklik", round(time.time() - t), "sn ->", s.locator(".msj").last.inner_text())
    print("   form:", {i.get_attribute("id"): i.input_value() for i in s.locator("#form input").all()})
    s.screenshot(path=str(CIKTI / "4-degisiklik.png"))

    # 4) yalnız formla
    s.fill("#f_boy_mm", "3000")
    t = time.time()
    s.click("#yeniden")
    s.wait_for_function("document.querySelectorAll('.msj.iyi').length >= 3 || document.querySelectorAll('.msj.hata').length > 0",
                        timeout=120000)
    print("4) formla", round(time.time() - t), "sn ->", s.locator(".msj").last.inner_text())
    s.locator("#sag").evaluate("e => e.scrollTop = 520")
    s.wait_for_timeout(1500)
    s.screenshot(path=str(CIKTI / "5-form.png"))
    b.close()

print("KONSOL/HATA:", len(hatalar))
for h in hatalar[:15]:
    print("  ", h[:220])
