"""Kâğıt üzerinde çizim. Ölçüler mm, orijin sol üst. Aynı içerik SVG ve PDF olarak basılır."""
import os

_YAZI = None


def yazi_tipi():
    """(normal, kalın) reportlab yazı tipi adları. Türkçe harfler için sistemdeki Arial kullanılır."""
    global _YAZI
    if _YAZI:
        return _YAZI
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    adaylar = [(r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
               ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
               ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
               ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]
    for n, k in adaylar:
        if os.path.exists(n) and os.path.exists(k):
            pdfmetrics.registerFont(TTFont("Yazi", n))
            pdfmetrics.registerFont(TTFont("YaziK", k))
            _YAZI = ("Yazi", "YaziK")
            return _YAZI
    _YAZI = ("Helvetica", "Helvetica-Bold")
    return _YAZI


def _kacis(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Sayfa:
    def __init__(self, en, boy):
        self.en, self.boy = en, boy
        self.o = []

    # --- temel öğeler
    def cizgi(self, pts, kal=0.25, kesik=False, renk=(0, 0, 0)):
        self.o.append(("c", [(float(x), float(y)) for x, y in pts], kal, kesik, renk))

    def kutu(self, x, y, w, h, kal=0.35, renk=(0, 0, 0)):
        self.cizgi([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], kal, renk=renk)

    def yazi(self, x, y, s, boyut=3.0, hiza="sol", kalin=False, renk=(0, 0, 0), aci=0):
        self.o.append(("y", float(x), float(y), str(s), boyut, hiza, kalin, renk, aci))

    # --- ölçü çizgileri
    def olcu_yatay(self, x1, x2, y_ref, y_olcu, metin, boyut=2.4):
        yon = 1 if y_olcu > y_ref else -1
        for x in (x1, x2):
            self.cizgi([(x, y_ref + yon * 1.0), (x, y_olcu + yon * 1.5)], 0.13)
            self.cizgi([(x - 0.8, y_olcu + 0.8), (x + 0.8, y_olcu - 0.8)], 0.3)
        self.cizgi([(x1, y_olcu), (x2, y_olcu)], 0.13)
        self.yazi((x1 + x2) / 2, y_olcu - 0.8, metin, boyut, "orta")

    def olcu_dusey(self, y1, y2, x_ref, x_olcu, metin, boyut=2.4):
        yon = 1 if x_olcu > x_ref else -1
        for y in (y1, y2):
            self.cizgi([(x_ref + yon * 1.0, y), (x_olcu + yon * 1.5, y)], 0.13)
            self.cizgi([(x_olcu - 0.8, y + 0.8), (x_olcu + 0.8, y - 0.8)], 0.3)
        self.cizgi([(x_olcu, y1), (x_olcu, y2)], 0.13)
        self.yazi(x_olcu - 0.8, (y1 + y2) / 2, metin, boyut, "orta", aci=90)

    # --- çıktılar
    def svg(self):
        s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.en} {self.boy}" '
             f'width="{self.en}mm" height="{self.boy}mm" font-family="Arial, Helvetica, sans-serif">',
             '<rect width="100%" height="100%" fill="white"/>']
        for o in self.o:
            if o[0] == "c":
                _, pts, kal, kesik, renk = o
                p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
                d = ' stroke-dasharray="2 1"' if kesik else ""
                s.append(f'<polyline points="{p}" fill="none" stroke="rgb({renk[0]},{renk[1]},{renk[2]})" '
                         f'stroke-width="{kal}"{d} stroke-linecap="round" stroke-linejoin="round"/>')
            else:
                _, x, y, m, boyut, hiza, kalin, renk, aci = o
                a = {"sol": "start", "orta": "middle", "sag": "end"}[hiza]
                t = f' transform="rotate({-aci} {x:.2f} {y:.2f})"' if aci else ""
                k = ' font-weight="bold"' if kalin else ""
                s.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{boyut}" text-anchor="{a}"{k}{t} '
                         f'fill="rgb({renk[0]},{renk[1]},{renk[2]})">{_kacis(m)}</text>')
        s.append("</svg>")
        return "\n".join(s)

    def pdf(self, yol):
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas
        normal, kalin_ad = yazi_tipi()
        c = canvas.Canvas(str(yol), pagesize=(self.en * mm, self.boy * mm))
        c.setLineCap(1)
        c.setLineJoin(1)
        for o in self.o:
            if o[0] == "c":
                _, pts, kal, kesik, renk = o
                c.setStrokeColorRGB(renk[0] / 255, renk[1] / 255, renk[2] / 255)
                c.setLineWidth(kal * mm)
                c.setDash([2 * mm, 1 * mm] if kesik else [])
                p = c.beginPath()
                p.moveTo(pts[0][0] * mm, (self.boy - pts[0][1]) * mm)
                for x, y in pts[1:]:
                    p.lineTo(x * mm, (self.boy - y) * mm)
                c.drawPath(p, stroke=1, fill=0)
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
        c.showPage()
        c.save()
