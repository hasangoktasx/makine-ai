"""Katalog verileri.

UPN kesit değerleri (h, b, tw, tf, Ix, Wx, kg/m) standart tablo değerleridir.
Rulman statik yük sayıları (C0) genel katalog değerleridir.
Motor/redüktör ölçüleri ve kütleleri YAKLAŞIK örnek değerlerdir; gerçek
tedarikçi kataloğu geldiğinde bu dosya onunla değiştirilecek.
"""

E_CELIK = 210_000.0   # MPa
RHO_CELIK = 7.85e-6   # kg/mm3
AKMA = 235.0          # MPa (S235)
G = 9.81

UPN_SIRA = ["UPN 80", "UPN 100", "UPN 120", "UPN 140", "UPN 160"]
UPN = {
    "UPN 80":  dict(h=80,  b=45, tw=6.0, tf=8.0,  Ix=106e4, Wx=26.5e3, kgm=8.64),
    "UPN 100": dict(h=100, b=50, tw=6.0, tf=8.5,  Ix=206e4, Wx=41.2e3, kgm=10.6),
    "UPN 120": dict(h=120, b=55, tw=7.0, tf=9.0,  Ix=364e4, Wx=60.7e3, kgm=13.4),
    "UPN 140": dict(h=140, b=60, tw=7.0, tf=10.0, Ix=605e4, Wx=86.4e3, kgm=16.0),
    "UPN 160": dict(h=160, b=65, tw=7.5, tf=10.5, Ix=925e4, Wx=116e3,  kgm=18.8),
}

KUTU_SIRA = ["60x60x3", "80x80x3", "80x80x4", "100x100x4"]
KUTU = {
    "40x40x2":   dict(a=40,  t=2),
    "60x60x3":   dict(a=60,  t=3),
    "80x80x3":   dict(a=80,  t=3),
    "80x80x4":   dict(a=80,  t=4),
    "100x100x4": dict(a=100, t=4),
}

# Taşıyıcı rulolar: d dış çap, et et kalınlığı, mil çapı, rulman ve C0 (N)
RULO = [
    dict(ad="Ø50x1.5", d=50, et=1.5, mil=12, rulman="6001", C0=2360),
    dict(ad="Ø60x2",   d=60, et=2.0, mil=15, rulman="6002", C0=2850),
    dict(ad="Ø76x3",   d=76, et=3.0, mil=20, rulman="6204", C0=6550),
    dict(ad="Ø89x3",   d=89, et=3.0, mil=20, rulman="6204", C0=6550),
]

ADIM = [50, 62.5, 75, 100, 125, 150, 200]          # rulo eksen aralığı, mm
HIZ = [6, 8, 10, 12, 15, 18, 20, 25, 30]           # m/dk
ORAN = [5, 7.5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100]
MOTOR_DEVIR = 1400.0                               # 4 kutuplu, d/dk
TAHRIK_MILI = [12, 15, 20, 25, 30, 35, 40, 45, 50]  # standart mil çapları, mm

# kW, IEC gövde, gövde çapı mm, boy mm, kütle kg (yaklaşık)
MOTOR = [
    (0.18, "63",   123, 215, 4.5),
    (0.25, "71",   140, 245, 6.0),
    (0.37, "71",   140, 245, 7.0),
    (0.55, "80",   158, 275, 10.0),
    (0.75, "80",   158, 275, 11.0),
    (1.1,  "90S",  178, 305, 14.0),
    (1.5,  "90L",  178, 330, 17.0),
    (2.2,  "100L", 198, 370, 23.0),
    (3.0,  "100L", 198, 370, 26.0),
    (4.0,  "112M", 222, 390, 33.0),
]


def kutu_atalet(a, t):
    """Kare kutu profil atalet momenti (mm4) ve alanı (mm2)."""
    i = (a**4 - (a - 2 * t) ** 4) / 12.0
    alan = a * a - (a - 2 * t) ** 2
    return i, alan
