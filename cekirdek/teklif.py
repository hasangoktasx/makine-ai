"""Teklif belgesi (A4 PDF)."""
import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .sayfa import yazi_tipi


def tl(n):
    return f"{n:,.0f}".replace(",", ".") + " TL"


def _kacis(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def yaz(rapor, ozellikler, varsayimlar, onizleme, yol):
    normal, kalin = yazi_tipi()
    N = ParagraphStyle("n", fontName=normal, fontSize=9, leading=12)
    K = ParagraphStyle("k", fontName=kalin, fontSize=9, leading=12)
    B = ParagraphStyle("b", fontName=kalin, fontSize=11, leading=14, spaceBefore=8, spaceAfter=4,
                       textColor=colors.HexColor("#1f3a5f"))
    T = ParagraphStyle("t", fontName=kalin, fontSize=20, leading=25)
    KS = ParagraphStyle("ks", fontName=kalin, fontSize=8.5, leading=11, alignment=2)
    U = ParagraphStyle("u", fontName=kalin, fontSize=9.5, leading=13, textColor=colors.HexColor("#a3271b"))
    simdi = datetime.datetime.now()
    m = rapor["maliyet"]
    gri = colors.HexColor("#c8ccd2")

    def tablo(veri, genislik, baslik=True, sag=()):
        t = Table(veri, colWidths=genislik, repeatRows=1 if baslik else 0)
        st = [("FONTNAME", (0, 0), (-1, -1), normal), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
              ("LINEBELOW", (0, 0), (-1, -1), 0.3, gri), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
        if baslik:
            st += [("FONTNAME", (0, 0), (-1, 0), kalin), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f5"))]
        for c in sag:
            st.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
        t.setStyle(TableStyle(st))
        return t

    akis = []
    ust = Table([[Paragraph("TEKLİF", T),
                  Paragraph(f"No: TM-{simdi:%Y%m%d-%H%M}<br/>Tarih: {simdi:%d.%m.%Y}", N)]],
                colWidths=[110 * mm, 60 * mm])
    ust.setStyle(TableStyle([("ALIGN", (1, 0), (1, 0), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                             ("LINEBELOW", (0, 0), (-1, 0), 1.2, colors.HexColor("#1f3a5f"))]))
    akis += [ust, Spacer(1, 4 * mm)]
    akis.append(tablo([[Paragraph("<b>Teklifi veren:</b> …………………………………… (firma bilgileriniz)", N),
                        Paragraph("<b>Müşteri:</b> ……………………………………", N)]], [85 * mm, 85 * mm], baslik=False))

    akis += [Paragraph("Talep", B), Paragraph(_kacis(rapor["istek"].get("cumle", rapor["ad"])), N), Spacer(1, 3 * mm)]
    if onizleme and onizleme.exists():
        from PIL import Image as PI
        w, h = PI.open(onizleme).size
        gen = 170 * mm
        akis.append(Image(str(onizleme), width=gen, height=gen * h / w))

    akis.append(Paragraph("Teknik özellikler", B))
    akis.append(tablo([[Paragraph(_kacis(a), N), Paragraph(_kacis(d), N)] for a, d in ozellikler],
                      [62 * mm, 108 * mm], baslik=False))

    akis.append(Paragraph("Kapsam", B))
    satirlar = [["No", "Tanım", "Boy (mm)", "Adet", "Toplam kg"]]
    for e in rapor["malzeme_listesi"]:
        satirlar.append([e["no"], Paragraph(_kacis(e["tanim"]), N), e["boy_mm"], e["adet"], e["toplam_kg"]])
    satirlar.append(["", Paragraph("<b>Toplam</b>", N), "", "", rapor["toplam_kg"]])
    akis.append(tablo(satirlar, [10 * mm, 108 * mm, 18 * mm, 14 * mm, 20 * mm], sag=(2, 3, 4)))

    akis.append(Paragraph("Fiyat", B))
    kdv = round(m["teklif_tl"] * 0.20)
    fiyat = [["Kalem", "Tutar"],
             [f"Çelik malzeme ({m['celik_kg']} kg)", tl(m["malzeme_tl"])],
             ["Satın alma parçaları (rulo, motor, redüktör, bağlantı)", tl(m["satinalma_tl"])],
             [f"İşçilik ({m['iscilik_saat']} saat)", tl(m["iscilik_tl"])],
             ["Boya", tl(m["boya_tl"])],
             ["Genel gider ve kâr", tl(m["genel_gider_tl"] + m["kar_tl"])],
             [Paragraph("<b>Toplam (KDV hariç)</b>", N), Paragraph(tl(m["teklif_tl"]), KS)],
             ["KDV %20", tl(kdv)],
             [Paragraph("<b>Genel toplam</b>", N), Paragraph(tl(m["teklif_tl"] + kdv), KS)]]
    akis.append(tablo(fiyat, [130 * mm, 40 * mm], sag=(1,)))
    akis += [Spacer(1, 2 * mm),
             Paragraph("DİKKAT: Bu belgedeki fiyatlar örnek birim fiyatlarla hesaplanmıştır; geçerli bir teklif "
                       "değildir. Gerçek alış fiyatları ve atölye süreleri girildiğinde yeniden üretilmelidir.", U)]
    if m["fiyati_olmayan"]:
        akis.append(Paragraph("Fiyatı tanımlı olmayan kalemler: " + _kacis("; ".join(m["fiyati_olmayan"])), U))

    tr = rapor.get("tarama")
    if tr and len(tr["secenekler"]) > 1:
        # Aynı ihtiyaç için diğer seçenekler: müşteri fiyat ile yük yedeği arasında seçebilsin
        akis.append(Paragraph("Seçenekler", B))
        akis.append(Paragraph("Aynı ihtiyacı karşılayan, hepsi hesap denetimlerinden geçmiş seçenekler. Yük yedeği, "
                              "birim yük kaç katına çıkana kadar aynı makinenin bütün denetimleri geçtiğini gösterir.", N))
        satirlar = [["Seçenek", "Yapı", "Ağırlık", "Yük yedeği", "Fiyat (KDV hariç)"]]
        for k in tr["secenekler"]:
            bu = k["no"] == rapor.get("aday_no")
            stil = K if bu else N
            satirlar.append([Paragraph(_kacis(k["ad"]) + (" (bu teklif)" if bu else ""), stil),
                             Paragraph(_kacis(k["ozet"]), N), f"{k['kg']:g} kg",
                             f"×{k['yedek']:g}" + ("+" if k["sinirlayan"] is None else ""),
                             Paragraph(tl(k["fiyat"]), KS if bu else ParagraphStyle("sg", parent=N, alignment=2))])
        akis.append(Spacer(1, 1.5 * mm))
        akis.append(tablo(satirlar, [30 * mm, 76 * mm, 18 * mm, 18 * mm, 28 * mm], sag=(2, 3, 4)))

    gecen = sum(1 for d in rapor["denetimler"] if d["sonuc"] == "GEÇTİ")
    akis.append(Paragraph("Tasarım denetimi", B))
    if tr:
        akis.append(Paragraph(
            f"Sistem bu ihtiyaç için {tr['denenen']} farklı birleşimi (rulo, adım, yan profil, ayak, istasyon sayısı, "
            f"motor) hesapla denedi; {tr['gecerli']} tanesi bütün hesap denetimlerini geçti. Bu teklif "
            f"“{_kacis(rapor['secenek']['ad'])}” seçeneği içindir ({_kacis(rapor['secenek']['aciklama'])}). Seçilen "
            f"tasarımın 3B modeli kuruldu ve {len(rapor['denetimler'])} otomatik denetimden geçirildi; "
            f"{gecen} tanesi geçti.", N))
    else:
        akis.append(Paragraph(f"Tasarım {len(rapor['denetimler'])} otomatik denetimden geçirildi; {gecen} tanesi "
                              f"geçti. Sistem sonuca {len(rapor['turlar'])} turda ulaştı.", N))
    for t in rapor["turlar"]:
        if t.get("duzeltme"):
            akis.append(Paragraph(f"• Tur {t['tur']}: {_kacis(t['duzeltme'])}", N))
    akis.append(Paragraph("Varsayımlar", B))
    for v in varsayimlar:
        akis.append(Paragraph("• " + _kacis(v), N))

    # Koşullar tek parça kalır: tablonun son satırı tek başına yeni sayfaya düşmesin
    akis.append(KeepTogether([
        Paragraph("Koşullar", B),
        tablo([["Teslim süresi", "……… iş günü"], ["Ödeme", "………………"], ["Teklif geçerliliği", "……… gün"],
               ["Montaj ve nakliye", "Dahil değildir / dahildir"]], [50 * mm, 120 * mm], baslik=False),
        Spacer(1, 3 * mm),
        Paragraph("Bu teklif ve ekindeki tasarım otomatik üretilmiştir; imalattan önce bir makine mühendisi "
                  "tarafından kontrol edilmelidir.", N)]))

    SimpleDocTemplate(str(yol), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm,
                      bottomMargin=16 * mm, title=f"Teklif — {rapor['ad']}").build(akis)
