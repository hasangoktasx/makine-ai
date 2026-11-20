"""Standart makine elemanları: bd_warehouse kitaplığından (Apache 2.0) ölçüye göre kurulan gerçek biçimli parçalar.

Dişli (düz, helis, sonsuz vida, kremayer), zincir dişlisi, kama, segman, o-ring, ISO cıvata, somun ve pul.
Her işlev orijinde duran bir katı döndürür; yerleştirmek için m.ekle(..., yer=Pos(...)) kullanılır.
Aynı ölçü bir kez kurulur (önbellek); kopyalar taşınarak çoğaltılır, böylece model ve dosya şişmez.

Eksen kuralı: dönen parçaların (dişli, zincir dişlisi, o-ring, segman) ekseni Z'dir, alt yüzü z=0'dadır.
"""
from functools import lru_cache

from build123d import Align, Pos

# ISO kaba diş adımları (ISO 261)
ADIM = {"M3": 0.5, "M4": 0.7, "M5": 0.8, "M6": 1.0, "M8": 1.25, "M10": 1.5, "M12": 1.75, "M14": 2.0, "M16": 2.0,
        "M20": 2.5, "M24": 3.0, "M30": 3.5, "M36": 4.0}


def _taban(kati):
    """Katıyı alt yüzü z=0'a, ekseni orijine gelecek biçimde taşır."""
    b = kati.bounding_box()
    return Pos(-(b.min.X + b.max.X) / 2.0, -(b.min.Y + b.max.Y) / 2.0, -b.min.Z) * kati


@lru_cache(maxsize=None)
def duz_disli(modul, dis_sayisi, kalinlik, delik=0.0):
    """Evolvent düz dişli (20° basınç açısı). Bölüm dairesi çapı = modül × diş sayısı."""
    from bd_warehouse.gear import SpurGear
    from build123d import Cylinder
    g = SpurGear(modul, int(dis_sayisi), 20.0, kalinlik, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if delik:
        g = g - Cylinder(delik / 2.0, kalinlik * 3)
    return _taban(g)


@lru_cache(maxsize=None)
def helis_disli(modul, dis_sayisi, kalinlik, helis_acisi=15.0, delik=0.0):
    from bd_warehouse.gear import HelicalGear
    from build123d import Cylinder
    g = HelicalGear(modul, int(dis_sayisi), 20.0, helis_acisi, kalinlik, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if delik:
        g = g - Cylinder(delik / 2.0, kalinlik * 3)
    return _taban(g)


@lru_cache(maxsize=None)
def zincir_dislisi(dis_sayisi, zincir="08B", delik=0.0):
    """Makaralı zincir dişlisi (ISO 606 B serisi). zincir: 06B, 08B, 10B, 12B, 16B."""
    from bd_warehouse.sprocket import Sprocket
    olcu = {"06B": (9.525, 6.35, 5.3), "08B": (12.7, 8.51, 7.2), "10B": (15.875, 10.16, 9.1),
            "12B": (19.05, 12.07, 11.1), "16B": (25.4, 15.88, 16.2)}[zincir]
    s = Sprocket(int(dis_sayisi), chain_pitch=olcu[0], roller_diameter=olcu[1], thickness=olcu[2],
                 bore_diameter=delik or 0.0)
    return _taban(s)


@lru_cache(maxsize=None)
def kama(mil_capi, boy):
    """Paralel kama (DIN 6885 A), mil çapına göre kesit. Uzun kenarı X'te."""
    from bd_warehouse.shaft_key import ShaftKey
    return _taban(ShaftKey(mil_capi, boy))


@lru_cache(maxsize=None)
def segman(olcu, ic=False):
    """Mil (dış) ya da delik (iç) segmanı; olcu mil/delik çapı mm olarak, ör. '20'."""
    from bd_warehouse.retaining_ring import ExternalSnapRing, InternalSnapRing
    return _taban((InternalSnapRing if ic else ExternalSnapRing)(str(olcu)))


@lru_cache(maxsize=None)
def oring(olcu):
    """O-ring (ISO 3601); olcu üç haneli boy kodu, ör. '116'."""
    from bd_warehouse.o_rings import ORing
    return _taban(ORing(olcu))


@lru_cache(maxsize=None)
def civata_iso(olcu, boy):
    """Altıköşe başlı cıvata ISO 4017 (diş çizilmez, gövde sade). Baş +Z'de, gövde z<0'a iner; oturma yüzü z=0."""
    from bd_warehouse.fastener import HexHeadScrew
    s = HexHeadScrew(f"{olcu}-{ADIM[olcu]:g}", boy, "iso4017", simple=True)
    b = s.bounding_box()
    return Pos(-(b.min.X + b.max.X) / 2.0, -(b.min.Y + b.max.Y) / 2.0, 0) * s


@lru_cache(maxsize=None)
def somun(olcu):
    from bd_warehouse.fastener import HexNut
    return _taban(HexNut(f"{olcu}-{ADIM[olcu]:g}", "iso4032", simple=True))


@lru_cache(maxsize=None)
def pul(olcu):
    from bd_warehouse.fastener import PlainWasher
    return _taban(PlainWasher(f"{olcu}", "iso7089"))


ISLEVLER = dict(duz_disli=duz_disli, helis_disli=helis_disli, zincir_dislisi=zincir_dislisi, kama=kama,
                segman=segman, oring=oring, civata_iso=civata_iso, somun=somun, pul=pul)
