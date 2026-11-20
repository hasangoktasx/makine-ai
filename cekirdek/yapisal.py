"""Yapısal çelik: profil kataloğu, kesit özellikleri, malzemeler ve eleman boyutlandırma.

Her makinede, platformda, kanopide, iskelede ortak olan şey taşıyıcı elemanlardır: kiriş, kolon, aşık, sac.
Dil modeli bir elemanın GÖREVİNİ söyler ("bu kiriş 10 m açıklıkta çatıyı taşıyor"); kesiti burada hesap seçer.
Model kesit seçmez; seçerse de hesap denetler.

Kesit ölçüleri [standart]: IPE, HEA, HEB EN 10365 (eski DIN 1025); kutu ve boru EN 10219. Kesit özellikleri
(alan, atalet, mukavemet momenti, birim ağırlık) ölçülerden hesaplanır; kök yarıçapı alana katılır. Katalog
değerleriyle karşılaştırma: testler/yapisal_test.py.

Hesap yöntemi [yaklaşık, mühendis kontrolü gerekir]: emniyet gerilmesi yaklaşımı. Eğilmede σ ≤ fy / 1.5,
sehim ≤ L / 250 (çatı) ya da L / 300 (döşeme); basınçta EN 1993-1-1 burkulma eğrisi b (α = 0.34) ile azaltılmış
taşıma gücü / 1.5. Yanal burulmalı burkulma hesaba katılmaz: kiriş üst başlığı aşık ya da kaplamayla tutulu kabul edilir.
"""
import math
from functools import lru_cache

# ---------------------------------------------------------------- malzemeler
MALZEME = {                     # yoğunluk kg/mm3, elastisite MPa, akma MPa
    "S235":      dict(ad="S235JR çelik", rho=7.85e-6, E=210_000.0, fy=235.0),
    "S275":      dict(ad="S275JR çelik", rho=7.85e-6, E=210_000.0, fy=275.0),
    "S355":      dict(ad="S355J2 çelik", rho=7.85e-6, E=210_000.0, fy=355.0),
    "paslanmaz": dict(ad="AISI 304 paslanmaz", rho=7.9e-6, E=200_000.0, fy=210.0),
    "aluminyum": dict(ad="Alüminyum 6061-T6", rho=2.7e-6, E=69_000.0, fy=240.0),
    "beton":     dict(ad="Beton C25/30", rho=2.4e-6, E=31_000.0, fy=None),
    "ahsap":     dict(ad="Çam kereste", rho=0.5e-6, E=11_000.0, fy=None),
    "kaucuk":    dict(ad="Kauçuk", rho=1.2e-6, E=None, fy=None),
    "plastik":   dict(ad="PE plastik", rho=0.95e-6, E=None, fy=None),
}
GAMMA = 1.5                     # emniyet katsayısı (emniyet gerilmesi yaklaşımı)

# ---------------------------------------------------------------- profil ölçüleri [standart]
# I ve H kesitleri: h yükseklik, b başlık genişliği, tw gövde, tf başlık, r kök yarıçapı (mm)
IPE = {n: dict(h=h, b=b, tw=tw, tf=tf, r=r) for n, (h, b, tw, tf, r) in {
    "IPE 100": (100, 55, 4.1, 5.7, 7), "IPE 120": (120, 64, 4.4, 6.3, 7), "IPE 140": (140, 73, 4.7, 6.9, 7),
    "IPE 160": (160, 82, 5.0, 7.4, 9), "IPE 180": (180, 91, 5.3, 8.0, 9), "IPE 200": (200, 100, 5.6, 8.5, 12),
    "IPE 220": (220, 110, 5.9, 9.2, 12), "IPE 240": (240, 120, 6.2, 9.8, 15), "IPE 270": (270, 135, 6.6, 10.2, 15),
    "IPE 300": (300, 150, 7.1, 10.7, 15), "IPE 330": (330, 160, 7.5, 11.5, 18), "IPE 360": (360, 170, 8.0, 12.7, 18),
    "IPE 400": (400, 180, 8.6, 13.5, 21), "IPE 450": (450, 190, 9.4, 14.6, 21), "IPE 500": (500, 200, 10.2, 16.0, 21),
}.items()}
HEA = {n: dict(h=h, b=b, tw=tw, tf=tf, r=r) for n, (h, b, tw, tf, r) in {
    "HEA 100": (96, 100, 5.0, 8.0, 12), "HEA 120": (114, 120, 5.0, 8.0, 12), "HEA 140": (133, 140, 5.5, 8.5, 12),
    "HEA 160": (152, 160, 6.0, 9.0, 15), "HEA 180": (171, 180, 6.0, 9.5, 15), "HEA 200": (190, 200, 6.5, 10.0, 18),
    "HEA 220": (210, 220, 7.0, 11.0, 18), "HEA 240": (230, 240, 7.5, 12.0, 21), "HEA 260": (250, 260, 7.5, 12.5, 24),
    "HEA 280": (270, 280, 8.0, 13.0, 24), "HEA 300": (290, 300, 8.5, 14.0, 27),
}.items()}
HEB = {n: dict(h=h, b=b, tw=tw, tf=tf, r=r) for n, (h, b, tw, tf, r) in {
    "HEB 100": (100, 100, 6.0, 10.0, 12), "HEB 120": (120, 120, 6.5, 11.0, 12), "HEB 140": (140, 140, 7.0, 12.0, 12),
    "HEB 160": (160, 160, 8.0, 13.0, 15), "HEB 180": (180, 180, 8.5, 14.0, 15), "HEB 200": (200, 200, 9.0, 15.0, 18),
    "HEB 220": (220, 220, 9.5, 16.0, 18), "HEB 240": (240, 240, 10.0, 17.0, 21), "HEB 260": (260, 260, 10.0, 17.5, 24),
    "HEB 280": (280, 280, 10.5, 18.0, 24), "HEB 300": (300, 300, 11.0, 19.0, 27),
}.items()}
# Kare kutu (EN 10219 soğuk şekillendirilmiş): a kenar, t et. Dış köşe yarıçapı ≈ 2t (t ≤ 6), 2.5t (t > 6)
KUTU = {f"{a}x{a}x{t:g}": dict(a=a, t=t) for a, t in [
    (40, 2), (40, 3), (50, 3), (60, 3), (60, 4), (70, 4), (80, 3), (80, 4), (80, 5), (90, 4), (100, 4), (100, 5),
    (100, 6), (120, 5), (120, 6), (140, 5), (140, 6), (150, 6), (160, 6), (160, 8), (180, 8), (200, 6), (200, 8),
    (200, 10), (250, 8), (250, 10), (300, 10), (300, 12)]}
# Dikdörtgen kutu: b × h × t (h yükseklik, güçlü eksen)
KUTU_DIK = {f"{b}x{h}x{t:g}": dict(b=b, h=h, t=t) for b, h, t in [
    (40, 60, 3), (40, 80, 3), (50, 100, 3), (50, 100, 4), (60, 120, 4), (80, 120, 4), (80, 160, 5), (100, 150, 5),
    (100, 200, 6), (100, 250, 8), (150, 250, 8), (150, 300, 10), (200, 300, 10), (200, 400, 10)]}
# Boru (EN 10219 / EN 10210): D dış çap × t et
BORU = {f"Ø{D:g}x{t:g}": dict(D=D, t=t) for D, t in [
    (33.7, 3), (42.4, 3), (48.3, 3), (60.3, 3), (60.3, 4), (76.1, 3), (76.1, 4), (88.9, 4), (114.3, 4), (114.3, 5),
    (139.7, 5), (168.3, 6), (219.1, 6), (219.1, 8), (273, 8), (323.9, 10)]}
AILELER = {"IPE": IPE, "HEA": HEA, "HEB": HEB, "KUTU": KUTU, "DIKDORTGEN": KUTU_DIK, "BORU": BORU}


def aile(ad):
    """Profil adından aile adı: 'IPE 220' -> 'IPE', '100x100x4' -> 'KUTU'."""
    for a, t in AILELER.items():
        if ad in t:
            return a
    raise KeyError(f"'{ad}' adlı profil katalogda yok")


# ---------------------------------------------------------------- kesit özellikleri
@lru_cache(maxsize=None)
def ozellik(ad):
    """dict(A mm2, Iy, Iz mm4, Wy, Wz mm3, iy, iz mm, kgm, h, b). y güçlü eksen (yüksekliğe dik)."""
    a = aile(ad)
    t = AILELER[a][ad]
    if a in ("IPE", "HEA", "HEB"):
        h, b, tw, tf, r = t["h"], t["b"], t["tw"], t["tf"], t["r"]
        hw = h - 2 * tf
        kok = (4 - math.pi) * r * r                                 # dört kök dolgusu
        A = 2 * b * tf + hw * tw + kok
        Iy = (b * h**3 - (b - tw) * hw**3) / 12.0 + kok * (hw / 2.0 - 0.2234 * r) ** 2
        Iz = (2 * tf * b**3 + hw * tw**3) / 12.0 + kok * (tw / 2.0 + 0.2234 * r) ** 2
        Wy, Wz, H, B = Iy / (h / 2.0), Iz / (b / 2.0), h, b
    elif a in ("KUTU", "DIKDORTGEN"):
        B, H = (t["a"], t["a"]) if a == "KUTU" else (t["b"], t["h"])
        s = t["t"]
        ro = 2.0 * s if s <= 6 else 2.5 * s
        ri = ro - s
        kose = (4 - math.pi) * (ro * ro - ri * ri)                 # köşe yuvarlatmasının eksilttiği alan (yaklaşık)
        A = B * H - (B - 2 * s) * (H - 2 * s) - kose
        Iy = (B * H**3 - (B - 2 * s) * (H - 2 * s) ** 3) / 12.0 - kose * (H / 2.0 - ro / 2.0) ** 2
        Iz = (H * B**3 - (H - 2 * s) * (B - 2 * s) ** 3) / 12.0 - kose * (B / 2.0 - ro / 2.0) ** 2
        Wy, Wz = Iy / (H / 2.0), Iz / (B / 2.0)
    else:
        D, s = t["D"], t["t"]
        d = D - 2 * s
        A = math.pi / 4 * (D * D - d * d)
        Iy = Iz = math.pi / 64 * (D**4 - d**4)
        Wy = Wz = Iy / (D / 2.0)
        H = B = D
    return dict(A=A, Iy=Iy, Iz=Iz, Wy=Wy, Wz=Wz, iy=math.sqrt(Iy / A), iz=math.sqrt(Iz / A),
                kgm=A * 7.85e-3, h=H, b=B, aile=a)


def sirali(aile_adi):
    """Ailenin profilleri, birim ağırlığa göre hafiften ağıra."""
    return sorted(AILELER[aile_adi], key=lambda n: ozellik(n)["kgm"])


# ---------------------------------------------------------------- yükler [yaklaşık, TS EN 1991]
KAR_KN_M2 = 0.75          # zemin kar yükü (Marmara kıyı kesimi, düşük kotta yaklaşık); çatı biçim katsayısı 0.8
KAPLAMA_KN_M2 = 0.15      # trapez sac / sandviç panel öz ağırlığı (yaklaşık)
RUZGAR_KN_M2 = 0.6        # tasarım rüzgâr basıncı (açık arazi, ≤ 10 m, yaklaşık)


def cati_yuku(kar=KAR_KN_M2, kaplama=KAPLAMA_KN_M2):
    """Çatıya düşen tasarım yükü, kN/m² (= N/mm × 1e-3 /mm)."""
    return 0.8 * kar + kaplama


# ---------------------------------------------------------------- eleman boyutlandırma
def _chi(lam_bar, alfa=0.34):
    """EN 1993-1-1 burkulma azaltma katsayısı (eğri b varsayılan)."""
    if lam_bar <= 0.2:
        return 1.0
    phi = 0.5 * (1 + alfa * (lam_bar - 0.2) + lam_bar**2)
    return min(1.0, 1.0 / (phi + math.sqrt(phi * phi - lam_bar * lam_bar)))


def kiris_denetle(ad, aciklik, q, malzeme="S235", sehim_orani=250, uc="basit", P=0.0):
    """Kiriş: yayılı yük q (N/mm, kendi ağırlığı eklenir) ve ortada tekil P (N). uc: 'basit' | 'konsol'.
    dict(gecti, gerilme, sinir, sehim, sehim_sinir, kullanim) döndürür."""
    o, m = ozellik(ad), MALZEME[malzeme]
    q = q + o["kgm"] * 9.81e-3                                     # öz ağırlık, N/mm
    L, E, I = aciklik, m["E"], o["Iy"]
    if uc == "konsol":
        M = q * L * L / 2.0 + P * L
        f = q * L**4 / (8 * E * I) + P * L**3 / (3 * E * I)
        f_sinir = 2 * L / sehim_orani
    else:
        M = q * L * L / 8.0 + P * L / 4.0
        f = 5 * q * L**4 / (384 * E * I) + P * L**3 / (48 * E * I)
        f_sinir = L / sehim_orani
    sigma, sinir = M / o["Wy"], m["fy"] / GAMMA
    return dict(gecti=sigma <= sinir and f <= f_sinir, gerilme=round(sigma, 1), sinir=round(sinir, 1),
                sehim=round(f, 1), sehim_sinir=round(f_sinir, 1), kullanim=round(max(sigma / sinir, f / f_sinir), 2))


def kolon_denetle(ad, boy, N, M=0.0, malzeme="S235", K=1.0):
    """Kolon: eksenel basınç N (N), uçta eğilme M (Nmm), burkulma boyu katsayısı K (konsol kolon 2.0).
    Etkileşim: N / Nb + M / Mel ≤ 1 (basit, güvenli yanda)."""
    o, m = ozellik(ad), MALZEME[malzeme]
    Lk = K * boy
    i = min(o["iy"], o["iz"]) if M == 0 else o["iy"]             # momentli kolonda güçlü eksen; ayrıca zayıf eksen denetimi
    lam = Lk / min(o["iy"], o["iz"])
    lam1 = math.pi * math.sqrt(m["E"] / m["fy"])
    Nb = _chi(lam / lam1) * o["A"] * m["fy"] / GAMMA
    Mel = o["Wy"] * m["fy"] / GAMMA
    oran = N / Nb + M / Mel
    return dict(gecti=oran <= 1.0 and lam <= 200, narinlik=round(lam), kullanim=round(oran, 2),
                N_tasima=round(Nb), i=round(i, 1))


def kiris_sec(aile_adi, aciklik, q, **kw):
    """Ailenin denetimi geçen en hafif kirişi: (ad, sonuç). Hiçbiri geçmezse (None, en ağırın sonucu)."""
    son = None
    for ad in sirali(aile_adi):
        son = (ad, kiris_denetle(ad, aciklik, q, **kw))
        if son[1]["gecti"]:
            return son
    return None, son[1]


def kolon_sec(aile_adi, boy, N, M=0.0, **kw):
    son = None
    for ad in sirali(aile_adi):
        son = (ad, kolon_denetle(ad, boy, N, M, **kw))
        if son[1]["gecti"]:
            return son
    return None, son[1]


# ---------------------------------------------------------------- 3B katı
@lru_cache(maxsize=None)
def kesit(ad):
    """Profil kesiti (build123d Sketch), orijinde ortalı; yükseklik +y (çizim düzleminde), genişlik x."""
    from build123d import Circle, Polygon, RectangleRounded, fillet
    a = aile(ad)
    t = AILELER[a][ad]
    if a in ("IPE", "HEA", "HEB"):
        h, b, tw, tf, r = t["h"], t["b"], t["tw"], t["tf"], t["r"]
        x, y = b / 2.0, h / 2.0
        sk = Polygon((-x, -y), (x, -y), (x, -y + tf), (tw / 2, -y + tf), (tw / 2, y - tf), (x, y - tf), (x, y),
                     (-x, y), (-x, y - tf), (-tw / 2, y - tf), (-tw / 2, -y + tf), (-x, -y + tf), align=None)
        return fillet([v for v in sk.vertices() if abs(abs(v.X) - tw / 2) < 1e-6], r)
    if a in ("KUTU", "DIKDORTGEN"):
        B, H = (t["a"], t["a"]) if a == "KUTU" else (t["b"], t["h"])
        s = t["t"]
        ro = 2.0 * s if s <= 6 else 2.5 * s
        return RectangleRounded(B, H, ro) - RectangleRounded(B - 2 * s, H - 2 * s, max(ro - s, 0.5))
    return Circle(t["D"] / 2.0) - Circle(t["D"] / 2.0 - t["t"])


def kati(ad, boy, eksen="z"):
    """Profil katısı. eksen 'z': tabanı z=0'da dik, gövde X yönünde; 'x' / 'y': orijinde ortalı yatay, yükseklik z'de."""
    from build123d import Plane, Pos, Rot, extrude
    k = kesit(ad)
    if eksen == "z":
        return extrude(k, boy)
    if eksen == "x":
        return extrude(Plane.YZ * k, boy / 2.0, both=True)
    return Rot(0, 0, 90) * extrude(Plane.YZ * k, boy / 2.0, both=True)
