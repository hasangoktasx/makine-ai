"""Arayüzü ekranda, görünür bir Chrome penceresinde adım adım kullanır."""
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=False, slow_mo=120, args=["--start-maximized"])
    ctx = b.new_context(no_viewport=True)
    s = ctx.new_page()
    s.goto("http://127.0.0.1:8770/", wait_until="networkidle")
    s.wait_for_function("window.__hazir === true", timeout=30000)
    s.wait_for_timeout(2000)

    # 1) cümleyi harf harf yaz
    s.click("#cumle")
    s.keyboard.type("6 metre boyunda, 60 cm genişlikte, 80 cm yüksekte motorlu rulolu konveyör. "
                    "50 kiloluk 40x60 koliler taşınacak, saatte 600 koli.", delay=35)
    s.wait_for_timeout(1200)
    s.click("#gonder")
    s.wait_for_selector(".msj.iyi, .msj.hata", timeout=240000)
    print("1)", s.locator(".msj").last.inner_text())
    s.wait_for_timeout(2500)

    # 2) modeli fareyle döndür
    kutu = s.locator("#orta canvas").bounding_box()
    cx, cy = kutu["x"] + kutu["width"] / 2, kutu["y"] + kutu["height"] / 2
    s.mouse.move(cx, cy)
    s.mouse.down()
    for i in range(40):
        s.mouse.move(cx + i * 9, cy - i * 1.5)
        s.wait_for_timeout(35)
    s.mouse.up()
    s.wait_for_timeout(1500)
    s.mouse.wheel(0, -500)
    s.wait_for_timeout(2500)

    # 3) sağ paneli gez
    for y in (350, 750, 1150, 1600, 0):
        s.locator("#sag").evaluate("(e, y) => e.scrollTo({ top: y, behavior: 'smooth' })", y)
        s.wait_for_timeout(2600)

    # 4) değişiklik iste
    s.click("#cumle")
    s.keyboard.type("yüksekliği 100 cm yap, boyu 4 metre olsun", delay=45)
    s.wait_for_timeout(1000)
    s.click("#gonder")
    s.wait_for_function("document.querySelectorAll('.msj.iyi').length >= 2 || document.querySelectorAll('.msj.hata').length > 0",
                        timeout=240000)
    print("2)", s.locator(".msj").last.inner_text())
    print("   form:", {i.get_attribute("id")[2:]: i.input_value() for i in s.locator("#form input").all()})
    s.wait_for_timeout(3000)

    # 5) teknik resmi yeni sekmede aç
    s.locator("#sag").evaluate("e => e.scrollTo({ top: 520, behavior: 'smooth' })")
    s.wait_for_timeout(2000)
    with ctx.expect_page() as yeni:
        s.click("#resim")
    yeni.value.wait_for_timeout(9000)
    print("3) teknik resim sekmesi:", yeni.value.url.split("/")[-1])
    s.bring_to_front()
    s.wait_for_timeout(45000)   # pencere bir süre açık kalsın
    b.close()
print("bitti")
