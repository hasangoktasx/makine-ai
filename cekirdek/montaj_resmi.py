"""Kaynaklı montaj (atölye) resimleri: Tekla Structures atölye resminin düzeninde.

Kaynaklı grup modelden bulunur, paket koduna bakılmaz: birbirine değen imal parçalar (sac, profil) aynı gruptadır;
ancak iki parçaya birden değen bir bağlantı elemanı (cıvata) varsa o temas cıvatalıdır, gruplar ayrı kalır. Kaplama
gibi büküm sac (lazer=False) grupları birleştirmez. İki profil birbirine değse de ayrı gruptur (sahada birleşir);
profile kaynaklanan saclar o profilin grubuna girer. Tek parçalık gruplar imal parça resimlerinde zaten vardır.

Her farklı grup bir sayfadır: ana görünüş, zarf ve delik ölçüleri (imal parça resmiyle aynı çizim yordamı), altta
grubun malzeme listesi (işaret, profil, malzeme, adet, boy, boya alanı, ağırlık, toplam) ve genel notlar.
Referans: kullanıcının amcasının Tekla resimleri (ornekler/referans/TK2, TAS1–4).
"""
import math
import re
import types
from collections import OrderedDict

import numpy as np
from build123d import Axis, Compound, GeomType

from . import gorunus as GV
from . import imalat_resmi as IR
from . import teknik_resim as TR
from .sayfa import INCE, ORTA, Sayfa, yazi_eni

ON_EK = [("yan profil", "S"), ("kolon", "K"), ("kiriş", "KR"), ("kiris", "KR"), ("aşık", "A"), ("asik", "A"), ("ayak", "AY"),
         ("kuşak", "KS"), ("gövde", "G"), ("duvar", "G")]


def _on_ek(tanim):
    t = tanim.lower()
    return next((k for s, k in ON_EK if s in t), "M")


# Kaynakla birleştirilmeyen makine elemanları: mile, dişliye, rulmana kaynak yapılmaz (geçme, kama, cıvata)
KAYNAKSIZ = ("mil", "dişli", "disli", "çark", "cark", "pinyon", "kasnak", "kama", "rulman", "burç", "burc", "segman",
             "zincir", "rulosu", "kaplin", "tekerlek")


def _kaynaklanir(p):
    t = p.tanim.lower()
    return (p.tur in ("sac", "profil") and not (p.tur == "sac" and not p.lazer) and not t.startswith("rulo")
            and not any(k in t for k in KAYNAKSIZ))


def gruplar(c):
    """Kaynaklı gruplar: [dict(isaret, ana, uyeler=[parça sırası], adet, imza)] (yalnız 2+ parçalı olanlar)."""
    P = c.parcalar
    ad_sira = {p.ad: i for i, p in enumerate(P)}
    komsu = c.sonuc.get("komsu") or {}
    imal = [i for i, p in enumerate(P) if _kaynaklanir(p)]
    ust = {i: i for i in imal}

    def kok(i):
        while ust[i] != i:
            ust[i] = ust[ust[i]]
            i = ust[i]
        return i

    def kutu(i):
        bb = P[i].kaba().bounding_box()
        return (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)

    def temas(i, j, tol=0.6):
        """İki kutunun değme yüzeyi büyüklüğü (yaklaşık): iki eksendeki ortak uzunlukların çarpımı."""
        a, b = kutu(i), kutu(j)
        ort = [min(a[k + 3], b[k + 3]) - max(a[k], b[k]) + tol for k in range(3)]
        if min(ort) <= 0:
            return 0.0
        ort.sort()
        return ort[1] * ort[2]

    def civatali(a, b):
        ortak = set(komsu.get(a.ad, [])) & set(komsu.get(b.ad, []))
        return any(P[ad_sira[x]].donanim for x in ortak if x in ad_sira)

    # Paketin ipucu: kaynak="AYAK" olan parça, değdiği ve adı AYAK ile başlayan bütün parçalara kaynaklıdır;
    # kaynak="*" ise cıvatasız değdiği bütün imal parçalara (kaynaklı şase)
    for i in imal:
        ip = getattr(P[i], "kaynak", "")
        if ip and P[i].tur == "profil":
            for x in komsu.get(P[i].ad, []):
                if (ip == "*" or x.startswith(ip)) and x in ad_sira and ad_sira[x] in ust and not civatali(P[i], P[ad_sira[x]]):
                    ust[kok(ad_sira[x])] = kok(i)
    for i in imal:
        a = P[i]
        if a.tur != "sac":
            continue
        if getattr(a, "kaynak", ""):                       # paket hangi parçaya kaynaklı olduğunu söylemiş
            hedef = [ad_sira[x] for x in komsu.get(a.ad, []) if x.startswith(a.kaynak) and x in ad_sira and ad_sira[x] in ust]
            if hedef:
                ust[kok(hedef[0])] = kok(i)
                continue
        profiller = []
        for ad in komsu.get(a.ad, []):
            j = ad_sira.get(ad)
            if j is None or j not in ust or civatali(a, P[j]):
                continue
            if P[j].tur == "sac":
                if not getattr(P[j], "kaynak", ""):         # ipucu verilmiş sac yalnız ipucuna göre birleşir
                    ust[kok(j)] = kok(i)                   # sac–sac: kaynaklı kutu, gövde
            else:
                profiller.append(j)
        if profiller:                                       # sac en geniş yüzeyle değdiği profile kaynaklıdır
            j = max(profiller, key=lambda j: temas(i, j))
            ust[kok(j)] = kok(i)

    kume = OrderedDict()
    for i in imal:
        kume.setdefault(kok(i), []).append(i)
    farkli = OrderedDict()
    for uyeler in kume.values():
        if len(uyeler) < 2:
            continue
        ana = max(uyeler, key=lambda i: (P[i].tur == "profil", P[i].agirlik()))
        imza = (P[ana].tanim, round(P[ana].boy or 0, 0),
                tuple(sorted((P[i].tanim, round(P[i].boy or 0, 0)) for i in uyeler if i != ana)))
        e = farkli.setdefault(imza, dict(ana=ana, uyeler=uyeler, adet=0, imza=imza))
        e["adet"] += 1
    sayac = {}
    cikti = []
    for e in farkli.values():
        k = _on_ek(P[e["ana"]].tanim)
        sayac[k] = sayac.get(k, 0) + 1
        e["isaret"] = f"{k}/{sayac[k]}"
        cikti.append(e)
    return cikti


def _profil_adi(tanim, p=None):
    """Tanımdan kısa profil/sac adı: 'Kolon HEA 220, L=5480' -> 'HEA 220'; 'Taban plakası 380x380x20' -> 'PL20*380';
    tanımda ölçü yoksa sacın kalınlığı ve eni geometriden."""
    m = re.search(r"(IPE|HEA|HEB|UPN)\s?\d+", tanim)
    if m:
        return m.group(0).replace(" ", "")
    m = re.search(r"(\d+x\d+x\d+(?:[.,]\d+)?)", tanim)
    if m and ("profil" in tanim.lower() or "aşık" in tanim.lower() or "kutu" in tanim.lower()):
        return "□" + m.group(1)
    m = re.search(r"(\d+)x(\d+)x(\d+(?:[.,]\d+)?)", tanim)
    if m:
        a, b, t = m.groups()
        return f"PL{t}*{min(int(a), int(b))}"
    m = re.search(r"DN\s?\d+", tanim)                                         # boru: DN20
    if m:
        return "BORU " + m.group(0).replace(" ", "")
    m = re.search(r"(\d+(?:[.,]\d+)?)\s?x\s?(\d+(?:[.,]\d+)?)", tanim)      # lama 50x6, yan sacı 8x160
    if m and (p is None or p.tur == "sac"):
        a, b = (float(x.replace(",", ".")) for x in m.groups())
        return f"PL{min(a, b):g}*{max(a, b):g}".replace(".", ",")
    if p is not None and p.tur == "sac":     # tanımda ölçü yok: sacın kalınlığı ve eni geometriden
        try:
            y = max(p.sekil.faces(), key=lambda f: f.area)
            A = y.area
            t = round(2 * p.sekil.volume / A) / 2                       # kalınlık = hacim / yüz alanı, 0,5 mm'ye
            kenar = y.edges()
            if len(kenar) == 4 and all(k.geom_type == GeomType.LINE for k in kenar):
                C = sum(k.length for k in kenar)                         # dikdörtgen: A = L·w, Ç = 2(L + w)
                w = C / 4 - math.sqrt(max((C / 4) ** 2 - A, 0.0))
            else:                                                        # biçimli sac: sınır kutusunun eni
                w = sorted(tuple(p.sekil.bounding_box().size))[1]
            if 0 < t < 0.25 * w:
                return f"PL{t:g}*{w:.0f}".replace(".", ",")
        except Exception:
            pass
    return tanim.split(",")[0][:18]


IZ_BOYUT = 2.5           # parça işareti yazı boyu, mm
IZ_YUK = 4.4             # işaret kutusunun yüksekliği
IZ_IZGARA = 0.5          # boş yer haritasının hücresi, mm


def _koseler(bb, M_ters):
    """Dünya sınır kutusunun sekiz köşesi, çizilen gövdenin eksen takımında (8, 3)."""
    k = np.array([[x, y, z, 1.0] for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y) for z in (bb.min.Z, bb.max.Z)])
    return (k @ M_ters.T)[:, :3]


def _kutu_izd(k, R):
    """Köşeleri verilen kutunun bir görünüşteki izdüşümü: (u0, v0, u1, v1, derinlik0, derinlik1)."""
    q = k @ R.T
    a, b = q.min(0), q.max(0)
    return float(a[0]), float(a[1]), float(b[0]), float(b[1]), float(a[2]), float(b[2])


KESIR = (0.03, 0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 0.97)     # aday noktaların izdüşüm kutusundaki yeri


def _isin_derinligi(sekil, M, R, u, v, d):
    """Görünüşte (u, v) noktasından bakış yönünde giden ışının şekle ilk değdiği derinlik; değmezse None."""
    A, t = np.asarray(M, dtype=float)[:3, :3], np.asarray(M, dtype=float)[:3, 3]
    p = A @ (R.T @ np.array([u, v, d])) + t
    y = A @ R[2]
    try:
        vur = sekil.find_intersection_points(Axis(tuple(p), tuple(y)))
    except Exception:
        return None
    if not vur:
        return None
    return d + min(float((np.array([q.X, q.Y, q.Z]) - p) @ y) for q, _ in vur)


def _capa(yer, R, M, uye, digerleri, onceki=()):
    """Parçanın bu görünüşte gösterilecek noktası. uye ve digerleri: (şekil, köşeler). Adaylar parçanın izdüşüm
    kutusunda bir ızgaradır; her adaydan bakış yönünde ışın atılır: ışın parçaya değmiyorsa (U profilin içi, boru
    boşluğu) aday düşer; başka bir parçaya daha önce değiyorsa nokta örtülüdür. Kırık görünüşte gösterilmeyen
    dilimdeki ve kırık çizgisine yakın adaylar düşer. Önceki işaretlerin çapalarına (kâğıtta 5 mm) yakın nokta
    yeğlenmez. Dönüş: (kâğıt x, y, görünen aday oranı) ya da None."""
    sekil, kose = uye
    u0, v0, u1, v1, d0, _ = _kutu_izd(kose, R)
    on = [(s2, _kutu_izd(k2, R)) for s2, k2 in digerleri]
    kirik = [d[1] for d in yer.dilim[:-1]] + [d[0] for d in yer.dilim[1:]]
    ua = []
    for da, db, _, _ in yer.dilim:              # kırık görünüşte her gösterilen dilimin parçaya düşen kısmı
        a, b = max(u0, da), min(u1, db)
        if b < a:
            continue
        ua += [a + f * (b - a) for f in KESIR] if (b - a) / yer.S > 2.0 else [(a + b) / 2]
    ua = [u for u in ua if all(abs(u - k) > 3.0 * yer.S for k in kirik)]
    va = [v0 + f * (v1 - v0) for f in KESIR] if (v1 - v0) / yer.S > 2.0 else [(v0 + v1) / 2]
    d_bas = d0 - 1.0
    adaylar = []
    for u in ua:
        for v in va:
            d = _isin_derinligi(sekil, M, R, u, v, d_bas)
            if d is None:
                continue
            ortu = False
            for s2, a in on:
                if a[0] - 0.1 < u < a[2] + 0.1 and a[1] - 0.1 < v < a[3] + 0.1 and a[4] < d - 0.3:
                    d2 = _isin_derinligi(s2, M, R, u, v, min(a[4], d_bas) - 1.0)
                    if d2 is not None and d2 < d - 0.3:
                        ortu = True
                        break
            # başka bir parçanın izdüşümüne (ya da 1,5 mm yakınına) düşen nokta karışır: işaret hangisini gösteriyor
            # belli olmaz; mümkünse parçanın yalnız kendisinin göründüğü yer seçilir
            p = 1.5 * yer.S
            karisik = sum(1 for _, a in on if a[0] - p < u < a[2] + p and a[1] - p < v < a[3] + p)
            adaylar.append((ortu, u, v, karisik))
    if not adaylar:
        return None
    acik = [a for a in adaylar if not a[0]]
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    def yakin(a):
        x, y = yer.x(a[1]), yer.y(a[2])
        return any(math.hypot(x - ox, y - oy) < 5.0 for ox, oy in onceki)

    _, u, v, _ = min(acik or adaylar, key=lambda a: (yakin(a), a[3], ((a[1] - um) / max(u1 - u0, 1)) ** 2
                                                                   + ((a[2] - vm) / max(v1 - v0, 1)) ** 2))
    return yer.x(u), yer.y(v), len(acik) / len(adaylar)


class _Harita:
    """Kâğıdın dolu yerleri (0,5 mm hücre): yazılar, çizgiler, görünüş alanları. İşaret kutuları boş yere konur."""

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0 = x0, y0
        self.nx, self.ny = int((x1 - x0) / IZ_IZGARA) + 1, int((y1 - y0) / IZ_IZGARA) + 1
        self.dolu = np.zeros((self.ny, self.nx), dtype=np.int32)

    def _h(self, x, y):
        return int(round((x - self.x0) / IZ_IZGARA)), int(round((y - self.y0) / IZ_IZGARA))

    def dikdortgen(self, xa, ya, xb, yb, deger=1):
        i0, j0 = self._h(min(xa, xb), min(ya, yb))
        i1, j1 = self._h(max(xa, xb), max(ya, yb))
        i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1 + 1, self.nx), min(j1 + 1, self.ny)
        if i0 < i1 and j0 < j1:
            self.dolu[j0:j1, i0:i1] = np.maximum(self.dolu[j0:j1, i0:i1], deger)

    def cizgi(self, pts, deger=1):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(xb - xa, yb - ya) / (IZ_IZGARA * 0.5)) + 1)
            xs = np.linspace(xa, xb, n)
            ys = np.linspace(ya, yb, n)
            i = np.round((xs - self.x0) / IZ_IZGARA).astype(int)
            j = np.round((ys - self.y0) / IZ_IZGARA).astype(int)
            k = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
            self.dolu[j[k], i[k]] = np.maximum(self.dolu[j[k], i[k]], deger)

    def oge(self, o):
        """Sayfa öğesini haritaya işler."""
        if o[0] == "c":
            self.cizgi(o[1])
        elif o[0] == "d":
            for h in o[1]:
                xs, ys = [p[0] for p in h], [p[1] for p in h]
                self.dikdortgen(min(xs), min(ys), max(xs), max(ys))
        elif o[0] == "y":
            _, x, y, s, boyut, hiza, kalin, _, aci = o
            w = yazi_eni(s, boyut, kalin)
            a = {"sol": 0.0, "orta": -w / 2, "sag": -w}.get(hiza, 0.0)
            if aci:          # aşağıdan yukarı okunan yazı (yazı 2: kılavuz üstünden geçmesin)
                self.dikdortgen(x - boyut * 0.8, y - a - w, x + boyut * 0.25, y - a, 2)
            else:
                self.dikdortgen(x + a, y - boyut * 0.8, x + a + w, y + boyut * 0.25, 2)

    def toplam(self):
        """Tümlev görüntüsü: herhangi bir dikdörtgenin dolu hücre sayısı O(1)."""
        t = np.zeros((self.ny + 1, self.nx + 1), dtype=np.int64)
        t[1:, 1:] = (self.dolu > 0).cumsum(0).cumsum(1)
        return t


def _yuvarlak_kutu(sf, x, y, w, h):
    """Uçları yarım daire kutu (Tekla işaret kutusu); (x, y) sol üst."""
    r = h / 2
    pts = [(x + r, y), (x + w - r, y)]
    pts += [(x + w - r + r * math.sin(math.pi * k / 12), y + r - r * math.cos(math.pi * k / 12)) for k in range(1, 12)]
    pts += [(x + w - r, y + h), (x + r, y + h)]
    pts += [(x + r - r * math.sin(math.pi * k / 12), y + r + r * math.cos(math.pi * k / 12)) for k in range(1, 12)]
    pts.append((x + r, y))
    sf.cizgi(pts, INCE)


def _isaretler(sf, k0, bilgi, alan, etiketler):
    """Parça işaretleri: her etiket için (metin, kâğıt x, y) çapası; kutular görünüşlerin ve ölçülerin dışındaki boş
    yerlere, kılavuz çizgisi kısa ve birbirini kesmeyecek biçimde sırayla (açgözlü) yerleştirilir."""
    x0, y0, x1, y1 = alan
    H = _Harita(x0, y0, x1, y1)
    for o in sf.o[k0:]:
        H.oge(o)
    for yer, _ in bilgi["gorunusler"]:          # görünüşün içi boş görünse de doludur
        H.dikdortgen(yer.px - 1.0, yer.py - 1.0, yer.px + yer.en + 1.0, yer.py + yer.yuk + 1.0)
    kilavuzlar = []                               # konmuş kılavuz çizgileri ((xa, ya), (xb, yb))
    kutular = []
    konan = []

    def kesisir(p1, p2, p3, p4):
        def yon(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        d1, d2 = yon(p3, p4, p1), yon(p3, p4, p2)
        d3, d4 = yon(p1, p2, p3), yon(p1, p2, p4)
        return d1 * d2 < 0 and d3 * d4 < 0

    def uc(ax, ay, bx, by, w, h):
        """Kılavuzun kutuya değdiği nokta: kutu kenarının çapaya en yakın noktası."""
        return min(max(ax, bx), bx + w), min(max(ay, by), by + h)

    pay = 1.5 / IZ_IZGARA                       # kutunun çevresinde boş bırakılan pay (hücre)
    for metin, ax, ay in sorted(etiketler, key=lambda t: (t[1], t[2])):
        w = yazi_eni(metin, IZ_BOYUT) + IZ_YUK + 0.6
        h = IZ_YUK
        t = H.toplam()
        wi, hi = int(math.ceil(w / IZ_IZGARA)), int(math.ceil(h / IZ_IZGARA))
        p = int(pay)
        # her sol üst hücre için kutu (paylı) boş mu: tümlev görüntüsünden
        J, I = np.mgrid[0:H.ny - hi - 2 * p, 0:H.nx - wi - 2 * p]
        if J.size == 0:
            continue
        s = (t[J + hi + 2 * p, I + wi + 2 * p] - t[J, I + wi + 2 * p] - t[J + hi + 2 * p, I] + t[J, I])
        bx = x0 + (I + p) * IZ_IZGARA
        by = y0 + (J + p) * IZ_IZGARA
        ux = np.clip(ax, bx, bx + w)
        uy = np.clip(ay, by, by + h)
        boy = np.hypot(ux - ax, uy - ay)
        # kısa kılavuz iyi, ama 7 mm'den kısası kutuyu parçanın dibine sokar
        puan = boy + np.where(boy < 7.0, (7.0 - boy) * 4.0, 0.0)
        puan = np.where(s == 0, puan, np.inf)
        sira = np.argsort(puan, axis=None)[:1500]
        en_iyi = None
        for k in sira:
            if not np.isfinite(puan.flat[k]):
                break
            bxx, byy = float(bx.flat[k]), float(by.flat[k])
            ex, ey = uc(ax, ay, bxx, byy, w, h)
            ceza = 0.0
            for (pa, pb) in kilavuzlar:
                if kesisir((ax, ay), (ex, ey), pa, pb):
                    ceza += 300.0
            for (kx, ky, kw, kh) in kutular:     # kılavuz başka bir kutunun içinden geçmesin
                kose = [(kx, ky), (kx + kw, ky), (kx + kw, ky + kh), (kx, ky + kh), (kx, ky)]
                if any(kesisir((ax, ay), (ex, ey), kose[m], kose[m + 1]) for m in range(4)):
                    ceza += 60.0
            # kılavuzun yazı ve ölçü üstünden geçtiği uzunluk (çapanın 3 mm çevresi sayılmaz)
            n = max(2, int(math.hypot(ex - ax, ey - ay) / IZ_IZGARA))
            xs, ys = np.linspace(ax, ex, n), np.linspace(ay, ey, n)
            uzak = np.hypot(xs - ax, ys - ay) > 3.0
            i = np.clip(np.round((xs - x0) / IZ_IZGARA).astype(int), 0, H.nx - 1)
            j = np.clip(np.round((ys - y0) / IZ_IZGARA).astype(int), 0, H.ny - 1)
            hucre = H.dolu[j, i]
            ceza += 0.15 * float(((hucre == 1) & uzak).sum()) + 1.5 * float(((hucre >= 2) & uzak).sum())
            toplam = float(puan.flat[k]) + ceza
            if en_iyi is None or toplam < en_iyi[0]:
                en_iyi = (toplam, bxx, byy, ex, ey)
        if en_iyi is None:
            continue
        _, bxx, byy, ex, ey = en_iyi
        sf.cizgi([(ax, ay), (ex, ey)], INCE)
        sf.daire(ax, ay, 0.5, 0, dolu=(0, 0, 0))
        _yuvarlak_kutu(sf, bxx, byy, w, h)
        sf.yazi(bxx + w / 2, byy + h / 2 + IZ_BOYUT * 0.36, metin, IZ_BOYUT, "orta")
        H.dikdortgen(bxx, byy, bxx + w, byy + h, 2)
        H.cizgi([(ax, ay), (ex, ey)])
        kilavuzlar.append(((ax, ay), (ex, ey)))
        kutular.append((bxx, byy, w, h))
        konan.append(dict(metin=metin, capa=(ax, ay), uc=(ex, ey), kutu=(bxx, byy, w, h)))
    return konan


def _parca_isaretleri(sf, k0, bilgi, M, P, satir, alan):
    """Malzeme listesindeki her satır için bir işaret ("P/1 HEA220"): parçanın en iyi göründüğü görünüşte (önce ana
    görünüş), satırdaki parçalardan en açık görüneninin üstünde bir noktaya kılavuzla."""
    M_ters = np.linalg.inv(np.asarray(M, dtype=float))
    kutu = {i: (P[i].sekil, _koseler(P[i].sekil.bounding_box(), M_ters)) for s in satir.values() for i in s["uyeler"]}
    hepsi = list(kutu)
    etiketler = []
    for j, s in enumerate(satir.values(), start=1):
        en_iyi = None
        for gi, (yer, R) in enumerate(bilgi["gorunusler"]):
            for i in s["uyeler"]:
                q = _capa(yer, R, M, kutu[i], [kutu[x] for x in hepsi if x != i], [(x, y) for _, x, y in etiketler])
                if q is None:
                    continue
                puan = q[2] - 0.25 * gi          # ana görünüş yeğlenir
                if en_iyi is None or puan > en_iyi[0] + 1e-9:
                    en_iyi = (puan, q[0], q[1])
        if en_iyi is not None:
            etiketler.append((f"P/{j} {_profil_adi(s['p'].tanim, s['p'])}", en_iyi[1], en_iyi[2]))
    # test ve denetim için: konan işaretler ve görünüş alanları sayfada saklanır
    sf.parca_isaretleri = dict(istenen=len(satir), etiket=len(etiketler), alan=alan,
                               gorunusler=[(y.px, y.py, y.en, y.yuk) for y, _ in bilgi["gorunusler"]],
                               konan=_isaretler(sf, k0, bilgi, alan, etiketler))


def _sayfa(c, e, no):
    P = c.parcalar
    sf = Sayfa(*TR.A3)
    TR._cerceve(sf)
    uyeler = e["uyeler"]
    # Grup tek bir gövde gibi çizilir: imal parça resmiyle aynı yordam (görünüşler, zarf ve delik ölçüleri)
    birlesik = Compound([s for i in uyeler for s in P[i].sekil.solids()])
    ana = P[e["ana"]]
    sahte = types.SimpleNamespace(ad=e["isaret"], sekil=birlesik, sade=None, tur="profil" if ana.tur == "profil" else "sac",
                                  tanim=f"{e['isaret']} kaynaklı grup: {ana.tanim}", lazer=False, boy=ana.boy,
                                  donanim=False, agirlik=lambda: sum(P[i].agirlik() for i in uyeler))
    sahne = GV.Sahne([sahte])
    g, M = sahne.ayrinti(0)
    bant_alt = TR.UST + 0.60 * (TR.ANTET_Y - TR.UST)
    ie = dict(i=0, p=sahte, adet=e["adet"], poz=e["isaret"], g=g, govdeler={g.anahtar: e["adet"]})
    # Malzeme listesinin satırları (P/1, P/2 ...): aynı tanım ve boydaki parçalar bir satır
    satir = OrderedDict()
    for i in uyeler:
        p = P[i]
        k = (p.tanim, round(p.boy or 0, 0))
        s = satir.setdefault(k, dict(p=p, adet=0, uyeler=[]))
        s["adet"] += 1
        s["uyeler"].append(i)
    k0 = len(sf.o)
    try:
        bilgi = IR._ciz(sf, c, ie, TR.SOL, TR.UST, TR.SAG, bant_alt)
    except Exception as hata:
        bilgi = None
        sf.yazi(TR.SOL + 6, TR.UST + 14, f"Görünüş üretilemedi: {type(hata).__name__}: {hata}", 2.6)
    if bilgi:
        try:
            _parca_isaretleri(sf, k0, bilgi, M, P, satir, (TR.SOL + 2.0, TR.UST + 2.0, bilgi["bilgi_x"] - 4.0, bant_alt - 2.0))
        except Exception as hata:  # işaretler çıkmasa da sayfa çıksın
            sf.yazi(TR.SOL + 6, bant_alt - 4, f"Parça işaretleri konamadı: {type(hata).__name__}: {hata}", 2.2, renk=TR.GRI)
    sf.cizgi([(TR.SOL, bant_alt), (TR.SAG, bant_alt)], ORTA)

    # Malzeme listesi (Tekla düzeni)
    x0, y0 = TR.SOL + 4, bant_alt + 6
    sf.yazi(x0, y0, f"{e['isaret']}   {e['adet']} adet   {ana.tanim}", 3.4, kalin=True)
    basliklar = ["İşaret", "Profil", "Tanım", "Malzeme", "Adet", "Boy mm", "Alan m²", "Ağırlık kg"]
    enler = [18, 30, 150, 26, 14, 20, 20, 24]
    satirlar = []
    top_alan = top_kg = 0.0
    for j, s in enumerate(satir.values(), start=1):
        p = s["p"]
        alan = sum(x.area for x in p.sekil.solids()) / 1e6
        kg = p.agirlik()
        top_alan += alan * s["adet"]
        top_kg += kg * s["adet"]
        satirlar.append([f"P/{j}", _profil_adi(p.tanim, p), p.tanim[:70], TR.malzeme_bul(p.tanim, p.tur, p), str(s["adet"]),
                         f"{p.boy:.0f}" if p.boy else "", f"{alan:.2f}".replace(".", ","), f"{kg * s['adet']:.1f}".replace(".", ",")])
    satirlar.append(["", "", "", "", "", "Toplam", f"{top_alan:.2f}".replace(".", ","), f"{top_kg:.1f}".replace(".", ",")])
    sf.tablo(x0, y0 + 4, enler, satirlar, baslik=basliklar, satir=4.6, boyut=2.4,
             hiza=["sol", "sol", "sol", "sol", "sag", "sag", "sag", "sag"])
    ny = y0 + 4 + 4.6 * (len(satirlar) + 1) + 6
    kal = min((P[i].sekil.bounding_box().size.Z for i in uyeler if P[i].tur == "sac"), default=8.0)
    a = max(3, min(6, math.floor(0.7 * min(kal, 10.0))))
    for k, s in enumerate(("GENEL NOTLAR:",
                           "Belirtilmedikçe delikler matkap ya da lazerle, cıvata çapı + 1 mm; çapaklar alınır.",
                           f"Belirtilmedikçe kaynaklar çepeçevre a = {a} mm köşe kaynağı (ince parça kalınlığının 0,7 katı).",
                           "Malzeme S235JR; belirtilmeyen ölçülerde ISO 2768-m, kaynaklı yapıda ISO 13920-B.",
                           "Boya alanı parçaların toplam yüzeyidir; astar ve son kat boya şartnameye göre.")):
        sf.yazi(x0, ny + k * 4.4, s, 2.5, kalin=(k == 0), renk=(0, 0, 0) if k == 0 else TR.GRI)
    TR.antet(sf, c, f"Kaynaklı grup {e['isaret']} ({e['adet']} adet)", no, "resimde", malzeme="S235JR",
             agirlik=f"{top_kg:.1f} kg".replace(".", ","))
    return sf


def sayfalar(c, ilk_no):
    no = ilk_no
    for e in gruplar(c):
        yield _sayfa(c, e, no), f"Kaynaklı grup {e['isaret']}"
        no += 1
