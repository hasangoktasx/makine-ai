"""Katalog verileri: standart ve üretici kataloğu ölçüleri.

Her tablonun başında kaynağı ve güven durumu yazar:
  [standart]  yayımlanmış standardın tablo değeri (DIN 1026-1, EN 10219, ISO 606, IEC 60072, DIN 933...)
  [katalog]   üretici kataloğundan; aynı tipte başka üreticide birkaç mm oynayabilir
  [yaklaşık]  doğrulanmamış; atölyenin kendi tedarikçi kataloğu gelince değiştirilecek
Tabloların çoğu internetteki üretici kataloglarıyla karşılaştırıldı (profil: iki çelik üreticisi; zincir ve dişli:
iki zincir üreticisi; yatak: iki rulman üreticisi; redüktör ve motor: birer üretici).
Atölyenin kullandığı gerçek ürünlerin kataloğu geldikçe buradaki tablolar onunla değiştirilir;
geometri (cekirdek/standart.py) ve hesap yalnız bu tablolardan okur.
"""
import math

E_CELIK = 210_000.0   # MPa
RHO_CELIK = 7.85e-6   # kg/mm3
AKMA = 235.0          # MPa (S235)
G = 9.81

# --- U profil, DIN 1026-1 [standart]. tf flanş ortasında (b/2) ölçülür; flanş iç yüzü %8 eğimlidir.
# r1 kök, r2 uç yarıçapı.
UPN_SIRA = ["UPN 80", "UPN 100", "UPN 120", "UPN 140", "UPN 160"]
UPN_EGIM = 0.08
UPN = {
    "UPN 80":  dict(h=80,  b=45, tw=6.0, tf=8.0,  r1=8.0,  r2=4.0, Ix=106e4, Wx=26.5e3, kgm=8.64),
    "UPN 100": dict(h=100, b=50, tw=6.0, tf=8.5,  r1=8.5,  r2=4.5, Ix=206e4, Wx=41.2e3, kgm=10.6),
    "UPN 120": dict(h=120, b=55, tw=7.0, tf=9.0,  r1=9.0,  r2=4.5, Ix=364e4, Wx=60.7e3, kgm=13.4),
    "UPN 140": dict(h=140, b=60, tw=7.0, tf=10.0, r1=10.0, r2=5.0, Ix=605e4, Wx=86.4e3, kgm=16.0),
    "UPN 160": dict(h=160, b=65, tw=7.5, tf=10.5, r1=10.5, r2=5.5, Ix=925e4, Wx=116e3,  kgm=18.8),
}


def upn_duz_govde(ad):
    """Gövdenin düz bölgesi: (başlangıç, bitiş) profil altından mm. Kök yarıçapı ve eğimli flanş dışarıda kalır."""
    u = UPN[ad]
    kok = u["tf"] + UPN_EGIM * (u["b"] / 2.0 - u["tw"]) + u["r1"]
    return kok, u["h"] - kok


# --- Kare kutu profil, EN 10219 soğuk şekillendirilmiş [standart]. Dış köşe yarıçapı t <= 6 için yaklaşık 2t.
KUTU_SIRA = ["60x60x3", "80x80x3", "80x80x4", "100x100x4"]
KUTU = {
    "40x40x2":   dict(a=40,  t=2, kgm=2.31),
    "60x60x3":   dict(a=60,  t=3, kgm=5.19),
    "80x80x3":   dict(a=80,  t=3, kgm=7.07),
    "80x80x4":   dict(a=80,  t=4, kgm=9.22),
    "100x100x4": dict(a=100, t=4, kgm=11.7),
}

# --- Makaralı zincir, ISO 606 B serisi tek sıra [standart]. p adım, d1 makara çapı, b1 iç genişlik,
# d2 pim çapı, h2 plaka yüksekliği, b4 pim boyu, t plaka kalınlığı, kopma asgari kopma yükü (N), bf diş genişliği.
ZINCIR = {
    "08B-1": dict(p=12.7,   d1=8.51,  b1=7.75,  d2=4.45, h2=11.81, b4=17.0, t=1.6,  kopma=17800, kgm=0.69, bf=7.2),
    "10B-1": dict(p=15.875, d1=10.16, b1=9.65,  d2=5.08, h2=14.73, b4=19.6, t=1.7,  kopma=22200, kgm=0.93, bf=9.1),
    "12B-1": dict(p=19.05,  d1=12.07, b1=11.68, d2=5.72, h2=16.13, b4=22.7, t=1.85, kopma=28900, kgm=1.15, bf=11.1),
    "16B-1": dict(p=25.4,   d1=15.88, b1=17.02, d2=8.28, h2=21.08, b4=36.1, t=4.0,  kopma=60000, kgm=2.71, bf=16.2),
}
ZINCIR_EMNIYET = 8.0    # yavaş konveyör zincirinde kopma yüküne göre en az emniyet [katalog: zincir üreticisi önerisi 8; rulo üreticisi 7]
BAKLA_ENCOK = 60        # bir halkada denenen en çok bakla sayısı


def disli(zincir, z):
    """Zincir dişlisi ölçüleri (ISO 606 formülleri): taksimat çapı, diş üstü çapı, diş dibi yuva yarıçapı."""
    c = ZINCIR[zincir]
    dp = c["p"] / math.sin(math.pi / z)
    da = dp + ((1.25 * c["p"] - c["d1"]) + (c["p"] * (1 - 1.6 / z) - c["d1"])) / 2.0    # en büyük ve en küçüğün ortası
    return dict(dp=dp, da=da, ri=0.505 * c["d1"] + 0.069 * c["d1"] ** (1 / 3.0), zincir_dis=dp + c["h2"])


# --- Çift dişlili konveyör rulosu [katalog: zincir tahrikli rulo ailelerinin ortak ölçüleri; dişli seçenekleri yaklaşık].
# d dış çap, et et kalınlığı, mil sabit mil çapı (iç dişli uç, 'civata' ile şaseye bağlanır), rulman ve C0 (N),
# disli: bu boruya takılan çift dişli seçenekleri (zincir, diş sayısı). Diş sayısı çift seçilir ki rulo aralığı
# zincir adımının tam katı olsun.
RULO = [
    dict(ad="Ø50x1.5", d=50, et=1.5, mil=12, civata="M8",  rulman="6001", C0=2360, disli=[("08B-1", 14)]),
    dict(ad="Ø60x2",   d=60, et=2.0, mil=15, civata="M8",  rulman="6002", C0=2850, disli=[("08B-1", 14)]),
    dict(ad="Ø76x3",   d=76, et=3.0, mil=20, civata="M10", rulman="6204", C0=6550, disli=[("10B-1", 14), ("12B-1", 12)]),
    dict(ad="Ø89x3",   d=89, et=3.0, mil=20, civata="M10", rulman="6204", C0=6550,
         disli=[("10B-1", 14), ("12B-1", 14), ("16B-1", 12)]),
]
HIZ = [6, 8, 10, 12, 15, 18, 20, 25, 30]           # m/dk
ORAN = [5, 7.5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100]
MOTOR_DEVIR = 1400.0                               # 4 kutuplu, d/dk

# --- IEC 60072 motor gövdeleri [standart]: H eksen yüksekliği, D mil çapı, E mil boyu, B14 flanş P/M/N.
# Gövde çapı ve toplam boy üreticiye göre değişir; MOTOR tablosundadır.
IEC = {
    "63":   dict(H=63,  D=11, E=23, P=90,  M=75,  N=60),
    "71":   dict(H=71,  D=14, E=30, P=105, M=85,  N=70),
    "80":   dict(H=80,  D=19, E=40, P=120, M=100, N=80),
    "90S":  dict(H=90,  D=24, E=50, P=140, M=115, N=95),
    "90L":  dict(H=90,  D=24, E=50, P=140, M=115, N=95),
    "100L": dict(H=100, D=28, E=60, P=160, M=130, N=110),
    "112M": dict(H=112, D=28, E=60, P=160, M=130, N=110),
}

# --- Sonsuz vidalı, delik milli redüktör, NMRV tipi [katalog: bir üreticinin 2017 baskısı; delik mil çapları
# ikinci bir üreticiyle de doğrulandı]. a eksen aralığı (giriş ekseni çıkış ekseninin a kadar ÜSTÜNDE),
# D delik mil çapı, G çıkış ekseninden motor flanşı yüzüne, H1 karşı gövde yüzüne, L gövde genişliği,
# G1 delik mil boyu, H çıkış ekseninden tabana, R üste. T2 izin verilen çıkış torku (Nm, 1400 d/dk giriş,
# servis katsayısı 1) ve dinamik verim, orana göre. iec takılabilen motor gövdeleri (B14).
REDUKTOR = [
    dict(ad="NMRV 030", a=30, D=14, G=55, H1=40, L=56, G1=63, H=40, R=57, kg=1.2,
         iec=('63', '56'),
         T2={7.5: 19.0, 10.0: 19.0, 15.0: 19.0, 20.0: 18.0, 25.0: 22.0, 30.0: 21.0, 40.0: 19.0, 50.0: 18.0, 60.0: 16.0, 80.0: 13.0},
         verim={7.5: 0.85, 10.0: 0.83, 15.0: 0.78, 20.0: 0.74, 25.0: 0.69, 30.0: 0.66, 40.0: 0.6, 50.0: 0.56, 60.0: 0.52, 80.0: 0.45}),
    dict(ad="NMRV 040", a=40, D=18, G=70, H1=50, L=71, G1=78, H=50, R=71.5, kg=2.3,
         iec=('71', '63', '56'),
         T2={7.5: 42.0, 10.0: 44.0, 15.0: 44.0, 20.0: 43.0, 25.0: 39.0, 30.0: 48.0, 40.0: 45.0, 50.0: 42.0, 60.0: 38.0, 80.0: 33.0, 100.0: 29.0},
         verim={7.5: 0.87, 10.0: 0.85, 15.0: 0.83, 20.0: 0.79, 25.0: 0.76, 30.0: 0.71, 40.0: 0.66, 50.0: 0.63, 60.0: 0.59, 80.0: 0.53, 100.0: 0.48}),
    dict(ad="NMRV 050", a=50, D=25, G=80, H1=60, L=85, G1=92, H=60, R=84, kg=3.5,
         iec=('80', '71', '63'),
         T2={7.5: 77.0, 10.0: 79.0, 15.0: 81.0, 20.0: 78.0, 25.0: 71.0, 30.0: 88.0, 40.0: 82.0, 50.0: 77.0, 60.0: 72.0, 80.0: 65.0, 100.0: 55.0},
         verim={7.5: 0.88, 10.0: 0.87, 15.0: 0.83, 20.0: 0.8, 25.0: 0.77, 30.0: 0.73, 40.0: 0.68, 50.0: 0.64, 60.0: 0.6, 80.0: 0.54, 100.0: 0.5}),
    dict(ad="NMRV 063", a=63, D=25, G=109, H1=72, L=103, G1=112, H=72, R=102, kg=6.2,
         iec=('90S', '90L', '80', '71'),
         T2={7.5: 128.0, 10.0: 135.0, 15.0: 150.0, 20.0: 146.0, 25.0: 134.0, 30.0: 160.0, 40.0: 149.0, 50.0: 143.0, 60.0: 135.0, 80.0: 122.0, 100.0: 118.0},
         verim={7.5: 0.89, 10.0: 0.87, 15.0: 0.84, 20.0: 0.82, 25.0: 0.79, 30.0: 0.75, 40.0: 0.71, 50.0: 0.67, 60.0: 0.63, 80.0: 0.58, 100.0: 0.52}),
    dict(ad="NMRV 075", a=75, D=28, G=126.5, H1=89, L=112, G1=120, H=86, R=123, kg=9,
         iec=('100L', '112M', '90S', '90L', '80', '71'),
         T2={7.5: 185.0, 10.0: 201.0, 15.0: 230.0, 20.0: 236.0, 25.0: 214.0, 30.0: 247.0, 40.0: 245.0, 50.0: 225.0, 60.0: 214.0, 80.0: 195.0, 100.0: 180.0},
         verim={7.5: 0.89, 10.0: 0.88, 15.0: 0.86, 20.0: 0.83, 25.0: 0.81, 30.0: 0.77, 40.0: 0.73, 50.0: 0.7, 60.0: 0.66, 80.0: 0.61, 100.0: 0.56}),
    dict(ad="NMRV 090", a=90, D=35, G=145, H1=103, L=130, G1=140, H=103, R=144, kg=13,
         iec=('100L', '112M', '90S', '90L', '80'),
         T2={7.5: 319.0, 10.0: 341.0, 15.0: 396.0, 20.0: 391.0, 25.0: 374.0, 30.0: 432.0, 40.0: 396.0, 50.0: 374.0, 60.0: 352.0, 80.0: 285.0, 100.0: 270.0},
         verim={7.5: 0.9, 10.0: 0.89, 15.0: 0.87, 20.0: 0.85, 25.0: 0.83, 30.0: 0.79, 40.0: 0.76, 50.0: 0.73, 60.0: 0.7, 80.0: 0.64, 100.0: 0.6}),
    dict(ad="NMRV 110", a=110, D=42, G=168, H1=127.5, L=144, G1=155, H=127.5, R=167.5, kg=21,
         iec=('100L', '112M', '90S', '90L', '80'),
         T2={7.5: 552.0, 10.0: 598.0, 15.0: 656.0, 20.0: 644.0, 25.0: 679.0, 30.0: 725.0, 40.0: 702.0, 50.0: 660.0, 60.0: 616.0, 80.0: 515.0, 100.0: 483.0},
         verim={7.5: 0.9, 10.0: 0.89, 15.0: 0.87, 20.0: 0.86, 25.0: 0.85, 30.0: 0.8, 40.0: 0.79, 50.0: 0.76, 60.0: 0.73, 80.0: 0.68, 100.0: 0.64}),
    dict(ad="NMRV 130", a=130, D=45, G=180, H1=147.5, L=155, G1=170, H=147.5, R=187.5, kg=43.5,
         iec=('100L', '112M', '90S', '90L'),
         T2={7.5: 750.0, 10.0: 820.0, 15.0: 920.0, 20.0: 910.0, 25.0: 930.0, 30.0: 1040.0, 40.0: 1050.0, 50.0: 980.0, 60.0: 900.0, 80.0: 840.0, 100.0: 740.0},
         verim={7.5: 0.91, 10.0: 0.89, 15.0: 0.87, 20.0: 0.87, 25.0: 0.85, 30.0: 0.81, 40.0: 0.79, 50.0: 0.76, 60.0: 0.73, 80.0: 0.69, 100.0: 0.65}),
]

# --- İki cıvatalı flanşlı yatak ünitesi UCFL [katalog]. Anahtar mil çapı. L boy (cıvata ekseni yönü),
# J cıvata aralığı, en flanşın kısa kenarı, kal flanş kalınlığı, der toplam derinlik (mil yönü).
YATAK = {
    20: dict(ad="UCFL 204", L=113, J=90,  en=60,  kal=11, der=33.3, civata="M10", kg=0.50),
    25: dict(ad="UCFL 205", L=130, J=99,  en=68,  kal=13, der=35.8, civata="M12", kg=0.63),
    30: dict(ad="UCFL 206", L=148, J=117, en=80,  kal=13, der=40.2, civata="M12", kg=0.94),
    35: dict(ad="UCFL 207", L=161, J=130, en=90,  kal=15, der=44.4, civata="M12", kg=1.20),
    40: dict(ad="UCFL 208", L=175, J=144, en=100, kal=15, der=51.2, civata="M12", kg=1.60),
    45: dict(ad="UCFL 209", L=188, J=148, en=108, kal=16, der=52.2, civata="M16", kg=1.90),
    50: dict(ad="UCFL 210", L=197, J=157, en=115, kal=16, der=54.6, civata="M16", kg=2.20),
}

# --- Bilyalı rulman ana ölçüleri [standart]: iç çap, dış çap, genişlik
RULMAN = {"6001": (12, 28, 8), "6002": (15, 32, 9), "6204": (20, 47, 14), "6205": (25, 52, 15)}

# --- Altıköşe başlı cıvata DIN 933, somun DIN 934, pul DIN 125 [standart]. s anahtar ağzı, k baş yüksekliği.
CIVATA = {
    "M6":  dict(d=6,  s=10, k=4.0,  pul=12, pul_t=1.6, somun=5.0),
    "M8":  dict(d=8,  s=13, k=5.3,  pul=16, pul_t=1.6, somun=6.5),
    "M10": dict(d=10, s=17, k=6.4,  pul=20, pul_t=2.0, somun=8.0),
    "M12": dict(d=12, s=19, k=7.5,  pul=24, pul_t=2.5, somun=10.0),
    "M16": dict(d=16, s=24, k=10.0, pul=30, pul_t=3.0, somun=13.0),
}

# kW, IEC gövde, gövde çapı AC mm, toplam boy L mm, kütle kg [katalog: alüminyum gövdeli IE2 4 kutuplu seri]
MOTOR = [
    (0.18, "63", 123, 220, 6.0),
    (0.25, "71", 138, 253, 9.0),
    (0.37, "71", 138, 253, 9.0),
    (0.55, "80", 158, 268, 10.0),
    (0.75, "80", 158, 268, 11.0),
    (1.1, "90S", 158, 278, 13.0),
    (1.5, "90L", 158, 303, 15.0),
    (2.2, "100L", 172, 349, 21.0),
    (3.0, "100L", 172, 384, 25.0),
    (4.0, "112M", 192, 399, 31.0),
]


def kutu_atalet(a, t):
    """Kare kutu profil atalet momenti (mm4) ve alanı (mm2)."""
    i = (a**4 - (a - 2 * t) ** 4) / 12.0
    alan = a * a - (a - 2 * t) ** 2
    return i, alan


# ================================================================ proses ekipmanı (tank, boru, flanş, ısıtıcı)
# --- Paslanmaz çelik AISI 304 / EN 1.4301 [standart: EN 10088-2 sac için asgari değerler]
RHO_PASLANMAZ = 7.9e-6     # kg/mm3
E_PASLANMAZ = 200_000.0    # MPa
AKMA_PASLANMAZ = 210.0     # MPa (Rp0.2, soğuk haddelenmiş sac)
SAC_KALINLIK = [2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0]     # stokta bulunan sac kalınlıkları, mm
RHO_SU = 1000.0            # kg/m3
CP_SU = 4186.0             # J/kgK
CP_CELIK = 500.0           # J/kgK (paslanmaz)
RHO_TASYUNU = 100.0e-9     # kg/mm3 (levha taş yünü, 100 kg/m3)

# --- Silindirik tank iç çapları [yaklaşık: atölyelerin yaygın kullandığı sıra; sac boyuna göre değişir]
TANK_CAP = [500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1800, 2000, 2200, 2400]

# --- Boru dış çapları, EN ISO 1127 / EN 10255 [standart]; et kalınlığı paslanmaz dikişli boruda yaygın değer [katalog].
BORU = {
    15: dict(d=21.3, et=2.0), 20: dict(d=26.9, et=2.0), 25: dict(d=33.7, et=2.0), 32: dict(d=42.4, et=2.0),
    40: dict(d=48.3, et=2.0), 50: dict(d=60.3, et=2.0), 65: dict(d=76.1, et=2.0), 80: dict(d=88.9, et=2.0),
    100: dict(d=114.3, et=2.0),
}

# --- Düz kaynak flanşı EN 1092-1 tip 01, PN16 [standart; internetteki bir üretici tablosuyla karşılaştırıldı].
# D dış çap, K cıvata dairesi, delik cıvata deliği çapı, adet cıvata sayısı, b kalınlık, kg kütle.
# DN65'te standart 8 deliğe de izin verir; burada 4 delikli olan alındı.
FLANS_PN16 = {
    15: dict(D=95, K=65, delik=14, adet=4, civata="M12", b=14, kg=0.67),
    20: dict(D=105, K=75, delik=14, adet=4, civata="M12", b=16, kg=0.93),
    25: dict(D=115, K=85, delik=14, adet=4, civata="M12", b=16, kg=1.11),
    32: dict(D=140, K=100, delik=18, adet=4, civata="M16", b=18, kg=1.82),
    40: dict(D=150, K=110, delik=18, adet=4, civata="M16", b=18, kg=2.08),
    50: dict(D=165, K=125, delik=18, adet=4, civata="M16", b=20, kg=2.72),
    65: dict(D=185, K=145, delik=18, adet=4, civata="M16", b=20, kg=3.31),
    80: dict(D=200, K=160, delik=18, adet=8, civata="M16", b=20, kg=3.59),
    100: dict(D=220, K=180, delik=18, adet=8, civata="M16", b=22, kg=4.38),
}

# --- Flanş arası (wafer) kelebek vana, kollu [yaklaşık]. F yüz yüze boy (EN 558 seri 20), govde gövde halkasının
# dış çapı (cıvataların içinde kalır), boyun mil boynunun flanş ekseninden kol eksenine uzaklığı, kol kol boyu.
KELEBEK_VANA = {
    40: dict(F=33, govde=88, boyun=115, kol=200, kg=1.9), 50: dict(F=43, govde=100, boyun=125, kol=200, kg=2.4),
    65: dict(F=46, govde=120, boyun=135, kol=200, kg=2.9), 80: dict(F=46, govde=135, boyun=140, kol=200, kg=3.3),
    100: dict(F=52, govde=155, boyun=155, kol=270, kg=4.6),
}

# --- Vidalı daldırma tip ısıtıcı (rezistans), 3 firkete, paslanmaz boru Ø8.5, 400 V üç faz [yaklaşık: üreticilerin
# yaygın ölçüleri; sipariş edilen ürünün kataloğuyla doğrulanmalı]. kw güç, dis bağlantı dişi, dis_cap dişin dış
# çapı (ISO 228-1 G dişi [standart]), boy daldırma boyu, aa altıköşe anahtar ağzı, kg kütle.
REZISTANS = [
    dict(kw=2.0, dis='G 1 1/2"', dis_cap=47.8, boy=200, aa=55, kg=0.9),
    dict(kw=3.0, dis='G 1 1/2"', dis_cap=47.8, boy=300, aa=55, kg=1.1),
    dict(kw=4.5, dis='G 1 1/2"', dis_cap=47.8, boy=400, aa=55, kg=1.3),
    dict(kw=6.0, dis='G 1 1/2"', dis_cap=47.8, boy=500, aa=55, kg=1.5),
    dict(kw=7.5, dis='G 2"', dis_cap=59.6, boy=650, aa=70, kg=2.1),
    dict(kw=9.0, dis='G 2"', dis_cap=59.6, boy=750, aa=70, kg=2.3),
    dict(kw=12.0, dis='G 2"', dis_cap=59.6, boy=1000, aa=70, kg=2.9),
]
REZISTANS_BORU = 8.5       # ısıtıcı borusunun dış çapı, mm
REZISTANS_SOGUK = 50.0     # dişten sonraki ısıtmayan (soğuk) boy, mm
REZISTANS_YUK_SU = 9.0     # suda izin verilen yüzey yükü, W/cm2 [katalog: üretici önerisi 8–10]
# Kaynaklı manşon (ısıtıcı yuvası): dış çap, boy [yaklaşık]
MANSON = {'G 1 1/2"': dict(D=60.0, boy=40.0), 'G 2"': dict(D=75.0, boy=45.0), 'G 1/2"': dict(D=27.0, boy=30.0)}

# --- Karıştırıcı [yaklaşık: 45° eğik dört kanatlı türbin için literatürde verilen güç sayısı, türbülanslı akış]
KANAT_GUC_SAYISI = 1.27
YATAK_SIRA = [20, 25, 30, 35, 40, 45, 50]


def boru_atalet(d, t):
    i = math.pi * (d**4 - (d - 2 * t) ** 4) / 64.0
    return i, math.pi * (d**2 - (d - 2 * t) ** 2) / 4.0
