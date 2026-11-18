"""Genel görünüş resmi (A3): ön, üst, yan görünüş, tahrik ucu detayı, izometrik, antet.

Görünüşler modelden gizli çizgi ayıklamasıyla üretilir; ölçüler modelin kendi zarfından ve
paketin verdiği bilgiden gelir. Ayrıca aynı görünüşler 1:1 DXF olarak, sac parçalar da lazer
kesim DXF'i olarak yazılır.
"""
import datetime
import re

from build123d import ExportDXF, GeomType, Location, Unit
from PIL import Image, ImageDraw

from .sayfa import Sayfa

GORUNUS = {
    "on": ((0, -1, 0), (0, 0, 1)),
    "ust": ((0, 0, 1), (0, 1, 0)),
    "yan": ((-1, 0, 0), (0, 0, 1)),
    "izo": ((-1.0, -1.3, 0.75), (0, 0, 1)),
}
KOYU = (20, 30, 45)


def _noktalar(kenar):
    ts = (0.0, 1.0) if kenar.geom_type == GeomType.LINE else [i / 16 for i in range(17)]
    return [(p.X, p.Y) for p in (kenar.position_at(t) for t in ts)]


def goruntule(montaj, ad):
    yon, ust = GORUNUS[ad]
    k = montaj.bounding_box()
    m, r = k.center(), k.diagonal
    goz = (m.X + yon[0] * r, m.Y + yon[1] * r, m.Z + yon[2] * r)
    gor, _gizli = montaj.project_to_viewport(goz, viewport_up=ust, look_at=(m.X, m.Y, m.Z))
    cz = [_noktalar(e) for e in gor]
    us = [p[0] for c in cz for p in c]
    vs = [p[1] for c in cz for p in c]
    return dict(cizgi=cz, kenar=gor, u0=min(us), u1=max(us), v0=min(vs), v1=max(vs))


def _kirp(p, q, kutu):
    """Doğru parçasını dikdörtgene kırpar (Liang–Barsky). Dışarıdaysa None."""
    x0, y0, x1, y1 = kutu
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq < 0:
                return None
        else:
            t = qq / pp
            if pp < 0:
                if t > t1:
                    return None
                t0 = max(t0, t)
            else:
                if t < t0:
                    return None
                t1 = min(t1, t)
    return (p[0] + t0 * dx, p[1] + t0 * dy), (p[0] + t1 * dx, p[1] + t1 * dy)


def _yerlestir(sf, g, px, py, olcek, kal=0.25, pencere=None):
    """Görünüşü kâğıda basar. pencere=(a0,b0,a1,b1) görünüşün sol-alt köşesine göre mm (model)."""
    yuk = (pencere[3] - pencere[1]) if pencere else (g["v1"] - g["v0"])
    a0, b0 = (pencere[0], pencere[1]) if pencere else (0.0, 0.0)
    for c in g["cizgi"]:
        pts = [(u - g["u0"], v - g["v0"]) for u, v in c]
        if pencere:
            for i in range(len(pts) - 1):
                k = _kirp(pts[i], pts[i + 1], pencere)
                if k:
                    sf.cizgi([(px + (a - a0) / olcek, py + (yuk - (b - b0)) / olcek) for a, b in k], kal, renk=KOYU)
        else:
            sf.cizgi([(px + a / olcek, py + (yuk - b) / olcek) for a, b in pts], kal, renk=KOYU)


def png(g, yol, genislik=1800):
    """İzometrik önizleme."""
    pay = 40
    olcek = (genislik - 2 * pay) / (g["u1"] - g["u0"])
    yukseklik = int((g["v1"] - g["v0"]) * olcek + 2 * pay)
    img = Image.new("RGB", (genislik, yukseklik), "white")
    ciz = ImageDraw.Draw(img)
    for c in g["cizgi"]:
        ciz.line([(pay + (u - g["u0"]) * olcek, yukseklik - pay - (v - g["v0"]) * olcek) for u, v in c],
                 fill=KOYU, width=2)
    img.save(yol)


def _olcek_sec(lz, wz, hz):
    return next((s for s in (5, 10, 20, 25, 50, 100, 200) if lz / s <= 262 and (hz + wz) / s <= 80), 200)


def genel_gorunus(sonuc, paket, gorunusler, rapor):
    istek, h = sonuc["istek"], sonuc["hesap"]
    xmin, ymin, zmin, xmax, ymax, zmax = sonuc["zarf"]
    lz, wz, hz = xmax - xmin, ymax - ymin, zmax - zmin
    b = paket.resim_bilgisi(istek, sonuc["secim"], h)
    on, ust, yan, izo = (gorunusler[a] for a in ("on", "ust", "yan", "izo"))
    S = _olcek_sec(lz, wz, hz)
    sf = Sayfa(420, 297)
    sf.kutu(10, 10, 400, 277, 0.5)

    px, py = 32.0, 36.0
    fx = lambda X: px + (X - xmin) / S           # noqa: E731
    fz = lambda Z: py + (zmax - Z) / S           # noqa: E731

    # --- Ön görünüş
    sf.yazi(px, py - 9, "ÖN GÖRÜNÜŞ", 2.6, kalin=True)
    sf.yazi(px + 30, py - 9, b["ust_not"], 2.4)
    _yerlestir(sf, on, px, py, S)
    sf.cizgi([(fx(xmin) - 4, fz(0)), (fx(xmax) + 4, fz(0))], 0.13)
    kot, boy = b["kot"], b["boy"]
    noktalar = [0.0] + list(b["istasyonlar"]) + [boy]
    for a, c in zip(noktalar, noktalar[1:]):
        sf.olcu_yatay(fx(a), fx(c), fz(0), fz(0) + 6, f"{c - a:.0f}", 2.2)
    sf.olcu_yatay(fx(0), fx(boy), fz(0) + 6, fz(0) + 12.5, f"{boy:.0f}")
    sf.olcu_dusey(fz(kot), fz(0), fx(xmin), fx(xmin) - 7, f"{kot:.0f}")

    # --- Yan görünüş (ön görünüşün sağında)
    sx = fx(xmax) + 26
    sf.yazi(sx, py - 9, "YAN GÖRÜNÜŞ", 2.6, kalin=True)
    _yerlestir(sf, yan, sx, py, S)
    sf.olcu_yatay(sx, sx + wz / S, fz(0), fz(0) + 6, f"{wz:.0f}")

    # --- Üst görünüş (ön görünüşün altında)
    ty = fz(0) + 28
    uy = lambda Y: ty + (ymax - Y) / S           # noqa: E731
    sf.yazi(px, ty - 4, "ÜST GÖRÜNÜŞ", 2.6, kalin=True)
    _yerlestir(sf, ust, px, ty, S)
    fg = b["faydali_genislik"]
    sf.olcu_dusey(uy(fg / 2), uy(-fg / 2), fx(xmin), fx(xmin) - 7, f"{fg:.0f}")
    sf.olcu_dusey(uy(ymax), uy(ymin), fx(xmax), fx(xmax) + 8, f"{wz:.0f}")

    # --- Detay A: tahrik ucu, ön görünüşten kırpılmış
    d = b["detay"]
    Sd = 5
    da = (d["x"][0] - xmin, d["z"][0] - zmin, d["x"][1] - xmin, d["z"][1] - zmin)
    dw, dh = (da[2] - da[0]) / Sd, (da[3] - da[1]) / Sd
    dy = max(ty + wz / S + 20, 150.0)
    dx = px
    sf.yazi(dx, dy - 3, f"DETAY A   ölçek 1:{Sd}", 2.6, kalin=True)
    sf.kutu(dx, dy, dw, dh, 0.18)
    _yerlestir(sf, on, dx, dy, Sd, kal=0.3, pencere=da)
    gx = lambda X: dx + (X - d["x"][0]) / Sd      # noqa: E731
    gz = lambda Z: dy + (d["z"][1] - Z) / Sd      # noqa: E731
    x1, x2, zo, metin = d["olcu"]
    sf.olcu_yatay(gx(x1), gx(x2), gz(zo), gz(zo) - 9, metin)
    # ön görünüşte detayın yeri
    sf.kutu(fx(d["x"][0]), fz(d["z"][1]), (d["x"][1] - d["x"][0]) / S, (d["z"][1] - d["z"][0]) / S, 0.13)
    sf.yazi(fx(d["x"][1]) + 1.5, fz(d["z"][1]) - 1, "A", 3.0, kalin=True)

    # --- İzometrik
    ix0, iy0, iw, ih = dx + dw + 14, dy, 400 - (dx + dw + 14), 236 - dy
    Si = max((izo["u1"] - izo["u0"]) / iw, (izo["v1"] - izo["v0"]) / ih)
    sf.yazi(ix0, dy - 3, "İZOMETRİK (ölçeksiz)", 2.6, kalin=True)
    _yerlestir(sf, izo, ix0, iy0, Si, kal=0.18)

    # --- Teknik özellikler kutusu
    ox, oy, ow, oh = 20.0, 244.0, 205.0, 38.0
    sf.kutu(ox, oy, ow, oh, 0.35)
    sf.yazi(ox + 2, oy + 4.2, "TEKNİK ÖZELLİKLER", 2.6, kalin=True)
    for i, (ad, deger) in enumerate(b["ozellikler"][:7]):
        y = oy + 8.8 + i * 4.3
        sf.yazi(ox + 2, y, ad, 2.3, renk=(70, 70, 70))
        sf.yazi(ox + 68, y, deger, 2.3)

    # --- Antet
    ax, ay, aw, ah = 232.0, 244.0, 168.0, 38.0
    sf.kutu(ax, ay, aw, ah, 0.5)
    for y in (ay + 11, ay + 20, ay + 29):
        sf.cizgi([(ax, y), (ax + aw, y)], 0.25)
    sf.cizgi([(ax + 112, ay + 11), (ax + 112, ay + ah)], 0.25)
    sf.yazi(ax + 2, ay + 4, "PROJE", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 2, ay + 9, f"{b['urun']} — {istek['ad']}", 3.4, kalin=True)
    sf.yazi(ax + 2, ay + 14.5, "ÇİZEN", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 2, ay + 18.5, "Tasarım motoru (otomatik)", 2.6)
    sf.yazi(ax + 114, ay + 14.5, "ÖLÇEK", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 114, ay + 18.5, f"1:{S}   (detay 1:{Sd})", 2.6)
    sf.yazi(ax + 2, ay + 23.5, "KONTROL EDEN", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 2, ay + 27.5, "— (mühendis onayı bekliyor)", 2.6)
    sf.yazi(ax + 114, ay + 23.5, "TARİH", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 114, ay + 27.5, datetime.date.today().strftime("%d.%m.%Y"), 2.6)
    sf.yazi(ax + 2, ay + 32.5, "TOPLAM AĞIRLIK / PARÇA", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 2, ay + 36.5, f"{rapor['toplam_kg']} kg / {rapor['parca_sayisi']} parça", 2.6)
    sf.yazi(ax + 114, ay + 32.5, "KÂĞIT / BİRİM", 1.9, renk=(90, 90, 90))
    sf.yazi(ax + 114, ay + 36.5, "A3 / mm", 2.6)
    sf.yazi(ax, ay - 2, "Otomatik üretilmiştir. İmalattan önce bir makine mühendisi tarafından kontrol edilmelidir.",
            2.2, renk=(170, 60, 40))
    return sf


def gorunus_dxf(gorunusler, zarf, yol):
    """Ön, üst ve yan görünüş 1:1, ayrı katmanlarda."""
    lz, wz = zarf[3] - zarf[0], zarf[4] - zarf[1]
    dxf = ExportDXF(unit=Unit.MM)
    for ad, katman, (ox, oy) in (("on", "ON_GORUNUS", (0, 0)), ("ust", "UST_GORUNUS", (0, -(wz + 600))),
                                 ("yan", "YAN_GORUNUS", (lz + 600, 0))):
        g = gorunusler[ad]
        dxf.add_layer(katman)
        dxf.add_shape([e.moved(Location((ox - g["u0"], oy - g["v0"], 0))) for e in g["kenar"]], layer=katman)
    dxf.write(str(yol))


def _dosya_adi(s):
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return re.sub(r"[^a-zA-Z0-9]+", "_", s.translate(tr)).strip("_").lower()


def lazer_dxf(parcalar, klasor):
    """Her farklı sac parça için 1:1 kesim konturu (dış kontur + delikler)."""
    klasor.mkdir(parents=True, exist_ok=True)
    adet, ornek = {}, {}
    for p in parcalar:
        if p.tur == "sac":
            adet[p.tanim] = adet.get(p.tanim, 0) + 1
            ornek.setdefault(p.tanim, p)
    dosyalar = []
    for tanim, p in ornek.items():
        yuz = max(p.sekil.faces(), key=lambda f: f.area)
        c = yuz.center()
        dxf = ExportDXF(unit=Unit.MM)
        dxf.add_layer("KESIM")
        dxf.add_shape(yuz.moved(Location((-c.X, -c.Y, -c.Z))), layer="KESIM")
        ad = f"{_dosya_adi(tanim)}__{adet[tanim]}_adet.dxf"
        dxf.write(str(klasor / ad))
        dosyalar.append(dict(dosya=f"lazer/{ad}", tanim=tanim, adet=adet[tanim]))
    return dosyalar
