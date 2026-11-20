"""Kâğıt üzerinde çizim. Ölçüler mm, orijin sol üst, y aşağı. Aynı içerik SVG ve (çok sayfalı) PDF olarak basılır.

Çizgi kalınlıkları ISO 128 düzenine göredir: görünen kenar KALIN, ölçü / eksen / tarama INCE, kesit sınırı EN_KALIN.
Ölçü çizgileri ISO 129 biçimindedir: dolu ok, yazı çizginin üstünde, uzatma çizgisi parçadan 1 mm boşlukla başlar.
"""
import math
import os

KALIN, ORTA, INCE, COK_INCE, EN_KALIN = 0.35, 0.25, 0.18, 0.13, 0.5
KESIK = {True: (2.4, 1.2), "kesik": (2.4, 1.2), "eksen": (7.0, 1.1, 0.7, 1.1), "hayali": (9.0, 1.1, 0.7, 1.1, 0.7, 1.1)}

_YAZI = None


def yazi_tipi():
    """(normal, kalın) reportlab yazı tipi adları. Türkçe harfler için sistemdeki Arial, yoksa DejaVu Sans."""
    global _YAZI
    if _YAZI:
        return _YAZI
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    adaylar = [(r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
               ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
               ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
               ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
               ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]
    for n, k in adaylar:
        if os.path.exists(n) and os.path.exists(k):
            pdfmetrics.registerFont(TTFont("Yazi", n))
            pdfmetrics.registerFont(TTFont("YaziK", k))
            _YAZI = ("Yazi", "YaziK")
            return _YAZI
    _YAZI = ("Helvetica", "Helvetica-Bold")
    return _YAZI


def yazi_eni(s, boyut, kalin=False):
    """Yazının kâğıttaki genişliği, mm."""
    from reportlab.pdfbase import pdfmetrics
    n, k = yazi_tipi()
    return pdfmetrics.stringWidth(str(s), k if kalin else n, boyut)


def sigdir(s, boyut, en, kalin=False):
    """Yazı verilen genişliğe sığmıyorsa sonunu keser."""
    s = str(s)
    if yazi_eni(s, boyut, kalin) <= en:
        return s
    while len(s) > 1 and yazi_eni(s + "…", boyut, kalin) > en:
        s = s[:-1]
    return s.rstrip() + "…"


def _kacis(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Sayfa:
    def __init__(self, en, boy):
        self.en, self.boy = en, boy
        self.o = []

    # --- temel öğeler
    def cizgi(self, pts, kal=ORTA, kesik=False, renk=(0, 0, 0)):
        """kesik: False | True ('kesik') | 'eksen' | 'hayali'."""
        self.o.append(("c", [(float(x), float(y)) for x, y in pts], kal, kesik, renk))

    def kutu(self, x, y, w, h, kal=KALIN, renk=(0, 0, 0)):
        self.cizgi([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], kal, renk=renk)

    def yazi(self, x, y, s, boyut=3.0, hiza="sol", kalin=False, renk=(0, 0, 0), aci=0):
        self.o.append(("y", float(x), float(y), str(s), boyut, hiza, kalin, renk, aci))

    def dolgu(self, halkalar, renk=(0, 0, 0)):
        """Dolu çokgen; ilk halka dış sınır, sonrakiler delik (çift-tek kuralı)."""
        self.o.append(("d", [[(float(x), float(y)) for x, y in h] for h in halkalar], renk))

    def daire(self, x, y, r, kal=ORTA, dolu=None, renk=(0, 0, 0), kesik=False):
        """dolu: None (yalnız çevre) ya da dolgu rengi."""
        n = max(24, int(r * 6))
        pts = [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        if dolu is not None:
            self.dolgu([pts[:-1]], dolu)
        if kal:
            self.cizgi(pts, kal, kesik, renk)

    def yay(self, x, y, r, a0, a1, kal=ORTA, kesik=False):
        """Derece cinsinden, kâğıt düzleminde saat yönünün tersine (y yukarı sayılarak)."""
        n = max(6, int(abs(a1 - a0) / 6))
        self.cizgi([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                     y - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], kal, kesik)

    def ok(self, x, y, dx, dy, boy=2.6, en=0.85):
        """Ucu (x, y)'de, (dx, dy) yönünü gösteren dolu ok başı."""
        b = math.hypot(dx, dy) or 1.0
        dx, dy = dx / b, dy / b
        nx, ny = -dy, dx
        self.dolgu([[(x, y), (x - boy * dx + en / 2 * nx, y - boy * dy + en / 2 * ny),
                     (x - boy * dx - en / 2 * nx, y - boy * dy - en / 2 * ny)]])

    # --- ölçülendirme
    def olcu_yatay(self, x1, x2, y_olcu, metin, y1=None, y2=None, boyut=2.5):
        """x1..x2 arası yatay ölçü; ölçü çizgisi y_olcu'da. y1, y2: uzatma çizgilerinin çıktığı noktalar."""
        for x, yr in ((x1, y1), (x2, y2)):
            if yr is not None and abs(y_olcu - yr) > 1.2:
                yon = 1 if y_olcu > yr else -1
                self.cizgi([(x, yr + yon * 1.0), (x, y_olcu + yon * 1.6)], INCE)
        a, b = min(x1, x2), max(x1, x2)
        en = yazi_eni(metin, boyut)
        if b - a >= 6.5:
            self.cizgi([(a, y_olcu), (b, y_olcu)], INCE)
            self.ok(a, y_olcu, -1, 0)
            self.ok(b, y_olcu, 1, 0)
        else:
            self.cizgi([(a - 4.5, y_olcu), (b + 4.5, y_olcu)], INCE)
            self.ok(a, y_olcu, 1, 0)
            self.ok(b, y_olcu, -1, 0)
        if en <= b - a - 1.0 or b - a >= 6.5 and en <= b - a + 3:
            self.yazi((a + b) / 2, y_olcu - 0.9, metin, boyut, "orta")
        else:
            self.yazi(b + (5.5 if b - a < 6.5 else 1.5), y_olcu - 0.9, metin, boyut, "sol")

    def olcu_dusey(self, y1, y2, x_olcu, metin, x1=None, x2=None, boyut=2.5):
        """y1..y2 arası düşey ölçü; ölçü çizgisi x_olcu'da. Yazı çizginin solunda, aşağıdan yukarı okunur."""
        for y, xr in ((y1, x1), (y2, x2)):
            if xr is not None and abs(x_olcu - xr) > 1.2:
                yon = 1 if x_olcu > xr else -1
                self.cizgi([(xr + yon * 1.0, y), (x_olcu + yon * 1.6, y)], INCE)
        a, b = min(y1, y2), max(y1, y2)
        en = yazi_eni(metin, boyut)
        if b - a >= 6.5:
            self.cizgi([(x_olcu, a), (x_olcu, b)], INCE)
            self.ok(x_olcu, a, 0, -1)
            self.ok(x_olcu, b, 0, 1)
        else:
            self.cizgi([(x_olcu, a - 4.5), (x_olcu, b + 4.5)], INCE)
            self.ok(x_olcu, a, 0, 1)
            self.ok(x_olcu, b, 0, -1)
        if en <= b - a - 1.0 or b - a >= 6.5 and en <= b - a + 3:
            self.yazi(x_olcu - 0.9, (a + b) / 2, metin, boyut, "orta", aci=90)
        else:
            self.yazi(x_olcu - 0.9, a - (5.5 if b - a < 6.5 else 1.5), metin, boyut, "sol", aci=90)

    def kilavuz(self, x, y, x2, y2, metin, boyut=2.5, ok=True):
        """(x, y)'yi gösteren kılavuz çizgisi; (x2, y2)'de yatay rafa yazı."""
        sag = x2 >= x
        en = yazi_eni(metin, boyut)
        self.cizgi([(x, y), (x2, y2), (x2 + (en + 1.5 if sag else -(en + 1.5)), y2)], INCE)
        if ok:
            self.ok(x, y, x - x2, y - y2)
        self.yazi(x2 + (0.8 if sag else -0.8), y2 - 0.9, metin, boyut, "sol" if sag else "sag")

    def balon(self, x, y, no, cx, cy, r=3.4, boyut=2.8):
        """(x, y) parçadaki nokta, (cx, cy) balonun merkezi."""
        b = math.hypot(cx - x, cy - y) or 1.0
        self.cizgi([(x, y), (cx - (cx - x) / b * r, cy - (cy - y) / b * r)], INCE)
        self.daire(x, y, 0.45, 0, dolu=(0, 0, 0))
        self.daire(cx, cy, r, ORTA, dolu=(255, 255, 255))
        self.yazi(cx, cy + boyut * 0.36, str(no), boyut, "orta")

    def tablo(self, x, y, enler, satirlar, baslik=None, satir=4.2, boyut=2.2, hiza=None, kal=INCE, dis=ORTA):
        """Sol üst köşesi (x, y) olan tablo. baslik: sütun adları. Alt kenarın y'sini döndürür."""
        hiza = hiza or ["sol"] * len(enler)
        tum = ([baslik] if baslik else []) + list(satirlar)
        toplam = sum(enler)
        yy = y
        for i, s in enumerate(tum):
            bas = baslik is not None and i == 0
            xx = x
            for j, (e, h) in enumerate(zip(enler, hiza)):
                m = sigdir(s[j], boyut, e - 1.6, kalin=bas)
                tx = xx + 0.8 if h == "sol" else (xx + e / 2 if h == "orta" else xx + e - 0.8)
                self.yazi(tx, yy + satir * 0.5 + boyut * 0.36, m, boyut, "sol" if bas and h == "sol" else h, kalin=bas)
                xx += e
            yy += satir
            self.cizgi([(x, yy), (x + toplam, yy)], dis if bas or i == len(tum) - 1 else kal)
        self.cizgi([(x, y), (x + toplam, y)], dis)
        xx = x
        for j, e in enumerate(list(enler) + [0]):
            self.cizgi([(xx, y), (xx, yy)], dis if j in (0, len(enler)) else kal)
            xx += e
        return yy

    # --- çıktılar
    def svg(self):
        s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.en} {self.boy}" '
             f'width="{self.en}mm" height="{self.boy}mm" font-family="Arial, Helvetica, sans-serif">',
             '<rect width="100%" height="100%" fill="white"/>']
        bicim, yol = None, []

        def bitir():
            # aynı biçimdeki ardışık çizgiler tek yol öğesinde toplanır (dosya üç kat küçülür)
            if yol:
                kal, kesik, renk = bicim
                d = f' stroke-dasharray="{" ".join(str(v) for v in KESIK[kesik])}"' if kesik else ""
                s.append(f'<path d="{"".join(yol)}" fill="none" stroke="rgb({renk[0]},{renk[1]},{renk[2]})" '
                         f'stroke-width="{kal}"{d} stroke-linecap="round" stroke-linejoin="round"/>')
                yol.clear()

        for o in self.o:
            if o[0] == "c":
                _, pts, kal, kesik, renk = o
                if (kal, kesik, renk) != bicim or kesik:
                    bitir()
                    bicim = (kal, kesik, renk)
                yol.append("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in pts))
                continue
            bitir()
            if o[0] == "d":
                _, halkalar, renk = o
                dolgu_yolu = " ".join("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in h) + " Z" for h in halkalar)
                s.append(f'<path d="{dolgu_yolu}" fill="rgb({renk[0]},{renk[1]},{renk[2]})" fill-rule="evenodd"/>')
            else:
                _, x, y, m, boyut, hiza, kalin, renk, aci = o
                a = {"sol": "start", "orta": "middle", "sag": "end"}[hiza]
                t = f' transform="rotate({-aci} {x:.2f} {y:.2f})"' if aci else ""
                k = ' font-weight="bold"' if kalin else ""
                s.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{boyut}" text-anchor="{a}"{k}{t} '
                         f'fill="rgb({renk[0]},{renk[1]},{renk[2]})">{_kacis(m)}</text>')
        bitir()
        s.append("</svg>")
        return "\n".join(s)

    def _pdf_sayfa(self, c):
        from reportlab.lib.units import mm
        normal, kalin_ad = yazi_tipi()
        c.setPageSize((self.en * mm, self.boy * mm))
        c.setLineCap(1)
        c.setLineJoin(1)
        bicim, yol = None, None

        def bitir():
            nonlocal yol
            if yol is not None:
                c.drawPath(yol, stroke=1, fill=0)
                yol = None

        for o in self.o:
            if o[0] == "c":
                _, pts, kal, kesik, renk = o
                b = (kal, kesik, renk)
                if b != bicim or kesik:
                    bitir()
                    bicim = b
                    c.setStrokeColorRGB(renk[0] / 255, renk[1] / 255, renk[2] / 255)
                    c.setLineWidth(kal * mm)
                    c.setDash([v * mm for v in KESIK[kesik]] if kesik else [])
                if yol is None:
                    yol = c.beginPath()
                yol.moveTo(pts[0][0] * mm, (self.boy - pts[0][1]) * mm)
                for x, y in pts[1:]:
                    yol.lineTo(x * mm, (self.boy - y) * mm)
                continue
            bitir()
            bicim = None
            if o[0] == "d":
                _, halkalar, renk = o
                c.setFillColorRGB(renk[0] / 255, renk[1] / 255, renk[2] / 255)
                p = c.beginPath()
                for h in halkalar:
                    p.moveTo(h[0][0] * mm, (self.boy - h[0][1]) * mm)
                    for x, y in h[1:]:
                        p.lineTo(x * mm, (self.boy - y) * mm)
                    p.close()
                c.drawPath(p, stroke=0, fill=1, fillMode=0)
            else:
                _, x, y, m, boyut, hiza, kalin, renk, aci = o
                c.setFillColorRGB(renk[0] / 255, renk[1] / 255, renk[2] / 255)
                c.setFont(kalin_ad if kalin else normal, boyut * mm)
                c.saveState()
                c.translate(x * mm, (self.boy - y) * mm)
                if aci:
                    c.rotate(aci)
                {"sol": c.drawString, "orta": c.drawCentredString, "sag": c.drawRightString}[hiza](0, 0, m)
                c.restoreState()
        bitir()
        c.showPage()

    def pdf(self, yol):
        pdf_yaz([self], yol)


def pdf_yaz(sayfalar, yol, baslik=None):
    """Sayfaları tek PDF dosyasına yazar."""
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(yol))
    if baslik:
        c.setTitle(baslik)
    for s in sayfalar:
        s._pdf_sayfa(c)
    c.save()
