"""DXF çıktıları (ezdxf): AutoCAD kullanıcısının beklediği düzende katmanlar, çizgi tipleri, gerçek ölçü nesneleri.

Katmanlar: GORUNEN (görünen kenar), GIZLI, EKSEN, OLCU, YAZI, TARAMA, ANTET. Model uzayı 1:1, birim mm.
"""
import math

import ezdxf
from ezdxf import units
from ezdxf.enums import MTextEntityAlignment

KATMAN = {
    "GORUNEN": dict(color=7, lineweight=35, linetype="Continuous"),
    "GIZLI": dict(color=8, lineweight=18, linetype="DASHED"),
    "EKSEN": dict(color=1, lineweight=13, linetype="CENTER"),
    "OLCU": dict(color=3, lineweight=18, linetype="Continuous"),
    "YAZI": dict(color=2, lineweight=18, linetype="Continuous"),
    "TARAMA": dict(color=8, lineweight=13, linetype="Continuous"),
    "ANTET": dict(color=7, lineweight=50, linetype="Continuous"),
}


def belge(olcek=1.0):
    """Katmanları, yazı ve ölçü biçimi hazır boş belge. olcek: kâğıda basılacağı ölçek (ölçü yazısı boyu buna göre)."""
    doc = ezdxf.new("R2010", setup=True)
    doc.units = units.MM
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LTSCALE"] = float(olcek)
    for ad, o in KATMAN.items():
        doc.layers.add(ad, color=o["color"], linetype=o["linetype"], lineweight=o["lineweight"])
    doc.styles.add("YAZI", font="arial.ttf")
    b = doc.dimstyles.new("OLCU")
    b.dxf.dimtxsty = "YAZI"
    b.dxf.dimtxt = 2.5 * olcek
    b.dxf.dimasz = 2.5 * olcek
    b.dxf.dimexo = 1.0 * olcek
    b.dxf.dimexe = 1.5 * olcek
    b.dxf.dimgap = 0.8 * olcek
    b.dxf.dimtad = 1            # yazı çizginin üstünde
    b.dxf.dimtih = 0            # yazı ölçü çizgisine hizalı
    b.dxf.dimtoh = 0
    b.dxf.dimdec = 1
    b.dxf.dimzin = 8            # sondaki sıfırlar yazılmaz
    b.dxf.dimdsep = ord(",")
    b.dxf.dimclrd = 3
    b.dxf.dimclre = 3
    b.dxf.dimclrt = 3
    return doc


def yazi(msp, x, y, metin, boy, hiza=MTextEntityAlignment.BOTTOM_LEFT, katman="YAZI"):
    m = msp.add_mtext(str(metin), dxfattribs=dict(layer=katman, char_height=boy, style="YAZI"))
    m.set_location((x, y), attachment_point=hiza)
    return m


def gorunusler(c, plan, yol):
    """Ön, üst ve yan görünüş birinci açı düzeninde, 1:1; eksen çizgileri ve ana ölçülerle."""
    G, kutu, S = plan["G"], plan["kutu"], plan["S"]
    kf, kt, ks = kutu["on"], kutu["ust"], kutu["yan"]
    Lf, Hf, Wt, Ws = kf[2] - kf[0], kf[3] - kf[1], kt[3] - kt[1], ks[2] - ks[0]
    doc = belge(S)
    msp = doc.modelspace()
    ara = 45.0 * S
    oteleme = {"on": (-kf[0], -kf[1]), "ust": (-kt[0], -kt[3] - ara), "yan": (Lf + ara - ks[0], -ks[1])}
    adlar = {"on": "ÖN GÖRÜNÜŞ", "ust": "ÜST GÖRÜNÜŞ", "yan": "YAN GÖRÜNÜŞ (SOLDAN)"}
    for a in ("on", "ust", "yan"):
        ox, oy = oteleme[a]
        for kat, katman in (("g", "GORUNEN"), ("k", "GORUNEN"), ("h", "GIZLI"), ("e", "EKSEN"), ("t", "TARAMA")):
            for _, p in G[a].cizgi[kat]:
                if len(p) == 2:
                    msp.add_line((p[0][0] + ox, p[0][1] + oy), (p[1][0] + ox, p[1][1] + oy), dxfattribs=dict(layer=katman))
                else:
                    msp.add_lwpolyline([(u + ox, v + oy) for u, v in p], dxfattribs=dict(layer=katman))
        for tip, p1, p2, kay, _metin in plan["olcu"][a]:
            q1, q2 = (p1[0] + ox, p1[1] + oy), (p2[0] + ox, p2[1] + oy)
            if tip == "y":
                d = msp.add_linear_dim(base=(q1[0], q1[1] + kay), p1=q1, p2=q2, angle=0, dimstyle="OLCU",
                                       dxfattribs=dict(layer="OLCU"))
            else:
                d = msp.add_linear_dim(base=(q1[0] + kay, q1[1]), p1=q1, p2=q2, angle=90, dimstyle="OLCU",
                                       dxfattribs=dict(layer="OLCU"))
            d.render()
        k = {"on": kf, "ust": kt, "yan": ks}[a]
        yazi(msp, k[0] + ox, k[3] + oy + 6 * S, adlar[a], 3.5 * S)
    # çerçeve ve antet: görünüşlerin tümünü içine alan en küçük standart ölçekte A3
    gen, yuk = Lf + ara + Ws, Hf + ara + Wt
    Sc = next((s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500) if gen / s <= 340 and yuk / s <= 200), 500)
    x0, y1 = -30.0 * Sc, Hf + 30.0 * Sc
    w, h = 390.0 * Sc, 277.0 * Sc
    y0 = y1 - h
    msp.add_lwpolyline([(x0, y0), (x0 + w, y0), (x0 + w, y1), (x0, y1)], close=True, dxfattribs=dict(layer="ANTET"))
    ax, aw, ah = x0 + w - 180 * Sc, 180 * Sc, 30 * Sc
    msp.add_lwpolyline([(ax, y0), (ax + aw, y0), (ax + aw, y0 + ah), (ax, y0 + ah)], close=True,
                       dxfattribs=dict(layer="ANTET"))
    msp.add_line((ax, y0 + 15 * Sc), (ax + aw, y0 + 15 * Sc), dxfattribs=dict(layer="ANTET"))
    yazi(msp, ax + 3 * Sc, y0 + 19 * Sc, f"{c.urun} — genel montaj", 4.0 * Sc, katman="ANTET")
    yazi(msp, ax + 3 * Sc, y0 + 9 * Sc, f"Resim no: {c.ad}-001    Ölçek 1:{Sc:g} (A3)    Tarih: {c.tarih}", 2.6 * Sc,
         katman="ANTET")
    yazi(msp, ax + 3 * Sc, y0 + 3 * Sc, "Birinci açı izdüşümü (ISO-E). Ölçüler mm. Genel tolerans ISO 2768-m.", 2.6 * Sc,
         katman="ANTET")
    yazi(msp, x0 + 4 * Sc, y0 + 3 * Sc,
         "Otomatik üretilmiştir. İmalattan önce bir makine mühendisi tarafından kontrol edilmelidir.", 2.4 * Sc)
    doc.saveas(str(yol))


def parca_konturu(kenarlar, yol, etiket=None):
    """Lazer kesim konturu. kenarlar: [dict(tip='d'|'c'|'e', p=(n,2), [merkez=(x,y), r, tam])] 1:1, mm."""
    doc = ezdxf.new("R2010", setup=True)
    doc.units = units.MM
    doc.header["$MEASUREMENT"] = 1
    doc.layers.add("KESIM", color=7, lineweight=25)
    doc.layers.add("ETIKET", color=3, lineweight=13)
    doc.styles.add("YAZI", font="arial.ttf")
    msp = doc.modelspace()
    for k in kenarlar:
        p = k["p"]
        if k["tip"] == "d":
            msp.add_line(tuple(p[0]), tuple(p[-1]), dxfattribs=dict(layer="KESIM"))
        elif k["tip"] == "c" and k.get("tam"):
            msp.add_circle(tuple(k["merkez"]), k["r"], dxfattribs=dict(layer="KESIM"))
        elif k["tip"] == "c" and len(p) >= 3:
            cx, cy = k["merkez"]
            a0 = math.degrees(math.atan2(p[0][1] - cy, p[0][0] - cx)) % 360
            a1 = math.degrees(math.atan2(p[-1][1] - cy, p[-1][0] - cx)) % 360
            am = math.degrees(math.atan2(p[len(p) // 2][1] - cy, p[len(p) // 2][0] - cx)) % 360
            if (am - a0) % 360 <= (a1 - a0) % 360:
                msp.add_arc((cx, cy), k["r"], a0, a1, dxfattribs=dict(layer="KESIM"))
            else:
                msp.add_arc((cx, cy), k["r"], a1, a0, dxfattribs=dict(layer="KESIM"))
        else:
            msp.add_lwpolyline([tuple(q) for q in p], dxfattribs=dict(layer="KESIM"))
    if etiket:
        m = msp.add_mtext(etiket, dxfattribs=dict(layer="ETIKET", char_height=3.5, style="YAZI"))
        m.set_location((0, -8), attachment_point=MTextEntityAlignment.TOP_LEFT)
    doc.saveas(str(yol))
