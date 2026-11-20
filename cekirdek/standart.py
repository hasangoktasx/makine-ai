"""Standart parça kütüphanesi: katalog ölçülerinden gerçek biçimli katılar.

Ölçüler cekirdek/katalog.py tablolarından gelir; burada yalnız geometri kurulur. Paketler bu
işlevleri çağırır, parçayı yerine taşır. Aynı ölçüdeki parça bir kez kurulur (önbellek) ve taşınarak
çoğaltılır; böylece 50 rulo, 50 kez dişli kesmek anlamına gelmez.

Çoğu işlev (ayrıntılı, sade) çifti döndürür:
  ayrıntılı  STEP ve 3B görünüm için: dişler, bakla konturu, soğutma kanatları. Üst üste binen katılardan
             oluşan bir bileşik olabilir; hacmi anlamsızdır, kütle katalogdan verilir.
  sade       çakışma denetimi ve teknik resim için: aynı zarfı dolduran tek, temiz katı.

Yerel eksenler her işlevin başında yazılıdır.
"""
import math
from functools import lru_cache

from build123d import (Axis, Box, Circle, Compound, Cylinder, Plane, Polygon, Pos, Rectangle, RectangleRounded,
                       RegularPolygon, Rot, SlotCenterToCenter, Torus, extrude, fillet, revolve)

from . import katalog as K


def _sil_y(r, boy):
    """Ekseni Y olan, orijinde ortalı silindir."""
    return Cylinder(r, boy, rotation=(90, 0, 0))


def _sil_x(r, boy):
    return Cylinder(r, boy, rotation=(0, 90, 0))


def _bilesik(*katilar):
    """Katıları ağaçsız tek bileşikte toplar. Ağaçsız olması önemli: taşınan kopyalar STEP ve GLB dosyasına
    tek bir gövdenin örnekleri olarak yazılır; ağaçlı bileşikte her kopya baştan yazılır (dosya 100 kat büyür)."""
    return Compound([s for k in katilar if k is not None for s in k.solids()])


# ---------------------------------------------------------------- profiller
@lru_cache(maxsize=None)
def upn_kesit(ad):
    """UPN kesiti (DIN 1026-1): eğimli flanş, kök ve uç yarıçapı. Çizim düzleminde gövde sırtı x=0'da,
    flanşlar +x yönünde, yükseklik +y."""
    u = K.UPN[ad]
    h, b, tw, tf = u["h"], u["b"], u["tw"], u["tf"]
    uc = tf - K.UPN_EGIM * b / 2.0                       # flanş ucundaki kalınlık
    kok = tf + K.UPN_EGIM * (b / 2.0 - tw)               # gövde dibindeki kalınlık
    sk = Polygon((0, 0), (b, 0), (b, uc), (tw, kok), (tw, h - kok), (b, h - uc), (b, h), (0, h), align=None)
    sk = fillet([v for v in sk.vertices() if abs(v.X - tw) < 1e-6], u["r1"])
    return fillet([v for v in sk.vertices() if abs(v.X - b) < 1e-6 and 1e-6 < v.Y < h - 1e-6], u["r2"])


@lru_cache(maxsize=None)
def kutu_kesit(ad):
    """Kare kutu profil kesiti (EN 10219), köşeleri yuvarlak, orijinde ortalı."""
    k = K.KUTU[ad]
    a, t = k["a"], k["t"]
    return RectangleRounded(a, a, 2.0 * t) - RectangleRounded(a - 2 * t, a - 2 * t, t)


def kutu_dik(ad, boy):
    """Z ekseni boyunca, tabanı Z=0'da kutu profil."""
    return extrude(kutu_kesit(ad), boy)


def kutu_yatay(ad, boy, eksen):
    """Orijinde ortalı, X ya da Y ekseni boyunca kutu profil."""
    duzlem = Plane.YZ if eksen == "x" else Plane.XZ
    return extrude(duzlem * kutu_kesit(ad), boy / 2.0, both=True)


# ---------------------------------------------------------------- zincir ve dişli
@lru_cache(maxsize=None)
def disli_kesit(zincir, z):
    """Zincir dişlisi yan profili. Diş dibi yuvaları 90° + i·(360/z) açılarında: yuvalardan biri tam üsttedir."""
    c = K.ZINCIR[zincir]
    o = K.disli(zincir, z)
    R, ra, ri = o["dp"] / 2.0, o["da"] / 2.0, o["ri"]
    uc = max(ri, (2 * ra * math.sin(math.pi / z) - 0.12 * c["p"]) / 2.0)     # diş üstünde 0,12p genişlikte düzlük kalır
    bosluk = Pos(R, 0) * Circle(ri) + Polygon((R, -ri), (ra + 1, -uc), (ra + 1, uc), (R, ri), align=None)
    return Circle(ra) - [Rot(0, 0, 90 + i * 360.0 / z) * bosluk for i in range(z)]


def _bakla_noktalari(zincir, z, m):
    """Eşit iki dişli arasındaki kapalı halkada makara merkezleri (x, z). İlk dişli orijinde, ikincisi (m·p, 0)."""
    p = K.ZINCIR[zincir]["p"]
    R = K.disli(zincir, z)["dp"] / 2.0
    C, adim = m * p, 2 * math.pi / z
    n = [(i * p, R) for i in range(m + 1)]                                             # üst kol
    n += [(C + R * math.cos(math.pi / 2 - j * adim), R * math.sin(math.pi / 2 - j * adim)) for j in range(1, z // 2 + 1)]
    n += [(C - i * p, -R) for i in range(1, m + 1)]                                    # alt kol
    n += [(R * math.cos(-math.pi / 2 - j * adim), R * math.sin(-math.pi / 2 - j * adim)) for j in range(1, z // 2)]
    return n


@lru_cache(maxsize=None)
def zincir_halkasi(zincir, z, m):
    """Eşit iki dişliyi saran kapalı zincir halkası, bakla sayısı 2m + z.

    Yerel eksen: zincir düzlemi XZ, ilk dişli ekseni orijinde, ikincisi (m·p, 0, 0); kalınlık Y'de ortalı.
    Sade biçim iki yan plaka kuşağıdır; dişlinin dişleri kuşakların arasından geçer, çakışmaz."""
    c = K.ZINCIR[zincir]
    p, h2, b1, b4 = c["p"], c["h2"], c["b1"], c["b4"]
    R = K.disli(zincir, z)["dp"] / 2.0
    C, kal = m * p, (b4 - b1) / 2.0
    y_plaka = b1 / 2.0 + kal / 2.0

    def cift(kesit):
        govde = extrude(Plane.XZ * kesit, kal / 2.0, both=True)
        return Pos(0, y_plaka, 0) * govde, Pos(0, -y_plaka, 0) * govde

    kusak = Pos(C / 2.0, 0) * (SlotCenterToCenter(C, 2 * R + h2) - SlotCenterToCenter(C, 2 * R - h2))
    a, b = cift(kusak)
    sade = a + b

    n = _bakla_noktalari(zincir, z, m)
    baklalar = []
    for (x0, z0), (x1, z1) in zip(n, n[1:] + n[:1]):
        aci = math.degrees(math.atan2(z1 - z0, x1 - x0))
        baklalar.append(Pos((x0 + x1) / 2.0, (z0 + z1) / 2.0) * Rot(0, 0, aci) * SlotCenterToCenter(p, 0.94 * h2))
    plaka = baklalar[0] + baklalar[1:]
    makara = _sil_y(c["d1"] / 2.0, b1)
    ayrinti = _bilesik(*cift(plaka), *[Pos(x, 0, zz) * makara for x, zz in n])
    return ayrinti, sade


# ---------------------------------------------------------------- rulolar
def _dislili_bas(zincir, z, mil):
    """Rulo ucuna kaynaklı çift dişli başlık. Boru ucu y=0'da, başlık +y yönünde.
    (ayrıntılı katılar, sade katılar, başlık boyu, iki diş sırasının y konumu)"""
    c = K.ZINCIR[zincir]
    o = K.disli(zincir, z)
    y1 = BAS_BOSLUK + c["b4"] / 2.0
    y2 = y1 + c["b4"] + SIRA_BOSLUK
    boy, gobek_r = bas_boyu(zincir), bas_gobek_r(zincir, z)
    gobek = Pos(0, boy / 2.0, 0) * (_sil_y(gobek_r, boy) - _sil_y(mil / 2.0 + 1.0, boy + 2))
    dis = extrude(Plane.XZ * (disli_kesit(zincir, z) - Circle(gobek_r - 0.5)), c["bf"] / 2.0, both=True)
    disk = _sil_y(o["da"] / 2.0, c["bf"]) - _sil_y(gobek_r - 0.5, c["bf"] + 2)
    return ([gobek, Pos(0, y1, 0) * dis, Pos(0, y2, 0) * dis],
            [gobek, Pos(0, y1, 0) * disk, Pos(0, y2, 0) * disk], boy, (y1, y2))


BAS_BOSLUK = 4.0     # boru ucu ile ilk zincirin pim ucu arası (muhafaza dudağı buraya iner)
SIRA_BOSLUK = 5.0    # yan yana iki zincirin pim uçları arası (08B'de sıralar arası 22 mm: rulo üreticisi kataloğu)
GOVDE_BOSLUK = 4.5   # dıştaki zincirin pim ucu ile şase gövdesi arası
SERBEST_BOSLUK = 10.0  # dişlisiz uçta boru ile şase gövdesi arası (yatak cıvatasının başı buraya sığar)


def bas_boyu(zincir):
    """Çift dişli başlığın boru ucundan itibaren boyu."""
    c = K.ZINCIR[zincir]
    return BAS_BOSLUK + 1.5 * c["b4"] + SIRA_BOSLUK + c["bf"] / 2.0 + 2.0


def bas_gobek_r(zincir, z):
    """Başlık göbeğinin yarıçapı: zincir plakasının iç kenarının 2 mm altında kalır."""
    return (K.disli(zincir, z)["dp"] - K.ZINCIR[zincir]["h2"]) / 2.0 - 2.0




def dislili_bolge(zincir):
    """Dişli tarafında boru ucundan şase gövdesinin iç yüzüne kadar gereken mesafe."""
    return BAS_BOSLUK + 2 * K.ZINCIR[zincir]["b4"] + SIRA_BOSLUK + GOVDE_BOSLUK


@lru_cache(maxsize=None)
def rulo_sabit_milli(rulo_ad, W, zincir, z):
    """Çift dişlili, sabit milli konveyör rulosu. Mil uçları iç dişlidir; şase gövdesine dışarıdan cıvatalanır.

    Yerel eksen: rulo ekseni Y, boru orijinde ortalı (y = ±W/2), dişli başlık +y ucunda.
    Mil, şasenin iki gövdesi arasını doldurur: -y'de boru ucundan SERBEST_BOSLUK, +y'de dişli bölgesi kadar taşar.
    (ayrıntılı, sade, boru, dişli sıralarının y konumu)"""
    r = next(x for x in K.RULO if x["ad"] == rulo_ad)
    d, et, mil = r["d"], r["et"], r["mil"]
    bas_a, bas_s, _boy, (y1, y2) = _dislili_bas(zincir, z, mil)
    y_alt, y_ust = -(W / 2.0 + SERBEST_BOSLUK) + 0.3, W / 2.0 + dislili_bolge(zincir) - 0.3
    mil_boy, mil_y = y_ust - y_alt, (y_ust + y_alt) / 2.0
    cv = K.CIVATA[r["civata"]]
    delik = _sil_y(cv["d"] / 2.0, 16.0)
    mil_a = Pos(0, mil_y, 0) * _sil_y(mil / 2.0, mil_boy) - [Pos(0, y_alt + 8, 0) * delik, Pos(0, y_ust - 8, 0) * delik]
    boru = _sil_y(d / 2.0, W) - _sil_y(d / 2.0 - et, W + 2)
    _rd, rD, rB = K.RULMAN[r["rulman"]]
    yuva = _halka_y(d / 2.0 - et, rD / 2.0, rB + 4.0)                            # boruya preslenen rulman yuvası
    ic = [k for y in (W / 2.0 - rB / 2.0 - 4.0, -W / 2.0 + rB / 2.0 + 4.0)
          for k in [Pos(0, y, 0) * yuva] + [Pos(0, y, 0) * b for b in rulman(mil, rD, rB)]]
    ayrinti = _bilesik(boru, *ic, mil_a, *[Pos(0, W / 2.0, 0) * k for k in bas_a])
    dolu = _sil_y(d / 2.0, W)
    sade = dolu + Pos(0, mil_y, 0) * _sil_y(mil / 2.0, mil_boy) + [Pos(0, W / 2.0, 0) * k for k in bas_s]
    return ayrinti, sade, dolu, (W / 2.0 + y1, W / 2.0 + y2)


@lru_cache(maxsize=None)
def rulo_canli_milli(rulo_ad, W, zincir, z, mil, mil_uc, y_alt, y_kademe, y_ust):
    """Tahrik rulosu: uç diskleri mile kaynaklı, mil boruyla birlikte döner.

    Mil y_alt..y_kademe arasında 'mil' çapındadır (yataklar buraya oturur), y_kademe..y_ust arasında
    'mil_uc' çapına iner (redüktörün delik mili buraya geçer). Eksenler rulo_sabit_milli ile aynı."""
    r = next(x for x in K.RULO if x["ad"] == rulo_ad)
    d, et = r["d"], r["et"]
    bas_a, bas_s, _boy, _ = _dislili_bas(zincir, z, mil)
    mil_k = Pos(0, (y_kademe + y_alt) / 2.0, 0) * _sil_y(mil / 2.0, y_kademe - y_alt)
    mil_k += Pos(0, (y_ust + y_kademe) / 2.0, 0) * _sil_y(mil_uc / 2.0, y_ust - y_kademe)
    boru = _sil_y(d / 2.0, W) - _sil_y(d / 2.0 - et, W + 2)
    disk = _sil_y(d / 2.0 - et, 8.0) - _sil_y(mil / 2.0, 10.0)
    ayrinti = _bilesik(boru, Pos(0, W / 2.0 - 4, 0) * disk, Pos(0, -W / 2.0 + 4, 0) * disk, mil_k,
                       *[Pos(0, W / 2.0, 0) * k for k in bas_a])
    dolu = _sil_y(d / 2.0, W)
    sade = dolu + mil_k + [Pos(0, W / 2.0, 0) * k for k in bas_s]
    return ayrinti, sade, dolu


# ---------------------------------------------------------------- yatak, redüktör, motor
@lru_cache(maxsize=None)
def yatak_ucfl(mil):
    """İki cıvatalı flanşlı yatak ünitesi (UCFL), iç yapısıyla. Yerel eksen: mil ekseni Y, oturma yüzeyi y=0,
    gövde +y'de, cıvatalar X ekseni üzerinde ±J/2'de. Ayrıntılı biçim: döküm gövde ve içindeki rulman eki
    (dış bilezik, uzun iç bilezik, bilya kafesi). (ayrıntılı, sade)"""
    y = K.YATAK[mil]
    cv = K.CIVATA[y["civata"]]
    taban = Circle(y["en"] / 2.0) + SlotCenterToCenter(y["J"], y["L"] - y["J"])
    taban -= [Pos(s * y["J"] / 2.0, 0) * Circle(cv["d"] / 2.0 + 1.0) for s in (1, -1)]
    flans = extrude(Plane.XZ * taban, -y["kal"])
    kovan = Pos(0, y["der"] * 0.4, 0) * _sil_y(y["en"] * 0.43, y["der"] * 0.8)
    bilezik = Pos(0, y["der"] / 2.0, 0) * _sil_y(mil / 2.0 + 6.0, y["der"])
    sade = (flans + kovan + bilezik) - Pos(0, y["der"] / 2.0, 0) * _sil_y(mil / 2.0, y["der"] + 4)
    dis_r = min(y["en"] * 0.39, mil / 2.0 + 0.3 * mil + 7.0)                   # rulman ekinin dış yarıçapı
    govde = (flans + kovan) - Pos(0, y["der"] / 2.0, 0) * _sil_y(dis_r, y["der"] + 4)
    ek_y, ek_b = y["der"] * 0.45, y["der"] * 0.5
    ek = [Pos(0, ek_y, 0) * k for k in rulman(mil, 2 * dis_r, ek_b)]
    uzun_ic = Pos(0, y["der"] / 2.0, 0) * _halka_y(mil / 2.0 + 0.28 * (dis_r - mil / 2.0), mil / 2.0, y["der"])
    return _bilesik(govde, *ek, uzun_ic), sade


def _halka_y(r_dis, r_ic, boy):
    """Ekseni Y olan, orijinde ortalı halka (boru)."""
    return _sil_y(r_dis, boy) - _sil_y(r_ic, boy + 2)


def _halka_x(r_dis, r_ic, boy):
    return _sil_x(r_dis, boy) - _sil_x(r_ic, boy + 2)


def kovan_r(D, a):
    """Redüktörün çıkış milini saran yan kovanın dış yarıçapı (tork kolunun deliği buna göre açılır)."""
    return D / 2.0 + 0.22 * a + 6.0


def rulman(d, D, B, eksen="y"):
    """Bilyalı rulmanın iç yapısı: dış bilezik, iç bilezik ve aralarında bilya kafesi. Orijinde ortalı.
    Kesitte rulman olarak okunur; bilyalar tek tek çizilmez."""
    halka = _halka_y if eksen == "y" else _halka_x
    kal = (D - d) / 2.0
    return [halka(D / 2.0, D / 2.0 - 0.28 * kal, B), halka(d / 2.0 + 0.28 * kal, d / 2.0, B),
            halka(D / 2.0 - 0.36 * kal, d / 2.0 + 0.36 * kal, 0.6 * B)]


@lru_cache(maxsize=None)
def reduktor(ad, govde):
    """Sonsuz vidalı, delik milli redüktör, iç yapısıyla (katalog ölçüleri; çark ve vida ölçüleri eksen aralığından
    türetilmiş yaklaşık değerlerdir).

    Yerel eksen: çıkış (delik mil) ekseni Y, gövde y'de ortalı; giriş (sonsuz vida) ekseni X yönünde ve çıkış
    ekseninin 'a' kadar ÜSTÜNDE; motor +x'te, flanş yüzü x = G'de. Gövde x'te -H1..G-12, z'de -H..R arasındadır.
    Ayrıntılı biçim: içi boş gövde, delik çıkış mili, dişli çark, sonsuz vida mili (motor mili girsin diye ucu
    delik), dört rulman, motor flanşı. (ayrıntılı, sade)"""
    r = next(x for x in K.REDUKTOR if x["ad"] == ad)
    g = K.IEC[govde]
    a, D, G, H1, L, G1, H, R = (r[k] for k in ("a", "D", "G", "H1", "L", "G1", "H", "R"))
    govde_x = G - 12.0                                  # gövdenin motor tarafındaki yüzü; flanş boynu buradan çıkar
    boy, yuk = govde_x + H1, H + R
    xm, zm = (govde_x - H1) / 2.0, (R - H) / 2.0
    et = max(5.0, 0.05 * a + 3.5)                       # gövde et kalınlığı
    mil_r = D / 2.0 + 0.12 * a + 3.0                    # delik çıkış milinin dış yarıçapı
    modul = max(1.5, a / 25.0)
    vida_r = (0.4 * a + 8.0) / 2.0                      # sonsuz vidanın taksimat yarıçapı
    cark_r = a - vida_r                                 # çarkın taksimat yarıçapı
    vida_mil_r = max(vida_r - 1.2 * modul, g["D"] / 2.0 + 3.0)

    dis = Pos(xm, 0, zm) * extrude(Plane.XZ * RectangleRounded(boy, yuk, min(boy, yuk) * 0.09), L / 2.0, both=True)
    kovan = _halka_y(kovan_r(D, a), mil_r + 0.6, G1)                  # çıkış milini saran yan kovanlar
    boyun_r = min(0.5 * a + 10.0, R - a)
    flans = Pos(G - 5.0, 0, a) * _halka_x(g["P"] / 2.0, vida_mil_r + 3.0, 10.0)
    boyun = Pos(govde_x + 1.0, 0, a) * _halka_x(boyun_r, vida_mil_r + 3.0, 2.0)
    sade = (dis + _sil_y(kovan_r(D, a), G1) + Pos(govde_x + 1.0, 0, a) * _sil_x(boyun_r, 2.0)
            + Pos(G - 5.0, 0, a) * _sil_x(g["P"] / 2.0, 10.0)) - _sil_y(D / 2.0 + 0.1, G1 + 4)

    ic = Pos(xm, 0, zm) * extrude(Plane.XZ * RectangleRounded(boy - 2 * et, yuk - 2 * et, 3.0), L / 2.0 - et, both=True)
    kabuk = dis - ic - _sil_y(mil_r + 0.6, L + 4) - Pos(xm, 0, a) * _sil_x(vida_mil_r + 3.0, boy + 4)
    cikis_mili = _halka_y(mil_r, D / 2.0 + 0.1, G1)
    dis_say = max(20, round(2 * cark_r / modul))
    cark_kesit = Circle(cark_r + modul) - [Rot(0, 0, i * 360.0 / dis_say) * Pos(cark_r + 0.35 * modul, 0)
                                           * Circle(0.8 * modul) for i in range(dis_say)] - Circle(mil_r)
    cark = extrude(Plane.XZ * cark_kesit, (0.55 * 2 * vida_r + 6.0) / 2.0, both=True)
    hatve = math.pi * modul
    vida = [Pos(xm, 0, a) * _sil_x(vida_mil_r, boy - 2 * et - 4.0) - Pos(govde_x - g["E"] / 2.0, 0, a)
            * _sil_x(g["D"] / 2.0 + 0.2, g["E"] + 2.0)]
    vida += [Pos((i - 3) * hatve, 0, a) * _halka_x(vida_r + modul, vida_mil_r - 0.5, 0.45 * hatve) for i in range(7)]
    rb = 0.18 * a + 4.0                                 # rulman genişliği
    rulmanlar = [Pos(0, sy * (L / 2.0 - et - rb / 2.0 - 1.0), 0) * k
                 for sy in (1, -1) for k in rulman(2 * mil_r, 2 * mil_r + 0.4 * a + 4.0, rb)]
    rulmanlar += [Pos(x, 0, a) * k for x in (-H1 + et + rb / 2.0 + 1.0, govde_x - et - rb / 2.0 - 1.0)
                  for k in rulman(2 * vida_mil_r, 2 * vida_mil_r + 0.3 * a + 4.0, rb, "x")]
    tapa = Pos(-H1 / 2.0, 0, R) * Cylinder(5.0, 6.0)
    kaburga = [Pos(sx, 0, zm) * Box(4.0, L + 6.0, yuk * 0.86) - Pos(sx, 0, zm) * Box(6.0, L - 1.0, yuk)
               for sx in (-H1 * 0.55, govde_x * 0.45)]
    return _bilesik(kabuk, kovan, boyun, flans, cikis_mili, cark, *vida, *rulmanlar, tapa, *kaburga), sade


@lru_cache(maxsize=None)
def motor(govde, AC, L):
    """IEC B14 flanşlı elektrik motoru, iç yapısıyla. Yerel eksen: mil ekseni X, flanş oturma yüzü x=0, gövde
    +x'te; mil ucu -x'e doğru E kadar çıkar ve redüktörün delik vida miline girer. AC gövde çapı ve L toplam
    boy üretici kataloğundan. Ayrıntılı biçim: kanatlı gövde, ön ve arka kapak, stator ve sargı başları, rotor,
    mil, iki rulman, fan ve davlumbaz, klemens kutusu. (ayrıntılı, sade, gövde boyu)"""
    g = K.IEC[govde]
    boy = L - g["E"]
    fan = 0.2 * boy
    arka = boy - fan                                       # arka kapağın dış yüzü
    r_govde = AC / 2.0 - 0.055 * AC                        # soğutma kanatlarının dibi
    et = 0.035 * AC + 2.0
    mil_r = g["D"] / 2.0
    on_kapak = Pos(4.0, 0, 0) * _halka_x(g["P"] / 2.0, mil_r + 1.0, 8.0)
    arka_kapak = Pos(arka - 4.0, 0, 0) * _halka_x(r_govde, mil_r + 1.0, 8.0)
    govde_k = Pos((8.0 + arka - 8.0) / 2.0, 0, 0) * _halka_x(r_govde, r_govde - et, arka - 16.0)
    xm, ls = (8.0 + arka - 8.0) / 2.0, 0.55 * (arka - 16.0)
    st_dis = r_govde - et
    st_ic = 0.62 * st_dis
    stator = Pos(xm, 0, 0) * _halka_x(st_dis, st_ic, ls)
    sargi = [Pos(xm + sx * (ls / 2.0 + 0.09 * ls), 0, 0) * _halka_x(0.93 * st_dis, 1.06 * st_ic, 0.18 * ls) for sx in (1, -1)]
    rotor = Pos(xm, 0, 0) * _halka_x(st_ic - 0.6, mil_r, ls)
    mil_bas, mil_son = -g["E"], arka + 0.55 * fan
    mil = Pos((mil_bas + mil_son) / 2.0, 0, 0) * _sil_x(mil_r, mil_son - mil_bas)
    rb = 0.5 * g["D"] + 3.0
    rulmanlar = [Pos(x, 0, 0) * k for x in (8.0 + rb / 2.0 + 1.0, arka - 8.0 - rb / 2.0 - 1.0)
                 for k in rulman(g["D"], 2.3 * g["D"] + 6.0, rb, "x")]
    pervane = [Pos(arka + 0.42 * fan, 0, 0) * _halka_x(0.40 * AC, mil_r, 0.1 * fan)]
    pervane += [Rot(i * 60.0, 0, 0) * Pos(arka + 0.56 * fan, 0, 0.25 * AC) * Box(0.22 * fan, 2.0, 0.26 * AC) for i in range(6)]
    davlumbaz = Pos(boy - fan / 2.0, 0, 0) * _halka_x(AC / 2.0, AC / 2.0 - 1.5, fan)
    davlumbaz_alin = Pos(boy - 1.0, 0, 0) * _halka_x(AC / 2.0, 0.18 * AC, 2.0)
    klemens = Pos(8.0 + (arka - 8.0) * 0.45, 0, AC / 2.0 + 0.05 * AC) * Box(0.34 * boy, 0.5 * AC, 0.22 * AC)
    kanat_boy = arka - 14.0
    kanat = Pos(8.0 + 3.0 + kanat_boy / 2.0, 0, (r_govde + AC / 2.0) / 2.0) * Box(kanat_boy, 2.5, AC / 2.0 - r_govde + 2.0)
    kanatlar = [Rot(i * 360.0 / 20, 0, 0) * kanat for i in range(20) if i not in (0, 1, 19)]   # klemens kutusunun altı boş
    zarf = Pos((8.0 + boy) / 2.0, 0, 0) * _sil_x(AC / 2.0, boy - 8.0)
    sade = Pos(4.0, 0, 0) * _sil_x(g["P"] / 2.0, 8.0) + zarf + klemens
    return _bilesik(on_kapak, arka_kapak, govde_k, stator, *sargi, rotor, mil, *rulmanlar, *pervane, davlumbaz,
                    davlumbaz_alin, klemens, *kanatlar), sade, boy


# ---------------------------------------------------------------- bağlantı elemanları
@lru_cache(maxsize=None)
def civata(olcu, boy, somunlu=False, kavrama=0.0):
    """Altıköşe başlı cıvata ve pulu. Yerel eksen: oturma yüzeyi z=0, pul ve baş +z'de, gövde -z'ye iner.
    somunlu ise 'kavrama' kalınlığının arkasına pul ve somun eklenir."""
    c = K.CIVATA[olcu]
    r_kose = c["s"] / math.sqrt(3.0)
    pul = Pos(0, 0, c["pul_t"] / 2.0) * Cylinder(c["pul"] / 2.0, c["pul_t"])
    bas = Pos(0, 0, c["pul_t"]) * extrude(RegularPolygon(r_kose, 6), c["k"])
    govde = Pos(0, 0, -boy / 2.0) * Cylinder(c["d"] / 2.0 - 0.05, boy)
    katilar = [pul, bas, govde]
    if somunlu:
        katilar.append(Pos(0, 0, -kavrama - c["pul_t"] / 2.0) * Cylinder(c["pul"] / 2.0, c["pul_t"]))
        katilar.append(Pos(0, 0, -kavrama - c["pul_t"] - c["somun"]) * extrude(RegularPolygon(r_kose, 6), c["somun"]))
    return _bilesik(*katilar)


def civata_boyu(olcu, kavrama, somunlu=True):
    """Kavranan kalınlığa göre standart cıvata boyu (5 mm adımla yukarı yuvarlanır)."""
    c = K.CIVATA[olcu]
    gerek = kavrama + (c["pul_t"] + c["somun"] + 2.0 if somunlu else 0.0)
    return float(max(16, 5 * math.ceil(gerek / 5.0)))


def duz_sac(en, boy, kal, delikler=()):
    """Orijinde ortalı düz sac, kalınlık Z'de. delikler: (x, y, çap)."""
    kesit = Rectangle(en, boy)
    if delikler:
        kesit -= [Pos(x, y) * Circle(cap / 2.0) for x, y, cap in delikler]
    return extrude(kesit, kal / 2.0, both=True)


@lru_cache(maxsize=None)
def tork_kolu_kesit(D, a, H1):
    """Redüktör tork kolunun kesim konturu: mil çevresinde pabuç, -x yönünde kol, ucunda cıvata deliği.
    (kontur, kol boyu, mil deliği yarıçapı)"""
    r_h = kovan_r(D, a) + 1.0                           # redüktörün çıkış kovanı bu delikten geçer
    boy = H1 + 70.0
    kesit = Circle(r_h + 15.0) + Pos(-boy / 2.0, 0) * SlotCenterToCenter(boy, 36.0)
    return kesit - Circle(r_h) - Pos(-boy, 0) * Circle(6.5), boy, r_h


# ---------------------------------------------------------------- dönel parçalar, boru, flanş, vana
def donel(noktalar, aci=360.0):
    """(r, z) köşe noktalarından Z ekseni çevresinde dönel katı. aci < 360 ise XZ düzleminden +Y'ye doğru dilim.
    Tank gövdesi, konik taban, ceket, halka, izolasyon gibi sac işleri böyle kurulur."""
    return revolve(Plane.XZ * Polygon(*noktalar, align=None), Axis.Z, aci)


def halka_z(r_dis, r_ic, z0, z1):
    """Ekseni Z olan halka (silindirik sac, lama çember): z0..z1 arasında."""
    return donel([(r_ic, z0), (r_dis, z0), (r_dis, z1), (r_ic, z1)])


def koni_sac(r0, R, z0, egim, t, R_dis=None):
    """Konik taban sacı: iç (üst) yüzeyi (r0, z0) noktasından başlar, yatayla 'egim' derece yükselerek R yarıçapında
    silindirik gövdenin iç yüzüne ulaşır; R..R_dis arasında gövdenin alt ucuna oturacak düz bir basamak bırakır.
    Sac kalınlığı yüzeye dik ölçülür. (katı, kenar kotu: iç yüzeyin R'deki yüksekliği)"""
    R_dis = R if R_dis is None else R_dis
    tg = math.tan(math.radians(egim))
    tv = t / math.cos(math.radians(egim))
    z_kenar = z0 + (R - r0) * tg
    nokta = [(r0, z0), (R, z_kenar)]
    if R_dis > R:
        nokta.append((R_dis, z_kenar))
    nokta += [(R_dis, z0 + (R_dis - r0) * tg - tv), (r0, z0 - tv)]
    return donel(nokta), z_kenar


def boru_z(d, et, boy):
    """Ekseni Z olan boru, z = 0..boy."""
    return Pos(0, 0, boy / 2.0) * (Cylinder(d / 2.0, boy) - Cylinder(d / 2.0 - et, boy + 2))


def flans_acilari(dn):
    """Flanş cıvata deliklerinin açıları: delikler eksen çizgilerinin iki yanına simetrik dizilir (EN 1092-1)."""
    n = K.FLANS_PN16[dn]["adet"]
    return [180.0 / n + i * 360.0 / n for i in range(n)]


@lru_cache(maxsize=None)
def flans(dn, kor=False):
    """EN 1092-1 PN16 düz kaynak flanşı (tip 01); kor=True ise kör flanş (tip 05). Yerel: eksen Z, z = 0..b.
    Düz flanşın deliği boru dış çapındadır (boru içinden geçer, iki yandan köşe kaynağı)."""
    f = K.FLANS_PN16[dn]
    kesit = Circle(f["D"] / 2.0) - [Rot(0, 0, a) * Pos(f["K"] / 2.0, 0) * Circle(f["delik"] / 2.0) for a in flans_acilari(dn)]
    if not kor:
        kesit -= Circle(K.BORU[dn]["d"] / 2.0)
    return extrude(kesit, f["b"])


@lru_cache(maxsize=None)
def kelebek_vana(dn):
    """Flanş arası (wafer) kollu kelebek vana, iç yapısıyla: gövde halkası, klape, mil, boyun, kol.
    Yerel: boru ekseni Z, gövde z = 0..F arasında; mil -Y yönünde çıkar, kol X boyunca uzanır. (ayrıntılı, sade)"""
    v = K.KELEBEK_VANA[dn]
    F, ro, ri, yb = v["F"], v["govde"] / 2.0, dn / 2.0, v["boyun"]
    govde = Pos(0, 0, F / 2.0) * (Cylinder(ro, F) - Cylinder(ri, F + 2))
    conta = Pos(0, 0, F / 2.0) * (Cylinder(ri + 3.0, F - 6.0) - Cylinder(ri - 1.5, F))        # kauçuk manşet
    klape = Pos(0, 0, F / 2.0) * Cylinder(ri - 2.0, 5.0)
    mil = Pos(0, -(yb - ri) / 2.0 + ri * 0.0, F / 2.0) * _sil_y(6.0, yb + ri)
    boyun = Pos(0, -(ro - 2.0 + yb - 14.0) / 2.0, F / 2.0) * _halka_y(13.0, 6.2, yb - 14.0 - ro + 2.0)
    tabla = Pos(0, -(yb - 10.0), F / 2.0) * (Box(64.0, 8.0, 44.0) - _sil_y(6.2, 12.0))
    kol = Pos(v["kol"] / 2.0 - 32.0, -(yb + 4.0), F / 2.0) * Box(v["kol"], 8.0, 24.0)
    tutamak = Pos(v["kol"] - 32.0 - 45.0, -(yb + 4.0), F / 2.0) * Box(90.0, 14.0, 30.0)
    sade = Pos(0, 0, F / 2.0) * Cylinder(ro, F) + Pos(0, -(ro - 2.0 + yb + 8.0) / 2.0, F / 2.0) * Box(
        28.0, yb + 8.0 - ro + 2.0, 28.0) + kol
    return _bilesik(govde, conta, klape, mil, boyun, tabla, kol, tutamak), sade


# ---------------------------------------------------------------- ısıtıcı, karıştırıcı
@lru_cache(maxsize=None)
def rezistans(kw):
    """Vidalı daldırma tip ısıtıcı (rezistans), iç yapısıyla: dişli tapa, altıköşe, üç firkete ısıtıcı boru, klemens
    kapağı ve kablo rakoru. Yerel: eksen X; sızdırmazlık yüzü x = 0; diş ve ısıtıcı borular -x yönünde (sıvının
    içinde), altıköşe ve klemens kapağı +x'te (dışarıda). (ayrıntılı, sade)"""
    r = next(x for x in K.REZISTANS if x["kw"] == kw)
    dc, L, aa = r["dis_cap"], float(r["boy"]), r["aa"]
    rb, rc = K.REZISTANS_BORU / 2.0, 0.33 * dc           # boru yarıçapı, boruların dizildiği çemberin yarıçapı
    dis = Pos(-11.0, 0, 0) * _sil_x(dc / 2.0, 22.0)
    altikose = extrude(Plane.YZ * RegularPolygon(aa / math.sqrt(3.0), 6), 14.0)
    kapak_r = 0.62 * aa
    kapak = Pos(14.0 + 32.0, 0, 0) * _halka_x(kapak_r, kapak_r - 2.0, 64.0)
    kapak_alin = Pos(14.0 + 63.0, 0, 0) * _sil_x(kapak_r, 2.0)
    klemens = Pos(14.0 + 14.0, 0, 0) * _sil_x(kapak_r - 6.0, 22.0)
    rakor = Pos(14.0 + 34.0, 0, -(kapak_r + 9.0)) * Cylinder(9.0, 20.0)
    Rb = rc / 2.0                                        # firkete dönüş yarıçapı (boru ekseni)
    duz = L - Rb - rb
    borular = []
    for t0 in (0.0, 120.0, 240.0):
        for t in (t0, t0 + 60.0):
            y, z = rc * math.cos(math.radians(t)), rc * math.sin(math.radians(t))
            borular.append(Pos(-duz / 2.0, y, z) * _sil_x(rb, duz))
        tm = math.radians(t0 + 30.0)
        ym, zm = rc * math.cos(math.radians(30.0)) * math.cos(tm), rc * math.cos(math.radians(30.0)) * math.sin(tm)
        donus = Rot(t0 + 120.0, 0, 0) * Rot(0, 0, 90.0) * Torus(Rb, rb, major_angle=180.0, align=None)
        borular.append(Pos(-duz, ym, zm) * donus)
    sade = (dis + Pos(7.0, 0, 0) * _sil_x(aa / math.sqrt(3.0), 14.0) + Pos(14.0 + 32.0, 0, 0) * _sil_x(kapak_r, 64.0)
            + Pos(-L / 2.0, 0, 0) * _sil_x(rc + rb + 1.0, L))
    return _bilesik(dis, altikose, kapak, kapak_alin, klemens, rakor, *borular), sade


@lru_cache(maxsize=None)
def manson(dis, r_govde):
    """Silindirik gövdeye kaynaklı dişli manşon (ısıtıcı yuvası). Yerel: eksen X; dış ağzı x = 0'da, gövdenin içine
    doğru -x yönünde uzanır. İç ucu gövdenin iç yüzünden 8 mm içeri taşar."""
    m = K.MANSON[dis]
    ic = next(x["dis_cap"] for x in K.REZISTANS if x["dis"] == dis) if dis in {x["dis"] for x in K.REZISTANS} else m["D"] - 6.0
    return Pos(-m["boy"] / 2.0, 0, 0) * _halka_x(m["D"] / 2.0, ic / 2.0, m["boy"])


@lru_cache(maxsize=None)
def karistirici_kanat(cap, mil, kanat=4, aci=45.0):
    """Eğik kanatlı türbin karıştırıcı: göbek ve göbeğe kaynaklı kanatlar. Yerel: eksen Z, göbek orijinde ortalı.
    (ayrıntılı, sade, göbek boyu, kanat süpürme yüksekliği, kütle kg)"""
    gr = mil / 2.0 + max(10.0, 0.3 * mil)
    gb = max(40.0, 1.5 * mil)
    w, t = cap / 5.0, float(max(4, round(cap / 80.0)))
    boy = cap / 2.0 - gr + 4.0
    gobek = Cylinder(gr, gb) - Cylinder(mil / 2.0, gb + 2)
    kanat_k = Pos(gr - 4.0 + boy / 2.0, 0, 0) * Rot(aci, 0, 0) * Box(boy, w, t)
    kanatlar = [Rot(0, 0, i * 360.0 / kanat) * kanat_k for i in range(kanat)]
    hz = w * math.sin(math.radians(aci)) + t * math.cos(math.radians(aci))
    sade = (Cylinder(cap / 2.0, hz) + Cylinder(gr, gb)) - Cylinder(mil / 2.0, gb + hz + 2)
    kutle = (math.pi * (gr**2 - mil**2 / 4.0) * gb + kanat * boy * w * t) * K.RHO_PASLANMAZ
    return _bilesik(gobek, *kanatlar), sade, gb, hz, kutle


def upn_yatay(ad, boy):
    """X ekseni boyunca UPN: x = 0..boy, gövde sırtı y = 0 düzleminde, flanşlar +y yönünde, z = 0..h."""
    return extrude(Plane.YZ * upn_kesit(ad), boy)
