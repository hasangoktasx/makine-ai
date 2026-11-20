"""İmal parça resimleri: sac ve profil parçaların her biri için görünüşler, zarf ölçüleri, delik konumları, delik
tablosu. Lazer DXF'i aynı görünüşten, aynı sıfır noktasıyla yazılır.

Her şey geometriden türetilir (paket koduna bakılmaz): parçanın uzun ekseni yatay çizilir, deliklerin çoğunun
eksenine doğru bakılır; delikler tam silindirik yüzeylerden bulunur, eşit aralıklı sıralar "n × Ø, adım" olarak
verilir. Yarık, havşa ve bükümler tanınmaz; bükme sacda yalnız dış ölçüler verilir.
"""
import math
import re
import types
from collections import OrderedDict

import numpy as np

from . import dxf_yaz
from . import gorunus as GV
from . import teknik_resim as TR
from .sayfa import COK_INCE, INCE, ORTA, Sayfa, sigdir, yazi_eni

BANT = 2                 # sayfa başına parça
EKSEN_AD = ("X", "Y", "Z")


def _dosya_adi(s):
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return re.sub(r"[^a-zA-Z0-9]+", "_", s.translate(tr)).strip("_").lower()


class _Tek(GV.Sahne):
    """Tek gövdelik sahne: parça kendi eksen takımında, konumsuz."""

    def __init__(self, g):
        self.parcalar = [types.SimpleNamespace(donanim=False, sade=None)]
        self._g = g

    def sec(self, i, olcek):
        return self._g, np.eye(4)

    def ayrinti(self, i):
        return self._g, np.eye(4)


def parcalar(c):
    """Farklı imal parçaları: [dict(i, p, adet, poz, g, farkli)]."""
    imal = OrderedDict()
    for i, p in enumerate(c.parcalar):
        if p.tur not in ("sac", "profil"):
            continue
        k = (p.tur, p.tanim, round(p.boy, 1) if p.boy else "")
        g, _ = c.sahne.ayrinti(i)
        if len(g.V) == 0:
            continue
        e = imal.setdefault(k, dict(i=i, p=p, adet=0, poz=c.poz[i], g=g, govdeler={}))
        e["adet"] += 1
        e["govdeler"][g.anahtar] = e["govdeler"].get(g.anahtar, 0) + 1
    return list(imal.values())


def sayfa_sayisi(imal):
    return math.ceil(len(imal) / BANT)


def _eksenler(e):
    """Parçanın çizim eksenleri: (uzun, bakış, yukarı) yerel eksen sıraları."""
    g = e["g"]
    d = g.kutu[1] - g.kutu[0]
    uz = int(np.argmax(d))
    delik = [0, 0, 0]
    for x in g.eksen:
        if x["delik"] and not x.get("koni"):
            a = int(np.argmax(np.abs(x["yon"])))
            if abs(x["yon"][a]) > 0.996:
                delik[a] += 1
    diger = sorted([a for a in range(3) if a != uz], key=lambda a: (-delik[a], d[a]))
    return uz, diger[0], diger[1]


def _birim(a, isaret=1.0):
    v = np.zeros(3)
    v[a] = isaret
    return v


def _delikler(g, R):
    """Bu görünüşe dik delikler: [(u, v, çap)]."""
    cikti = {}
    for x in g.eksen:
        if not x["delik"] or x.get("koni") or abs(float(R[2] @ x["yon"])) < 0.996:
            continue
        q = R @ x["p0"]
        k = (round(float(q[0]), 2), round(float(q[1]), 2))
        cikti[k] = max(cikti.get(k, 0.0), 2 * x["r"])
    return [(u, v, cap) for (u, v), cap in sorted(cikti.items())]


def _siralar(delikler, u0, v0):
    """Delikleri (çap, v) sıralarına ayırır; eşit aralıklıysa adımını verir.
    [dict(cap, v, us=[...], adim=None|p)] — koordinatlar sıfır noktasına göre."""
    grup = OrderedDict()
    for u, v, cap in delikler:
        grup.setdefault((round(cap, 1), round(v - v0, 1)), []).append(u - u0)
    cikti = []
    for (cap, v), us in grup.items():
        us = sorted(us)
        adim, atlanan = None, []
        if len(us) >= 3:
            f = np.diff(us)
            a = float(f.min())
            kat = f / a
            if a > 1.0 and float(np.abs(kat - np.round(kat)).max()) < 0.01 and int(np.round(kat).sum()) + 1 <= 2 * len(us):
                adim = a                      # eşit aralıklı sıra; arada boş bırakılan konumlar olabilir
                for x, k in zip(us[:-1], np.round(kat).astype(int)):
                    atlanan += [x + a * j for j in range(1, k)]
        if adim is None and len(us) >= 6 and len(us) % 2 == 0:
            # iç içe iki eşit aralıklı sıra (ör. her istasyonda iki delik): ayrı ayrı verilir
            tek, cift = us[0::2], us[1::2]
            f1, f2 = np.diff(tek), np.diff(cift)
            if float(np.abs(f1 - f1[0]).max()) < 0.05 and float(np.abs(f2 - f1[0]).max()) < 0.05:
                cikti.append(dict(cap=cap, v=v, us=tek, adim=float(f1[0]), atlanan=[]))
                cikti.append(dict(cap=cap, v=v, us=cift, adim=float(f1[0]), atlanan=[]))
                continue
        cikti.append(dict(cap=cap, v=v, us=us, adim=adim, atlanan=atlanan))
    return cikti


def _ciz(sf, c, e, x0, y0, x1, y1):
    """Bir parçayı verilen banda çizer."""
    p, g = e["p"], e["g"]
    uz, bak, yuk = _eksenler(e)
    d = g.kutu[1] - g.kutu[0]
    yon_ana, ust_ana = _birim(bak), _birim(yuk)
    Rm = GV.cerceve(yon_ana, ust_ana)
    yon_yan = -Rm[0]
    Ry = GV.cerceve(yon_yan, ust_ana)
    yon_ust, ust_ust = _birim(yuk), Rm[2]
    Ru = GV.cerceve(yon_ust, ust_ust)
    del_m, del_u, del_y = _delikler(g, Rm), _delikler(g, Ru), _delikler(g, Ry)
    Lm, Hm, Dm = float(d[uz]), float(d[yuk]), float(d[bak])

    def govde_capi_ayir(delikler, a, b):
        """Parçanın kendi iç çapı (boru, halka, kıvrık gövde) delik sayılmaz: (delikler, iç çaplar)."""
        ic = [x for x in delikler if x[2] >= 0.9 * min(a, b)]
        return [x for x in delikler if x[2] < 0.9 * min(a, b)], ic

    del_m, ic_cap = govde_capi_ayir(del_m, Lm, Hm)
    del_u, _ = govde_capi_ayir(del_u, Lm, Dm)
    del_y, _ = govde_capi_ayir(del_y, Dm, Hm)
    bilgi_x = x1 - 118.0
    gx0, bos_w = x0 + 22.0, bilgi_x - 10.0 - (x0 + 22.0)
    bh = y1 - y0

    def olcek_sec(ust_var):
        for s in TR.OLCEKLER:
            hm, wy, ht = Hm / s, Dm / s, (Dm / s if ust_var else 0.0)
            if hm > 72 or 13 + hm + (22 + ht if ust_var else 0) + 20 > bh:
                continue
            if wy > bos_w * 0.45:
                continue
            ana_bos = bos_w - 22.0 - wy
            if Lm / s <= ana_bos:
                return s, False
            if Lm > 4 * Hm and ana_bos >= 80:
                return s, True
        return TR.OLCEKLER[-1], False

    ust_gerek = bool(del_u) or (p.tur == "sac" and not p.lazer)
    S, kirik = olcek_sec(ust_gerek)
    if ust_gerek and not del_u:
        S2, kirik2 = olcek_sec(False)
        if S2 < S:                 # üçüncü görünüş ölçeği küçültüyorsa ve deliği yoksa iki görünüş yeter
            ust_gerek, S, kirik = False, S2, kirik2
    tek = _Tek(g)

    def kutu(R):
        q = g.V @ R.T
        return float(q[:, 0].min()), float(q[:, 1].min()), float(q[:, 0].max()), float(q[:, 1].max())

    km, ky, ku = kutu(Rm), kutu(Ry), kutu(Ru)
    parca_boyu = (bos_w - 22.0 - Dm / S - 7.0) / 2 * S
    Gy = GV.gorunus(tek, yon_yan, ust_ana, S, gizli_ciz=True)
    n_cap = max(len({round(c_, 1) for _, _, c_ in del_m}) + (1 if ic_cap else 0),
                len({round(c_, 1) for _, _, c_ in del_u}) if ust_gerek else 0)
    mx, my = gx0, y0 + 13.0 + 4.2 * max(0, n_cap - 1)
    if kirik:        # uzun parçada yalnız iki uç üretilir
        ana = TR.Yer(None, S, mx, my, kutu=km)
        ana.kir(parca_boyu, uret=lambda a: GV.gorunus(tek, yon_ana, ust_ana, S, gizli_ciz=True,
                                                    pencere=(a[0], km[1] - 1.0, a[1], km[3] + 1.0)))
    else:
        ana = TR.Yer(GV.gorunus(tek, yon_ana, ust_ana, S, gizli_ciz=True), S, mx, my, kutu=km)
    yan = TR.Yer(Gy, S, mx + ana.en + 22.0, my, kutu=ky)
    TR.bas(sf, ana)
    TR.bas(sf, yan)
    ust = None
    if ust_gerek:
        if kirik:
            ust = TR.Yer(None, S, mx, my + ana.yuk + 22.0, kutu=ku)
            ust.kir(parca_boyu, uret=lambda a: GV.gorunus(tek, yon_ust, ust_ust, S, gizli_ciz=True,
                                                        pencere=(a[0], ku[1] - 1.0, a[1], ku[3] + 1.0)))
        else:
            ust = TR.Yer(GV.gorunus(tek, yon_ust, ust_ust, S, gizli_ciz=True), S, mx, my + ana.yuk + 22.0, kutu=ku)
        TR.bas(sf, ust)
    u0, v0 = km[0], km[1]

    def zincir(yer, degerler, taban, y_cizgi, y_ref):
        """Sıfırdan başlayan ardışık yatay ölçüler."""
        nok = [taban] + sorted({round(x, 2) for x in degerler if x > taban + 0.5})
        son = None
        for a, b in zip(nok, nok[1:]):
            if not (yer.gorunur(a) or yer.gorunur(b)):
                continue
            xa, xb = yer.x(a), yer.x(b)
            if xb - xa < 2.5 or (son is not None and xa < son - 1e-6):
                continue
            sf.olcu_yatay(xa, xb, y_cizgi, TR._sayi(b - a), y_ref, y_ref, 2.2)
            son = xb

    # --- ana görünüş ölçüleri
    siralar = _siralar(del_m, u0, v0)
    alt = ana.py + ana.yuk
    us = []
    for s in siralar:
        us += [u0 + s["us"][0], u0 + s["us"][1]] if s["adim"] else [u0 + x for x in s["us"]]
    us = sorted(set(round(x, 2) for x in us))
    olcu_alt = alt if ust is None else ust.py + ust.yuk
    if us and len(us) <= 9:
        zincir(ana, us, u0, alt + 7.5, alt)
    sf.olcu_yatay(ana.x(km[0]), ana.x(km[2]), olcu_alt + (14.5 if ust is None and us and len(us) <= 9 else 7.5 if ust is None else 7.5),
                  TR._sayi(km[2] - km[0]), olcu_alt, olcu_alt)
    vs = sorted({round(v0 + s["v"], 2) for s in siralar})
    sol = ana.px
    if vs and len(vs) <= 5:
        nok = [v0] + [v for v in vs if v > v0 + 0.5]
        for a, b in zip(nok, nok[1:]):
            if (b - a) / S >= 2.5:
                sf.olcu_dusey(ana.y(b), ana.y(a), sol - 6.5, TR._sayi(b - a), sol, sol, 2.2)
        sf.olcu_dusey(ana.y(km[3]), ana.y(km[1]), sol - 13.0, TR._sayi(km[3] - km[1]), sol, sol)
    else:
        sf.olcu_dusey(ana.y(km[3]), ana.y(km[1]), sol - 7.0, TR._sayi(km[3] - km[1]), sol, sol)
    # çap etiketleri
    caplar = OrderedDict()
    for s in siralar:
        caplar.setdefault(s["cap"], []).append(s)
    for k, (cap, ss) in enumerate(caplar.items()):
        n = sum(len(s["us"]) for s in ss)
        aday = [(u0 + x, v0 + s["v"]) for s in ss for x in s["us"] if ana.gorunur(u0 + x)]
        if not aday:
            continue
        hu, hv = max(aday, key=lambda q: (q[1], -q[0]))
        r = cap / 2 / S
        hx, hy = ana.x(hu) + r * 0.707, ana.y(hv) - r * 0.707
        sf.kilavuz(hx, hy, hx + 6.0 + 3.0 * k, ana.py - 3.5 - 4.2 * k, f"{n} × Ø{TR._sayi(cap)}", 2.3)
    for k, (hu, hv, cap) in enumerate(ic_cap[:1]):
        if ana.gorunur(hu):
            r = cap / 2 / S
            hx, hy = ana.x(hu) + r * 0.707, ana.y(hv) - r * 0.707
            sf.kilavuz(hx, hy, hx + 6.0, ana.py - 3.5 - 4.2 * len(caplar), f"iç Ø{TR._sayi(cap)}", 2.3)
    # --- yan görünüş: derinlik (kalınlık)
    ya = yan.py + yan.yuk
    sf.olcu_yatay(yan.x(ky[0]), yan.x(ky[2]), ya + 7.5, TR._sayi(ky[2] - ky[0]), ya, ya, 2.3)
    # --- üst görünüş: deliklerin enine konumu
    if ust is not None:
        siralar_u = _siralar(del_u, ku[0], ku[1])
        vsu = sorted({round(ku[1] + s["v"], 2) for s in siralar_u})
        if vsu and len(vsu) <= 3:
            nok = [ku[1]] + [v for v in vsu if v > ku[1] + 0.5]
            for a, b in zip(nok, nok[1:]):
                if (b - a) / S >= 2.5:
                    sf.olcu_dusey(ust.y(b), ust.y(a), ust.px - 6.5, TR._sayi(b - a), ust.px, ust.px, 2.2)
        caplar_u = OrderedDict()
        for s in siralar_u:
            caplar_u.setdefault(s["cap"], []).append(s)
        for k, (cap, ss) in enumerate(caplar_u.items()):
            n = sum(len(s["us"]) for s in ss)
            aday = [(ku[0] + x, ku[1] + s["v"]) for s in ss for x in s["us"] if ust.gorunur(ku[0] + x)]
            if aday:
                hu, hv = min(aday)
                r = cap / 2 / S
                hx, hy = ust.x(hu) + r * 0.707, ust.y(hv) - r * 0.707
                sf.kilavuz(hx, hy, hx + 7.0 + 3.0 * k, ust.py - 3.0 - 4.2 * k, f"{n} × Ø{TR._sayi(cap)}", 2.3)
    else:
        siralar_u = []

    # --- bilgi bloğu
    bx, bw = bilgi_x, x1 - bilgi_x - 4.0
    sf.yazi(bx, y0 + 9.0, f"Poz {e['poz']}" if e["poz"] is not None else "Parça", 4.4, kalin=True)
    sf.yazi(bx + bw, y0 + 9.0, f"{e['adet']} adet", 3.4, "sag", kalin=True)
    tanim = p.tanim
    satir1 = sigdir(tanim, 2.6, bw)
    sf.yazi(bx, y0 + 14.5, satir1, 2.6)
    yy = y0 + 14.5
    if satir1.endswith("…"):
        kalan = tanim[len(satir1) - 1:].strip()
        yy += 4.0
        sf.yazi(bx, yy, sigdir(kalan, 2.6, bw), 2.6)
    malzeme = TR.malzeme_bul(p.tanim, p.tur, p)
    ozellik = [("Malzeme", malzeme), ("Birim kütle", f"{p.agirlik():.2f} kg".replace(".", ",")), ("Ölçek", f"1:{S:g}")]
    if p.tur == "sac":
        ozellik.append(("Kalınlık" if p.lazer else "Sac kalınlığı / dış ölçü",
                        f"{TR._sayi(Dm)} mm" if p.lazer else "tanımda; açınım atölyede"))
    elif p.boy:
        ozellik.append(("Kesim boyu", f"{TR._sayi(p.boy)} mm"))
    ty = sf.tablo(bx, yy + 3.0, [34.0, bw - 34.0], [[a, b] for a, b in ozellik], satir=4.3, boyut=2.3)
    # delik tablosu
    satirlar = []
    for yuz, ss in (("ön", siralar), ("üst", siralar_u), ("uç", _siralar(del_y, ky[0], ky[1]))):
        for s in ss:
            if s["adim"]:
                satirlar.append([f"{len(s['us'])} × Ø{TR._sayi(s['cap'])}", TR._sayi(s["us"][0]), TR._sayi(s["adim"]),
                                 TR._sayi(s["v"]), yuz])
                if s["atlanan"]:
                    satirlar.append(["   sırada boş: X =", ", ".join(TR._sayi(x) for x in s["atlanan"][:3])
                                     + ("…" if len(s["atlanan"]) > 3 else ""), "", "", ""])
            else:
                for x in s["us"]:
                    satirlar.append([f"Ø{TR._sayi(s['cap'])}", TR._sayi(x), "—", TR._sayi(s["v"]), yuz])
    if satirlar:
        azami = max(1, int((y1 - 9.0 - (ty + 7.0)) / 4.0) - 1)
        fazla = len(satirlar) - azami
        sf.yazi(bx, ty + 5.5, "Delik tablosu (sıfır: görünüşün sol alt köşesi)", 2.2, kalin=True)
        t2 = sf.tablo(bx, ty + 7.0, [bw * 0.3, bw * 0.19, bw * 0.19, bw * 0.17, bw * 0.15], satirlar[:azami],
                      ["Delik", "X", "Adım", "Y", "Yüz"], satir=4.0, boyut=2.2,
                      hiza=["sol", "sag", "sag", "sag", "orta"])
        if fazla > 0:
            sf.yazi(bx, t2 + 3.2, f"+ {fazla} satır daha: ölçüler modelden (STEP) alınır.", 2.0, renk=TR.GRI)
    notlar = []
    if len(e["govdeler"]) > 1:
        sayilar = sorted(e["govdeler"].values(), reverse=True)
        notlar.append(f"Aynı tanımda {len(sayilar)} farklı gövde var ({' + '.join(str(n) for n in sayilar)} adet); "
                      "diğeri ayna simetriği olabilir, modele bakınız.")
    if p.tur == "sac" and not p.lazer:
        notlar.append("Bükme sac: yalnız dış ölçüler verilmiştir; açınım ve büküm sırası atölyede belirlenir.")
    if p.tur == "sac" and p.lazer:
        notlar.append(f"Kesim konturu: lazer/{_dosya_adi(p.tanim)}__{e['adet']}_adet.dxf (aynı sıfır noktası).")
    for i, n in enumerate(notlar[:3]):
        sf.yazi(x0 + 4.0, y1 - 3.0 - 3.6 * (len(notlar[:3]) - 1 - i), sigdir(n, 2.05, bilgi_x - x0 - 10), 2.05, renk=TR.GRI)
    # Görünüşlerin kâğıttaki yeri: çağıran (kaynaklı grup resmi) parça işaretlerini bununla yerleştirir.
    # Her görünüşte gövde eksenindeki p noktası için u, v = (R @ p)[:2]; kâğıtta (yer.x(u), yer.y(v)).
    return dict(gorunusler=[(ana, Rm), (yan, Ry)] + ([(ust, Ru)] if ust is not None else []), olcek=S, bilgi_x=bilgi_x)


def sayfalar(c, imal, ilk_no):
    """(Sayfa, ad) üretir."""
    no = ilk_no
    for k in range(0, len(imal), BANT):
        sf = Sayfa(*TR.A3)
        TR._cerceve(sf)
        bant = (TR.ANTET_Y - TR.UST) / BANT
        for j, e in enumerate(imal[k:k + BANT]):
            y0 = TR.UST + j * bant
            if j:
                sf.cizgi([(TR.SOL, y0), (TR.SAG, y0)], ORTA)
            try:
                _ciz(sf, c, e, TR.SOL, y0, TR.SAG, y0 + bant)
            except Exception as hata:  # tek parçanın resmi çıkmasa da set çıksın
                sf.yazi(TR.SOL + 6, y0 + 12, f"Bu parçanın resmi üretilemedi: {type(hata).__name__}: {hata}", 2.6)
        sf.cizgi([(TR.SOL, TR.ANTET_Y), (TR.SAG, TR.ANTET_Y)], ORTA)
        sf.yazi(TR.SOL + 3, TR.ANTET_Y + 6, "İmal parçaları", 2.6, kalin=True)
        for i, s in enumerate(("Gizli kenarlar kesik çizgiyle gösterilir. Delik konumları görünüşün sol alt köşesine göredir.",
                               "Delikler tam silindirik yüzeylerden bulunur; yarık, havşa ve diş ölçüleri modelden alınır.",
                               "Belirtilmeyen ölçülerde genel tolerans ISO 2768-m. Kesimden sonra çapak alınır.")):
            sf.yazi(TR.SOL + 3, TR.ANTET_Y + 11 + i * 4.2, s, 2.15, renk=TR.GRI)
        pozlar = ", ".join(str(e["poz"]) for e in imal[k:k + BANT] if e["poz"] is not None)
        TR.antet(sf, c, f"İmal parçaları: poz {pozlar}" if pozlar else "İmal parçaları", no, "resimde", malzeme="resimde")
        yield sf, f"İmal parçaları ({pozlar})"
        no += 1


def lazer_dxf(c, imal, klasor):
    """Düz sac parçaların 1:1 kesim konturu. Resimdeki ana görünüşle aynı yönde, sıfır sol alt köşede."""
    dosyalar = []
    for e in imal:
        p, g = e["p"], e["g"]
        if p.tur != "sac" or not p.lazer:
            continue
        uz, bak, yuk = _eksenler(e)
        R = GV.cerceve(_birim(bak), _birim(yuk))
        ust_yuz = g.kutu[1][bak]
        V2 = g.V @ R.T
        u0, v0 = V2[:, 0].min(), V2[:, 1].min()
        kenarlar = []
        for k in g.kenar:
            if np.abs(k["p"][:, bak] - ust_yuz).max() > 1e-3:
                continue
            q = k["p"] @ R.T
            kk = dict(tip=k["tip"], p=np.column_stack([q[:, 0] - u0, q[:, 1] - v0]))
            if k["tip"] == "c":
                m = R @ k["merkez"]
                kk.update(merkez=(float(m[0] - u0), float(m[1] - v0)), r=float(k["r"]), tam=bool(k["tam"]))
            kenarlar.append(kk)
        if not kenarlar:
            continue
        klasor.mkdir(parents=True, exist_ok=True)
        ad = f"{_dosya_adi(p.tanim)}__{e['adet']}_adet.dxf"
        d = g.kutu[1] - g.kutu[0]
        etiket = f"{p.tanim} | {e['adet']} adet | kalınlık {TR._sayi(float(d[bak]))} mm"
        if e["poz"] is not None:
            etiket = f"Poz {e['poz']} | " + etiket
        dxf_yaz.parca_konturu(kenarlar, klasor / ad, etiket)
        dosyalar.append(dict(dosya=f"lazer/{ad}", tanim=p.tanim, adet=e["adet"]))
    return dosyalar
