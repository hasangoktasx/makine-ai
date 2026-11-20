"""Genel makine kurucu: yeni bir makineyi kısa bir betikle kurmak için.

Bir ürün ailesi (paketler/) ya da serbest bir tarif, parçaları tek tek Parca nesnesi olarak yazmak yerine
buradaki Makine nesnesine ekler:

    m = Makine("Çelik masa")
    with m.grup("Şase"):
        ayak = m.ekle("AYAK_1", kutu_profil("60x60x3", 700), "Kutu profil 60x60x3 ayak", tur="profil", boy=700)
        m.ekle("TABLA", plaka(1200, 800, 8), "Tabla sacı 1200x800x8", yer=ustune(ayak))
    m.civata_cemberi("FLANS_CIVATA", "M16", 70, merkez=(0, 0, 500), yaricap=62.5, adet=4, somunlu=True, kavrama=40)
    girisim, askida, ist = m.denetle()

Makine yalnız parçaları ve alt montaj adlarını tutar; geometriyi build123d ve cekirdek/standart.py kurar.
Denetim (çakışma, zemine bağlanma) ve çıktılar paketlerle aynı yoldan geçer.
"""
import contextlib
import math

from build123d import Box, Circle, Cylinder, Pos, Rectangle, Rot, extrude

from . import katalog as K
from . import standart as S
from .denetim import geometri_denetimi
from .parca import Parca

RENK = dict(
    paslanmaz=(0.80, 0.82, 0.84), sase=(0.20, 0.33, 0.52), ayak=(0.25, 0.27, 0.30), sac=(0.55, 0.57, 0.60),
    civata=(0.70, 0.72, 0.74), motor=(0.10, 0.45, 0.70), reduktor=(0.35, 0.37, 0.40), yatak=(0.16, 0.42, 0.30),
    izolasyon=(0.85, 0.78, 0.45), kaplama=(0.74, 0.76, 0.78), isitici=(0.72, 0.45, 0.20), vana=(0.20, 0.35, 0.60),
    kaucuk=(0.10, 0.10, 0.10), muhafaza=(0.86, 0.66, 0.12),
)


# ---------------------------------------------------------------- temel katılar
def plaka(en, boy, kal, delikler=()):
    """Orijinde ortalı düz sac: en X'te, boy Y'de, kalınlık Z'de. delikler: (x, y, çap)."""
    return S.duz_sac(en, boy, kal, tuple(delikler))


def disk(cap, kal, delik=0.0, delikler=()):
    """Orijinde ortalı yuvarlak sac (Z ekseni). delik: merkez deliği çapı; delikler: (x, y, çap)."""
    kesit = Circle(cap / 2.0)
    if delik:
        kesit -= Circle(delik / 2.0)
    if delikler:
        kesit -= [Pos(x, y) * Circle(c / 2.0) for x, y, c in delikler]
    return extrude(kesit, kal / 2.0, both=True)


def silindir(cap, boy, eksen="z"):
    """Orijinde ortalı dolu silindir (mil, pim, burç)."""
    return Cylinder(cap / 2.0, boy, rotation={"z": (0, 0, 0), "y": (90, 0, 0), "x": (0, 90, 0)}[eksen])


def boru(dis_cap, et, boy, eksen="z"):
    """Orijinde ortalı boru."""
    return silindir(dis_cap, boy, eksen) - silindir(dis_cap - 2 * et, boy + 2, eksen)


def kutu(en, boy, yuk):
    """Orijinde ortalı dolu dikdörtgen prizma."""
    return Box(en, boy, yuk)


def kutu_profil(ad, boy, eksen="z"):
    """Kare kutu profil (EN 10219). eksen 'z': tabanı z=0'da dik; 'x' / 'y': orijinde ortalı yatay."""
    return S.kutu_dik(ad, boy) if eksen == "z" else S.kutu_yatay(ad, boy, eksen)


def upn(ad, boy):
    """X boyunca UPN: x = 0..boy, sırtı y=0'da, flanşlar +y'de, z = 0..h."""
    return S.upn_yatay(ad, boy)


def lama(en, kal, boy, eksen="x"):
    """Orijinde ortalı lama (dolu dikdörtgen kesit): kesiti en × kal, boyu 'eksen' yönünde."""
    return {"x": Box(boy, en, kal), "y": Box(en, boy, kal), "z": Box(en, kal, boy)}[eksen]


def dairesel(sekil, adet, yaricap=0.0, bas_aci=0.0, yuze_don=True):
    """Bir katıyı Z ekseni çevresinde eşit aralıkla çoğaltır: [(açı, katı)]. yaricap > 0 ise katı önce +X'e taşınır.
    yuze_don=False ise kopyalar dönmez, yalnız yer değiştirir."""
    cikti = []
    for i in range(adet):
        a = bas_aci + i * 360.0 / adet
        if yuze_don:
            cikti.append((a, Rot(0, 0, a) * Pos(yaricap, 0, 0) * sekil))
        else:
            r = math.radians(a)
            cikti.append((a, Pos(yaricap * math.cos(r), yaricap * math.sin(r), 0) * sekil))
    return cikti


def zarf(sekil):
    """(xmin, ymin, zmin, xmax, ymax, zmax)"""
    b = sekil.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)


def ustune(alt, x=None, y=None, pay=0.0):
    """Bir parçanın (ya da katının) üst yüzüne oturtan konum: Pos. x, y verilmezse alt parçanın ortası.
    Üste konacak katının tabanı kendi z=0'ında olmalıdır (ortalı katı için pay = kalınlık/2 verin)."""
    k = zarf(alt.sekil if isinstance(alt, Parca) else alt)
    return Pos((k[0] + k[3]) / 2.0 if x is None else x, (k[1] + k[4]) / 2.0 if y is None else y, k[5] + pay)


# ---------------------------------------------------------------- makine
class Makine:
    """Parçaları, alt montajlarını ve bağlantı elemanlarını toplayan kurucu."""

    def __init__(self, ad):
        self.ad = ad
        self.parcalar = []
        self._grup = ""
        self._adlar = set()

    @contextlib.contextmanager
    def grup(self, ad):
        """with m.grup("Tahrik grubu"): ... bloğunda eklenen parçalar bu alt montaja yazılır."""
        onceki, self._grup = self._grup, ad
        try:
            yield self
        finally:
            self._grup = onceki

    def ekle(self, ad, sekil, tanim, tur="sac", *, yer=None, kutle=None, renk=None, yuzey="boyali", sade=None,
             boy=None, lazer=True, donanim=False, olcu=None, fiyat=None, grup=None, malzeme=None, kaynak=""):
        """Parça ekler ve Parca nesnesini döndürür. 'yer' (Pos/Rot bileşimi) verilirse şekil ve sade biçim oraya
        taşınır. tur: profil | sac | satinalma. kutle verilmezse hacim × malzeme yoğunluğu (verilmezse çelik)."""
        if ad in self._adlar:
            raise ValueError(f"'{ad}' adlı parça zaten var; parça adları tekil olmalı")
        self._adlar.add(ad)
        if yer is not None:
            sekil = yer * sekil
            sade = yer * sade if sade is not None else None
            olcu = yer * olcu if olcu is not None else None
        if kutle is None and malzeme:          # beton, alüminyum, ahşap...: hacim × kendi yoğunluğu
            from .yapisal import MALZEME
            kutle = sekil.volume * MALZEME[malzeme]["rho"]
            if malzeme == "beton" and renk is None:
                renk, yuzey = (0.72, 0.71, 0.68), "plastik"
        p = Parca(ad, sekil, tur, tanim, kutle=kutle, renk=renk or RENK["sac"], boy=boy, fiyat=fiyat, sade=sade,
                  donanim=donanim, lazer=lazer, olcu=olcu, grup=grup or self._grup or "Diğer", yuzey=yuzey, kaynak=kaynak)
        self.parcalar.append(p)
        return p

    def civata(self, ad, olcu, boy, yer, *, somunlu=False, kavrama=0.0, ne_icin=""):
        """Altıköşe başlı cıvata (pullu). 'yer': oturma yüzeyinin konumu; baş +z'de, gövde -z'ye iner
        (başka yön için yer içinde Rot kullanın). somunlu ise 'kavrama' kalınlığının arkasına pul ve somun gelir."""
        c = K.CIVATA[olcu]
        hacim = (math.pi / 4 * c["d"] ** 2 * (boy + 1.2 * c["k"]) + math.pi / 4 * c["pul"] ** 2 * c["pul_t"] * 0.6)
        tanim = (f"Cıvata {olcu}x{boy:g} DIN 933, " + ("somun ve pullu" if somunlu else "pullu")
                 + (f" ({ne_icin})" if ne_icin else ""))
        return self.ekle(ad, S.civata(olcu, float(boy), somunlu, float(kavrama)), tanim, "satinalma", yer=yer,
                         kutle=hacim * (1.6 if somunlu else 1.0) * K.RHO_CELIK, renk=RENK["civata"],
                         yuzey="galvaniz", donanim=True, fiyat=f"civata:{olcu}")

    def civata_cemberi(self, ad, olcu, boy, merkez, yaricap, adet=None, *, acilar=None, bas_asagi=False,
                       somunlu=False, kavrama=0.0, ne_icin=""):
        """Z eksenli bir cıvata dairesi. merkez: (x, y, z) oturma yüzeyinin kotu. acilar verilmezse eşit aralık.
        bas_asagi=True ise başlar aşağıda (cıvata alttan takılır)."""
        acilar = acilar if acilar is not None else [i * 360.0 / adet for i in range(adet)]
        cikti = []
        for i, a in enumerate(acilar, start=1):
            r = math.radians(a)
            yer = Pos(merkez[0] + yaricap * math.cos(r), merkez[1] + yaricap * math.sin(r), merkez[2])
            if bas_asagi:
                yer = yer * Rot(180, 0, 0)
            cikti.append(self.civata(f"{ad}_{i}", olcu, boy, yer, somunlu=somunlu, kavrama=kavrama, ne_icin=ne_icin))
        return cikti

    def tasi(self, yer):
        """Bütün makineyi taşır (ör. çizim kökenine oturtmak için). Katı harekettir; paylaşılan kopyalar bozulmaz."""
        for p in self.parcalar:
            p.sekil = yer * p.sekil
            if p.sade is not None:
                p.sade = yer * p.sade
            if p.olcu is not None:
                p.olcu = yer * p.olcu

    def bul(self, ad):
        return next(p for p in self.parcalar if p.ad == ad)

    def toplam_kg(self):
        return sum(p.agirlik() for p in self.parcalar)

    def denetle(self):
        """Paketten bağımsız geometri denetimi: (çakışmalar, zemine bağlanmayan parçalar, istatistik)."""
        return geometri_denetimi(self.parcalar)


# ================================================================ ilişkiyle kurma ve kendiliğinden düzeltme
# Dil modeli milimetre aritmetiğinde zayıftır: rafı ayağın içinden geçirir, parçayı 2 mm havada bırakır. Gerçek
# CAD programında da koordinat girilmez; "şunun üstünde", "şu ikisinin arasında" denir. Aşağıdakiler bunu sağlar.

def _kutusu(x):
    return zarf(x.kaba() if isinstance(x, Parca) else x)


def _ekle_ilk(m):
    """Makine'ye ilişkili kurma yöntemleri eklenir (sınıf gövdesi kısa kalsın diye ayrı tanımlandı)."""

    def kose_ayaklari(self, on_ek, profil, boy_x, en_y, yukseklik, tanim="ayak", taban_plakasi=False):
        """Dört köşede dik kutu profil ayak: dış ölçü boy_x × en_y, boyu 'yukseklik'. [AYAK_1..4]
        taban_plakasi=True: her ayağın altında 10 mm taban plakası ve 4 ankraj dübeli (zemine sabit, ankrajlı ayak)."""
        a = K.KUTU[profil]["a"]
        tp = 10.0 if taban_plakasi else 0.0
        cikti = []
        for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), start=1):
            x, y = sx * (boy_x - a) / 2.0, sy * (en_y - a) / 2.0
            if taban_plakasi:
                kenar, d = a + 100.0, (a + 100.0) / 2.0 - 25.0
                self.ekle(f"{on_ek}_TABAN_{i}", plaka(kenar, kenar, tp, [(qx * d, qy * d, 14.0) for qx in (-1, 1) for qy in (-1, 1)]),
                          f"Ayak taban plakası {kenar:.0f}x{kenar:.0f}x{tp:.0f}, 4xØ14", yer=Pos(x, y, tp / 2.0), renk=RENK["sac"],
                          kaynak=f"{on_ek}_{i}")
                for j, (qx, qy) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)], start=1):
                    self.ekle(f"{on_ek}_DUBEL_{i}_{j}", silindir(12.0, 30.0), "Ankraj dübeli M12x100 (beton içi boyu ayrıca)",
                              "satinalma", yer=Pos(x + qx * d, y + qy * d, tp + 15.0), renk=RENK["civata"], yuzey="galvaniz",
                              donanim=True, kutle=0.08)
            cikti.append(self.ekle(f"{on_ek}_{i}", kutu_profil(profil, yukseklik - tp), f"Kutu profil {profil} {tanim}",
                                   "profil", yer=Pos(x, y, tp), boy=yukseklik - tp,
                                   kutle=K.KUTU[profil]["kgm"] * (yukseklik - tp) / 1000.0, renk=RENK["sase"]))
        return cikti

    def arasina(self, ad, profil, a, b, kot, tanim="bağlantı"):
        """İki dik parçanın (ayak) karşılıklı yüzleri arasına yatay kutu profil koyar; boyu boşluktan hesaplanır.
        'kot': profilin ALT yüzünün yüksekliği. Boşluk X ya da Y yönünde olabilir."""
        ka, kb = _kutusu(a), _kutusu(b)
        p = K.KUTU[profil]["a"]
        dx = max(kb[0] - ka[3], ka[0] - kb[3])
        dy = max(kb[1] - ka[4], ka[1] - kb[4])
        if dx >= dy:
            boy = dx
            x = (max(ka[3], kb[3]) + min(ka[0], kb[0])) / 2.0 if False else (min(ka[3], kb[3]) + max(ka[0], kb[0])) / 2.0
            y = ((ka[1] + ka[4]) / 2.0 + (kb[1] + kb[4]) / 2.0) / 2.0
            eksen = "x"
        else:
            boy = dy
            y = (min(ka[4], kb[4]) + max(ka[1], kb[1])) / 2.0
            x = ((ka[0] + ka[3]) / 2.0 + (kb[0] + kb[3]) / 2.0) / 2.0
            eksen = "y"
        if boy <= 0:
            raise ValueError(f"{ad}: {a.ad if isinstance(a, Parca) else 'a'} ile {b.ad if isinstance(b, Parca) else 'b'} arasında boşluk yok")
        return self.ekle(ad, kutu_profil(profil, boy, eksen), f"Kutu profil {profil} {tanim}, L={boy:.0f}", "profil",
                         yer=Pos(x, y, kot + p / 2.0), boy=round(boy, 1),
                         kutle=K.KUTU[profil]["kgm"] * boy / 1000.0, renk=RENK["sase"])

    def cevre_kusagi(self, on_ek, profil, ayaklar, kot, tanim="kuşak"):
        """Ayakları sırayla (1-2, 2-3, 3-4, 4-1) birbirine bağlayan yatay kuşak. kot: kuşağın alt yüzü."""
        return [self.arasina(f"{on_ek}_{i + 1}", profil, ayaklar[i], ayaklar[(i + 1) % len(ayaklar)], kot, tanim)
                for i in range(len(ayaklar))]

    def ustune_koy(self, ad, kati, alttakiler, tanim, tur="sac", x=None, y=None, **kw):
        """Katıyı verilen parça(lar)ın en üst yüzüne oturtur; x, y verilmezse onların ortasına."""
        alttakiler = alttakiler if isinstance(alttakiler, (list, tuple)) else [alttakiler]
        k = [_kutusu(p) for p in alttakiler]
        x0, y0, x1, y1, z1 = min(c[0] for c in k), min(c[1] for c in k), max(c[3] for c in k), max(c[4] for c in k), max(c[5] for c in k)
        kz = zarf(kati)
        yer = Pos((x0 + x1) / 2.0 if x is None else x, (y0 + y1) / 2.0 if y is None else y, z1 - kz[2])
        return self.ekle(ad, kati, tanim, tur, yer=yer, **kw)

    def raf(self, ad, kalinlik, ayaklar, kot, tanim=None, kusak=None):
        """Ayakların arasına raf: istenirse (kusak=profil) önce kuşak kurulur, sac kuşağın üstüne oturur.
        Sac ayakların iç yüzleri arasına sığacak ölçüde kesilir. kot: rafın ÜST yüzü."""
        k = [_kutusu(p) for p in ayaklar]
        ix0 = max(c[3] for c in k if c[0] < sum(cc[0] for cc in k) / len(k))
        ix1 = min(c[0] for c in k if c[0] >= sum(cc[0] for cc in k) / len(k))
        iy0 = max(c[4] for c in k if c[1] < sum(cc[1] for cc in k) / len(k))
        iy1 = min(c[1] for c in k if c[1] >= sum(cc[1] for cc in k) / len(k))
        dis = [min(c[0] for c in k), min(c[1] for c in k), max(c[3] for c in k), max(c[4] for c in k)]
        if kusak:
            h = K.KUTU[kusak]["a"]
            self.cevre_kusagi(f"{ad}_KUSAK", kusak, ayaklar, kot - kalinlik - h, "raf kuşağı")
            en, boy = dis[2] - dis[0], dis[3] - dis[1]
            kati = plaka(en, boy, kalinlik)
            for c in k:      # ayakların geçtiği köşeler kertilir
                kati = kati - Pos((c[0] + c[3]) / 2.0 - (dis[0] + dis[2]) / 2.0, (c[1] + c[4]) / 2.0 - (dis[1] + dis[3]) / 2.0, 0) * Box(c[3] - c[0], c[4] - c[1], kalinlik * 3)
            yer = Pos((dis[0] + dis[2]) / 2.0, (dis[1] + dis[3]) / 2.0, kot - kalinlik / 2.0)
            return self.ekle(ad, kati, tanim or f"Raf sacı {en:.0f}x{boy:.0f}x{kalinlik:g}, köşeleri kertikli", "sac", yer=yer)
        en, boy = ix1 - ix0, iy1 - iy0
        yer = Pos((ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0, kot - kalinlik / 2.0)
        return self.ekle(ad, plaka(en, boy, kalinlik), tanim or f"Raf sacı {en:.0f}x{boy:.0f}x{kalinlik:g}", "sac", yer=yer)

    def duzelt(self, azami_tur=8):
        """Denetimin bulduğu küçük kaçıklıkları atölyede yapılacağı gibi düzeltir; yapılanların listesini döndürür.
          - Sac, profilin geçtiği yere giriyorsa (ortak hacim sacın %15'inden azsa) sac kertilir.
          - Bir parça ötekine 15 mm'den az gömülmüşse üstteki yukarı alınır.
          - Havada kalan parça, 25 mm içinde altında bir parça varsa ona indirilir; yanında 10 mm içinde varsa ona yanaştırılır."""
        notlar = []
        bul = {p.ad: p for p in self.parcalar}

        def tasi(p, v):
            p.sekil = Pos(*v) * p.sekil
            if p.sade is not None:
                p.sade = Pos(*v) * p.sade
            if p.olcu is not None:
                p.olcu = Pos(*v) * p.olcu

        for _tur in range(azami_tur):
            girisim, askida, _ = self.denetle()
            if not girisim and not askida:
                break
            degisti = False
            for g in girisim:
                a, b = bul[g["a"]], bul[g["b"]]
                for sac, diger in ((a, b), (b, a)):
                    ks, kd = _kutusu(sac), _kutusu(diger)
                    icinden = kd[2] < ks[2] - 15 and kd[5] > ks[5] + 15        # diğer parça sacın içinden açıkça geçiyor
                    if sac.tur == "sac" and diger.tur != "sac" and icinden and g["hacim_mm3"] < 0.15 * sac.kaba().volume:
                        sac.sekil = sac.sekil - diger.kaba()
                        if sac.sade is not None:
                            sac.sade = sac.sade - diger.kaba()
                        notlar.append(f"{sac.ad}: {diger.ad} geçen yerden kertildi")
                        degisti = True
                        break
                else:
                    ka, kb = _kutusu(a), _kutusu(b)
                    ust, alt = (a, b) if ka[2] + ka[5] >= kb[2] + kb[5] else (b, a)     # ortası yüksekte olan üsttedir
                    ku, kl = _kutusu(ust), _kutusu(alt)
                    dz = kl[5] - ku[2]
                    if 0 < dz <= 15:
                        tasi(ust, (0, 0, dz))
                        notlar.append(f"{ust.ad}: {alt.ad} içine {dz:.1f} mm gömülüydü, yukarı alındı")
                        degisti = True
            for ad in sorted(askida, key=lambda n: _kutusu(bul[n])[2]):
                p = bul[ad]
                kp = _kutusu(p)
                en_iyi = None
                for q in self.parcalar:
                    if q is p:
                        continue
                    kq = _kutusu(q)
                    ust_ust = kq[0] < kp[3] and kp[0] < kq[3] and kq[1] < kp[4] and kp[1] < kq[4]
                    if ust_ust and 0 < kp[2] - kq[5] <= 25 and (en_iyi is None or kp[2] - kq[5] < en_iyi[0]):
                        en_iyi = (kp[2] - kq[5], (0, 0, -(kp[2] - kq[5])), q.ad)
                    z_ortak = kq[2] < kp[5] and kp[2] < kq[5]
                    if z_ortak:
                        for eksen, (a0, a1, b0, b1) in ((0, (kp[0], kp[3], kq[0], kq[3])), (1, (kp[1], kp[4], kq[1], kq[4]))):
                            diger = 1 - eksen
                            yan_ortak = kq[diger] < kp[diger + 3] and kp[diger] < kq[diger + 3]
                            if not yan_ortak:
                                continue
                            bosluk = b0 - a1 if b0 >= a1 else a0 - b1 if a0 >= b1 else None
                            if bosluk is not None and 0 < bosluk <= 10 and (en_iyi is None or bosluk < en_iyi[0]):
                                v = [0, 0, 0]
                                v[eksen] = bosluk if b0 >= a1 else -bosluk
                                en_iyi = (bosluk, tuple(v), q.ad)
                if en_iyi:
                    tasi(p, en_iyi[1])
                    notlar.append(f"{p.ad}: {en_iyi[0]:.1f} mm havadaydı, {en_iyi[2]} üstüne/yanına oturtuldu")
                    degisti = True
            if not degisti:
                break
        return notlar

    for f in (kose_ayaklari, arasina, cevre_kusagi, ustune_koy, raf, duzelt):
        setattr(m, f.__name__, f)


_ekle_ilk(Makine)


# ================================================================ yapı ilişkileri: kolon, kiriş, aşık, kaplama
# Kesit "hesapla" ise yapisal.py yükten seçer; seçim ve kullanım oranı m.hesaplar listesine yazılır.

def _ekle_yapi(m):
    from . import yapisal as YS

    def _hesap_yaz(self, eleman, kesit, sonuc, aciklama):
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        self.hesaplar.append(dict(eleman=eleman, kesit=kesit, gecti=bool(sonuc.get("gecti")),
                                  kullanim=sonuc.get("kullanim"), aciklama=aciklama))

    def _profil(self, ad, kesit_ad, boy, eksen, yer, tanim, malzeme="S235"):
        o = YS.ozellik(kesit_ad)
        return self.ekle(ad, YS.kati(kesit_ad, boy, eksen), f"{tanim} {kesit_ad}, L={boy:.0f}", "profil", yer=yer,
                         boy=round(boy, 1), kutle=o["kgm"] * boy / 1000.0, renk=RENK["sase"])

    def aks(self, xler, yler):
        """Kolon aks noktaları (x, y) listesi: her x için her y."""
        return [(x, y) for y in yler for x in xler]

    def kolonlar(self, on_ek, noktalar, yukseklik, kesit="hesapla", aile="HEA", cati=None, taban_plakasi=True, il=None,
                 zemin_basinci=150.0, ankraj="M20", ankraj_adet=4, taban=None):
        """Aks noktalarına dik kolon. yukseklik: kolon üst kotu (zeminden). cati=(boy, en) mm verilirse kesit
        çatı yükü ve rüzgârdan (il verilirse depremden) seçilir (konsol, burkulma boyu 2H). ankraj ('M20'), ankraj_adet
        (4/6/8) ve taban=(B, L, t) mm kullanıcı kararıyla verilebilir; verilmezse hesaplanır."""
        n = len(noktalar)
        tp = 20.0 if taban_plakasi else 0.0
        tbk = 15.0                                  # başlık plakası: kiriş buna cıvatalanır
        H = yukseklik - tp - tbk
        from . import baglanti_hesap as BH
        alan = (cati[0] * cati[1]) if cati else 25e6
        N = YS.cati_yuku() * 1e-3 * alan / n
        F = YS.RUZGAR_KN_M2 * 1e-3 * (max(cati) if cati else 5000) * 1000.0 / n   # 1 m'lik alın sacına rüzgâr
        yatay_neden = "rüzgâr"
        if il:                                                    # TBDY 2018 eşdeğer deprem yükü (çatı + çelik ağırlığı)
            W = (YS.KAPLAMA_KN_M2 + 0.35) * 1e-3 * alan          # N; 0,35 kN/m² çelik ağırlığı kabulü [yaklaşık]
            d_ = BH.deprem_yuku(W, yukseklik, sistem="C16", il=il)
            if d_.get("yatay_kuvvet"):
                Fd = d_["yatay_kuvvet"] / n
                if Fd > F:
                    F, yatay_neden = Fd, f"deprem ({il}, TBDY 2018)"
                _hesap_yaz(self, f"{on_ek} (deprem)", f"{d_['yatay_kuvvet'] / 1e3:.1f} kN", dict(gecti=True, kullanim=None),
                           d_["aciklama"][:220])
        if kesit == "hesapla":
            kesit, sonuc = YS.kolon_sec(aile, H, N, F * H, K=2.0)
            kesit = kesit or YS.sirali(aile)[-1]
            _hesap_yaz(self, f"{on_ek} (kolon)", kesit, sonuc, f"N={N / 1e3:.1f} kN, {yatay_neden} momenti {F * H / 1e6:.1f} kNm, konsol, burkulma boyu {2 * H / 1000:.1f} m")
        tb_ek = dict(B=taban[0], L=taban[1], t=taban[2]) if taban else {}
        tb = (BH.kolon_tabani(N, M=F * H, V=F, kolon=kesit, ankraj=ankraj, ankraj_adet=ankraj_adet, **tb_ek)
              if YS.aile(kesit) in ("IPE", "HEA", "HEB") else None)
        if tb:
            if not hasattr(self, "hesaplar"):
                self.hesaplar = []
            self.hesaplar.append(dict(eleman=f"{on_ek} (taban plakası)", kesit=f"{tb['B']}x{tb['L']}x{tb['t']}", gecti=tb["gecti"],
                                      kullanim=tb["kullanim"], aciklama=tb["aciklama"][:240],
                                      **({"soru": "Kolon taban plakası yetmiyor. Ne yapalım?", "secenekler": tb["secenekler"]} if tb.get("secenekler") and not tb["gecti"] else {})))
            tp = float(tb["t"]) if taban_plakasi else 0.0
            H = yukseklik - tp - tbk                   # üst kot değişmesin: plaka kalınlaşınca kolon kısalır
        tem = BH.temel_sec(N, M=F * H, H=F, zemin=zemin_basinci)
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        self.hesaplar.append(dict(eleman=f"{on_ek} (temel bloğu)", kesit=f"{tem[0] / 10:.0f}x{tem[1] / 10:.0f}x{tem[2] / 10:.0f} cm", gecti=True,
                                  kullanim=None, aciklama=f"her kolon altına beton C25/30 blok; zemin emniyet gerilmesi {zemin_basinci:g} kPa kabulü, "
                                                         f"devrilme ve kayma ≥ 1,5 [yaklaşık; zemin etüdü gerekir]"))
        # kirişlerin yük genişliği bundan hesaplanır; kolonlar birkaç çağrıda tanımlanabilir (ön sıra, arka sıra)
        self._cati = cati or getattr(self, "_cati", None)
        self._aks = getattr(self, "_aks", []) + list(noktalar)
        o = YS.ozellik(kesit)
        cikti = []
        for i, (x, y) in enumerate(noktalar, start=1):
            if taban_plakasi:
                Bp, Lp = (float(tb["B"]), float(tb["L"])) if tb else (max(o["h"], o["b"]) + 160.0,) * 2
                da = K.CIVATA.get(ankraj, {"d": 20})["d"] if ankraj in K.CIVATA else float(ankraj.lstrip("M"))
                sira = max(2, ankraj_adet // 2)                       # iki uzun kenarda eşit dağıtılır
                pts = [(sx * (Bp / 2.0 - 40.0), -(Lp / 2.0 - 40.0) + j * (Lp - 80.0) / (sira - 1)) for sx in (-1, 1) for j in range(sira)]
                self.ekle(f"{on_ek}_TABAN_{i}", plaka(Bp, Lp, tp, [(px, py, da + 6.0) for px, py in pts]),
                          f"Kolon taban plakası {Bp:.0f}x{Lp:.0f}x{tp:.0f}, {len(pts)}xØ{da + 6:.0f}", yer=Pos(x, y, tp / 2.0), renk=RENK["sac"])
                for j, (px, py) in enumerate(pts, start=1):
                    self.ekle(f"{on_ek}_ANKRAJ_{i}_{j}", silindir(da, 60.0), f"Ankraj cıvatası {ankraj} (beton içi boyu ayrıca)",
                              "satinalma", yer=Pos(x + px, y + py, tp + 30.0), renk=RENK["civata"], yuzey="galvaniz",
                              donanim=True, kutle=0.6)
            kolon = _profil(self, f"{on_ek}_{i}", kesit, H, "z", Pos(x, y, tp), "Kolon")
            kb = max(o["h"], o["b"]) + 60.0
            baslik = self.ekle(f"{on_ek}_BASLIK_{i}", plaka(kb, kb, tbk), f"Kolon başlık plakası {kb:.0f}x{kb:.0f}x{tbk:.0f}",
                               yer=Pos(x, y, tp + H + tbk / 2.0), renk=RENK["sac"])
            if not hasattr(self, "_baslik"):
                self._baslik = {}
            self._baslik[kolon.ad] = baslik
            cikti.append(kolon)
        return cikti

    def kiris(self, ad, a, b, kesit="hesapla", aile="IPE", yuk_genisligi=None, tasma=0.0, tanim="Kiriş"):
        """İki kolonun başına oturan yatay kiriş; uçlardan 'tasma' kadar uzar. yuk_genisligi (mm) verilirse
        kesit çatı yükünden seçilir (basit kiriş + konsol taşmalar)."""
        ka, kb = _kutusu(a), _kutusu(b)
        ca = ((ka[0] + ka[3]) / 2.0, (ka[1] + ka[4]) / 2.0)
        cb = ((kb[0] + kb[3]) / 2.0, (kb[1] + kb[4]) / 2.0)
        eksen = "x" if abs(cb[0] - ca[0]) >= abs(cb[1] - ca[1]) else "y"
        aciklik = abs(cb[0] - ca[0]) if eksen == "x" else abs(cb[1] - ca[1])
        cati, aks_ = getattr(self, "_cati", None), getattr(self, "_aks", None)
        if cati and aks_:   # yük genişliği modelden değil geometriden: çatının kirişe dik ölçüsü / kiriş hattı sayısı
            hat = len({round(p[1]) for p in aks_}) if eksen == "x" else len({round(p[0]) for p in aks_})
            yuk_genisligi = (cati[1] if eksen == "x" else cati[0]) / max(hat, 1)
        if kesit == "hesapla":
            q = YS.cati_yuku() * 1e-3 * (yuk_genisligi or 3000.0)
            kesit, sonuc = YS.kiris_sec(aile, aciklik, q)
            if tasma > 0:
                k2 = YS.kiris_denetle(kesit or YS.sirali(aile)[-1], tasma, q, uc="konsol")
                while kesit and not k2["gecti"] and kesit != YS.sirali(aile)[-1]:
                    kesit = YS.sirali(aile)[YS.sirali(aile).index(kesit) + 1]
                    k2 = YS.kiris_denetle(kesit, tasma, q, uc="konsol")
            kesit = kesit or YS.sirali(aile)[-1]
            _hesap_yaz(self, f"{ad} (kiriş)", kesit, sonuc, f"açıklık {aciklik / 1000:.1f} m, yük genişliği {(yuk_genisligi or 3000) / 1000:.1f} m, taşma {tasma / 1000:.1f} m")
        o = YS.ozellik(kesit)
        boy = aciklik + 2 * tasma + (0 if tasma else max(ka[3] - ka[0], ka[4] - ka[1]))
        basliklar = [getattr(self, "_baslik", {}).get(k.ad) for k in (a, b) if isinstance(k, Parca)]
        basliklar = [p for p in basliklar if p is not None]
        z = max([ka[5], kb[5]] + [_kutusu(p)[5] for p in basliklar])
        orta = ((ca[0] + cb[0]) / 2.0, (ca[1] + cb[1]) / 2.0)
        kiris_p = _profil(self, ad, kesit, boy, eksen, Pos(orta[0], orta[1], z + o["h"] / 2.0), tanim)
        if basliklar and YS.aile(kesit) in ("IPE", "HEA", "HEB"):
            from . import standart as S
            tf = YS.AILELER[YS.aile(kesit)][kesit]["tf"]
            olcu = "M16" if o["h"] >= 200 else "M12"
            d = K.CIVATA[olcu]["d"]
            for j, bp in enumerate(basliklar, start=1):
                kp = _kutusu(bp)
                cx, cy, tb = (kp[0] + kp[3]) / 2.0, (kp[1] + kp[4]) / 2.0, kp[5] - kp[2]
                kav = tf + tb
                boy_c = S.civata_boyu(olcu, kav)
                enine = o["b"] / 2.0 - max(d * 1.5, 25.0) + 0.0
                for n, (du, dv) in enumerate([(-60, -enine), (60, -enine), (-60, enine), (60, enine)], start=1):
                    x_, y_ = (cx + du, cy + dv) if eksen == "x" else (cx + dv, cy + du)
                    delik = Pos(x_, y_, z + (tf - tb) / 2.0) * Cylinder(d / 2.0 + 1.0, kav + 2.0)
                    for p_ in (kiris_p, bp):
                        p_.sekil = p_.sekil - delik
                    self.civata(f"{ad}_CIV_{j}_{n}", olcu, boy_c, Pos(x_, y_, z + tf), somunlu=True, kavrama=kav,
                                ne_icin="kiriş–kolon başlığı")
        return kiris_p

    def asiklar(self, on_ek, kiris_a, kiris_b, aralik=1500.0, kesit="hesapla", aile="KUTU", tasma=0.0):
        """İki paralel kirişin üstüne dik aşıklar: kiriş boyunca en çok 'aralik' ile eşit dağıtılır, iki uçta da
        aşık olur. tasma: aşığın kirişlerin dışına uzaması (çatı saçağı)."""
        ka, kb = _kutusu(kiris_a), _kutusu(kiris_b)
        kiris_x = (ka[3] - ka[0]) >= (ka[4] - ka[1])               # kirişler X boyunca mı
        if kiris_x:
            u0, u1 = max(ka[0], kb[0]), min(ka[3], kb[3])
            v = sorted([(ka[1] + ka[4]) / 2.0, (kb[1] + kb[4]) / 2.0])
        else:
            u0, u1 = max(ka[1], kb[1]), min(ka[4], kb[4])
            v = sorted([(ka[0] + ka[3]) / 2.0, (kb[0] + kb[3]) / 2.0])
        aciklik = v[1] - v[0]
        if kesit == "hesapla":
            q = YS.cati_yuku() * 1e-3 * aralik
            kesit, sonuc = YS.kiris_sec(aile, aciklik, q)
            kesit = kesit or YS.sirali(aile)[-1]
            _hesap_yaz(self, f"{on_ek} (aşık)", kesit, sonuc, f"açıklık {aciklik / 1000:.1f} m, aralık {aralik / 1000:.2f} m")
        o = YS.ozellik(kesit)
        w = o["b"]
        say = max(2, math.ceil((u1 - u0 - w) / aralik) + 1)
        adim = (u1 - u0 - w) / (say - 1)
        z = max(ka[5], kb[5])
        boy = aciklik + 2 * tasma + (max(ka[4] - ka[1], ka[3] - ka[0]) if not tasma else 0)
        cikti = []
        for i in range(say):
            u = u0 + w / 2.0 + i * adim
            yer = Pos(u, (v[0] + v[1]) / 2.0, z + o["h"] / 2.0) if kiris_x else Pos((v[0] + v[1]) / 2.0, u, z + o["h"] / 2.0)
            cikti.append(_profil(self, f"{on_ek}_{i + 1}", kesit, boy, "y" if kiris_x else "x", yer, "Aşık"))
        return cikti

    def kaplama(self, ad, asiklar_, kalinlik=0.5, tanim="Çatı kaplaması trapez sac"):
        """Aşıkların üstünü örten sac (tek parça gösterim; levha bölümleri imalatta)."""
        k = [_kutusu(p) for p in asiklar_]
        x0, y0, x1, y1, z = min(c[0] for c in k), min(c[1] for c in k), max(c[3] for c in k), max(c[4] for c in k), max(c[5] for c in k)
        return self.ekle(ad, plaka(x1 - x0, y1 - y0, kalinlik), f"{tanim} {kalinlik:g} mm, {(x1 - x0) / 1000:.2f} x {(y1 - y0) / 1000:.2f} m",
                         "sac", yer=Pos((x0 + x1) / 2.0, (y0 + y1) / 2.0, z + kalinlik / 2.0), renk=(0.62, 0.64, 0.68),
                         yuzey="galvaniz", lazer=False)

    for f in (aks, kolonlar, kiris, asiklar, kaplama):
        setattr(m, f.__name__, f)


_ekle_yapi(Makine)


# ================================================================ makine birleşimleri: kama, rulman, cıvata
# Mil–göbek, mil–yatak, sac–sac birleşimleri standarda göre burada açılır; yapay zekâ yalnız "neyi neye" der.

RULMAN_62 = {10: ("6200", 30, 9), 12: ("6201", 32, 10), 15: ("6202", 35, 11), 17: ("6203", 40, 12), 20: ("6204", 47, 14),
             25: ("6205", 52, 15), 30: ("6206", 62, 16), 35: ("6207", 72, 17), 40: ("6208", 80, 18), 45: ("6209", 85, 19),
             50: ("6210", 90, 20), 55: ("6211", 100, 21), 60: ("6212", 110, 22)}       # [standart] ISO 15, 62xx serisi
KAMA_DIN6885 = [(8, 10, 3, 3, 1.8, 1.4), (10, 12, 4, 4, 2.5, 1.8), (12, 17, 5, 5, 3.0, 2.3), (17, 22, 6, 6, 3.5, 2.8),
                (22, 30, 8, 7, 4.0, 3.3), (30, 38, 10, 8, 5.0, 3.3), (38, 44, 12, 8, 5.0, 3.3), (44, 50, 14, 9, 5.5, 3.8),
                (50, 58, 16, 10, 6.0, 4.3), (58, 65, 18, 11, 7.0, 4.4), (65, 75, 20, 12, 7.5, 4.9)]   # d>, d≤, b, h, t1, t2


def _mil_ekseni(mil):
    """(eksen 0/1/2, çap, merkez (3), [başlangıç, bitiş]) — en uzun boyut mil eksenidir."""
    k = _kutusu(mil)
    boy = [k[3] - k[0], k[4] - k[1], k[5] - k[2]]
    e = max(range(3), key=lambda i: boy[i])
    diger = [i for i in range(3) if i != e]
    cap = min(boy[diger[0]], boy[diger[1]])
    merkez = [(k[i] + k[i + 3]) / 2.0 for i in range(3)]
    return e, cap, merkez, (k[e], k[e + 3])


def _eksenli_kutu(e, boy_eksen, boy_r, boy_t, r_yon):
    """Eksen e boyunca boy_eksen, radyal yön r_yon boyunca boy_r, üçüncü yönde boy_t olan kutu (orijinde ortalı)."""
    olc = [0.0, 0.0, 0.0]
    olc[e] = boy_eksen
    olc[r_yon] = boy_r
    olc[3 - e - r_yon] = boy_t
    return Box(*olc)


def katalog_adi(seri):
    from . import rulman as R
    return R.katalog()[seri]["tur"]


def _ekle_birlesim(m):
    def _kes(p, kati):
        p.sekil = p.sekil - kati
        if p.sade is not None:
            p.sade = p.sade - kati

    def kamali_gecme(self, ad, mil, gobek):
        """Göbeği (dişli, kasnak, kaplin) mile paralel kamayla bağlar: mile ve göbeğe DIN 6885 kanalı açılır,
        kama yerleştirilir. Göbeğin deliği mil çapında olmalı."""
        e, d, c, _ = _mil_ekseni(mil)
        satir = next((s for s in KAMA_DIN6885 if s[0] < d <= s[1]), None)
        if not satir:
            raise ValueError(f"{ad}: Ø{d:.0f} mil için kama tablosu yok (Ø8–Ø75)")
        _, _, b, h, t1, t2 = satir
        kg = _kutusu(gobek)
        g0, g1 = kg[e], kg[e + 3]
        L = max(10.0, math.floor((g1 - g0 - 2.0) / 2.0) * 2.0)
        r_yon = 2 if e != 2 else 0                       # kanal üstte (yatay milde +z, dik milde +x)
        r = d / 2.0
        orta = list(c)
        orta[e] = (g0 + g1) / 2.0

        def yer(radyal_merkez):
            p = list(orta)
            p[r_yon] = c[r_yon] + radyal_merkez
            return Pos(*p)

        _kes(mil, yer(r - t1 / 2.0 + 0.5) * _eksenli_kutu(e, L, t1 + 1.0, b, r_yon))
        _kes(gobek, yer(r + t2 / 2.0 - 0.5) * _eksenli_kutu(e, g1 - g0 + 2.0, t2 + 1.0, b, r_yon))
        return self.ekle(ad, yer(r - t1 + h / 2.0) * _eksenli_kutu(e, L, h - 0.3, b, r_yon),
                         f"Paralel kama DIN 6885 A {b}x{h}x{L:.0f}", "satinalma", renk=RENK["civata"], yuzey="celik")

    def rulman_yatakla(self, ad, mil, duvar, yuk=0.0, eksenel=0.0, devir=100.0, omur=20000.0, tur="sabit_bilyali"):
        """Milin bir duvardan (gövde sacı, yatak plakası) geçtiği yere rulman koyar ve duvara yuva açar. Rulman, mil
        çapı + radyal yük (N) + eksenel yük (N) + devir (d/dk) + istenen ömürden (saat) katalogdan seçilir
        (SKF/NTN tablosu, 390 rulman). tur: sabit_bilyali | egik_bilyali | konik | silindirik | oynak | igneli."""
        from . import rulman as R
        from . import standart as S
        e, d, c, _ = _mil_ekseni(mil)
        d_kat = min({r["d"] for s_ in R.TUR_SERI[tur] for r in R.satirlar(s_)}, key=lambda x: abs(x - d))
        if abs(d_kat - d) > 0.5:
            raise ValueError(f"{ad}: Ø{d:.1f} mil için {tur} rulman yok; mil çapını katalogdaki bir delik çapına getir")
        seri, r, L = R.sec(d_kat, Fr=yuk, Fa=eksenel, devir=devir, omur=omur, tur=tur)
        _, D, B = R.disc_olculer(r)
        kd = _kutusu(duvar)
        p = list(c)
        p[e] = (kd[e] + kd[e + 3]) / 2.0
        yuva = Cylinder(D / 2.0, (kd[e + 3] - kd[e]) + 2.0, rotation={0: (0, 90, 0), 1: (90, 0, 0), 2: (0, 0, 0)}[e])
        _kes(duvar, Pos(*p) * yuva)
        kati = S._bilesik(*S.rulman(d_kat, D, B, "x" if e == 0 else "y"))
        if e == 2:
            kati = Rot(90, 0, 0) * kati
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        self.hesaplar.append(dict(eleman=f"{ad} (rulman)", kesit=r["ad"], gecti=True,
                                  kullanim=round(omur / L, 2) if L != float("inf") else 0.0,
                                  aciklama=f"{katalog_adi(seri)}: Ø{d_kat:g}×{D:g}×{B:g}, C={r['C']} kN, yük {yuk:.0f} N, "
                                           f"{devir:.0f} d/dk, ömür {min(L, 1e7):.0f} saat (istenen {omur:.0f})"))
        return self.ekle(ad, Pos(*p) * kati, f"Rulman {r['ad']} ({d_kat:g}x{D:g}x{B:g}, {katalog_adi(seri)})", "satinalma",
                         renk=RENK["yatak"], yuzey="celik", kutle=r.get("kg") or 0.1)

    def civatali_baglanti(self, on_ek, ust, alt, olcu, noktalar):
        """Üst üste duran iki parçayı düşey cıvatalarla bağlar: ikisine de delik açılır, cıvata, pul, somun konur.
        noktalar: [(x, y), ...]. olcu: 'M8', 'M10', 'M12', 'M16'."""
        from . import standart as S
        ku, ka = _kutusu(ust), _kutusu(alt)
        z_ust, z_alt = max(ku[5], ka[5]), min(ku[2], ka[2])
        kavrama = z_ust - z_alt
        d = K.CIVATA[olcu]["d"]
        boy = S.civata_boyu(olcu, kavrama)
        cikti = []
        for i, (x, y) in enumerate(noktalar, start=1):
            delik = Pos(x, y, (z_ust + z_alt) / 2.0) * Cylinder(d / 2.0 + 0.5, kavrama + 2.0)
            _kes(ust, delik)
            _kes(alt, delik)
            cikti.append(self.civata(f"{on_ek}_{i}", olcu, boy, Pos(x, y, z_ust), somunlu=True, kavrama=kavrama))
        return cikti

    for f in (kamali_gecme, rulman_yatakla, civatali_baglanti):
        setattr(m, f.__name__, f)


_ekle_birlesim(Makine)


# ================================================================ yapı tamamlayıcıları: çapraz, alın sacı
def _ekle_yapi2(m):
    from . import yapisal as YS

    def capraz(self, ad, kolon_a, kolon_b, alt_kot=None, ust_kot=None, cap="hesapla", ruzgar_genisligi=None):
        """İki kolon arasına X çapraz (gergi çubuğu): rüzgârı temele indirir. Çubuklar kolon yüzlerine kadar uzanır
        (uçları bağlantı lamasıyla kaynaklanır), birbirine değmemek için çapraz düzlemin iki yanına kaydırılır.
        cap 'hesapla' ise rüzgâr kuvvetinden seçilir (çekme; Ø12–Ø30)."""
        ka, kb = _kutusu(kolon_a), _kutusu(kolon_b)
        ca = ((ka[0] + ka[3]) / 2.0, (ka[1] + ka[4]) / 2.0)
        cb = ((kb[0] + kb[3]) / 2.0, (kb[1] + kb[4]) / 2.0)
        eksen = 0 if abs(cb[0] - ca[0]) >= abs(cb[1] - ca[1]) else 1
        sira = (ka, kb) if (ca[eksen] < cb[eksen]) else (kb, ka)
        u0, u1 = sira[0][eksen + 3], sira[1][eksen]               # kolonların karşılıklı yüzleri
        v = (ca[1 - eksen] + cb[1 - eksen]) / 2.0
        z0 = alt_kot if alt_kot is not None else max(ka[2], kb[2]) + 300.0
        z1 = ust_kot if ust_kot is not None else min(ka[5], kb[5]) - 300.0
        L = math.hypot(u1 - u0, z1 - z0)
        if cap == "hesapla":
            cati = getattr(self, "_cati", None)
            gen = ruzgar_genisligi or (max(cati) if cati else 10000.0)
            F = YS.RUZGAR_KN_M2 * 1e-3 * gen * 1000.0 / 2.0          # 1 m alın yüksekliğine rüzgâr, iki çaprazlı açıklık
            T = F * L / max(u1 - u0, 1.0)
            cap = next((d for d in (12, 16, 20, 24, 27, 30) if T / (math.pi * d * d / 4 * 0.78) <= YS.MALZEME["S235"]["fy"] / YS.GAMMA), 30)
            if not hasattr(self, "hesaplar"):
                self.hesaplar = []
            self.hesaplar.append(dict(eleman=f"{ad} (çapraz)", kesit=f"Ø{cap}", gecti=True,
                                      kullanim=round(T / (math.pi * cap * cap / 4 * 0.78) / (YS.MALZEME["S235"]["fy"] / YS.GAMMA), 2),
                                      aciklama=f"rüzgâr {F / 1e3:.1f} kN, çubuk çekmesi {T / 1e3:.1f} kN, diş dibi alanıyla"))
        cikti = []
        for n, (za, zb, kay) in enumerate(((z0, z1, -1), (z1, z0, 1)), start=1):
            p1, p2 = [0.0, 0.0, za], [0.0, 0.0, zb]
            # kolon eksenlerinden başlar, kolonla kesişen kısmı kırpılır: I kesitte gövdeye, kutuda yan yüze değer
            p1[eksen], p2[eksen] = (min(ca[eksen], cb[eksen]), max(ca[eksen], cb[eksen]))
            p1[1 - eksen] = p2[1 - eksen] = v + kay * (cap / 2.0 + 1.0)
            uzun = math.dist(p1, p2)
            orta = [(a + b) / 2.0 for a, b in zip(p1, p2)]
            aci = math.degrees(math.atan2(p2[2] - p1[2], p2[eksen] - p1[eksen]))
            kati = Cylinder(cap / 2.0, uzun, rotation=(0, 90, 0))     # X boyunca
            kati = Rot(0, -aci, 0) * kati if eksen == 0 else Rot(0, 0, 90) * Rot(0, -aci, 0) * kati
            kati = Pos(*orta) * kati
            kati = kati - kolon_a.sekil - kolon_b.sekil
            cikti.append(self.ekle(f"{ad}_{n}", kati, f"Çapraz gergi çubuğu Ø{cap}, L≈{uzun:.0f} (uçları lamayla kaynaklı)",
                                   "profil", boy=round(uzun), renk=RENK["sase"], kaynak="KOLON"))
        return cikti

    def alin_saci(self, ad, kaplama, yukseklik=600.0, kalinlik=2.0, oluk=False, inis=None):
        """Çatı kenarını çepeçevre saran düşey alın sacı (kanopi saçağı, marka/tabela şeridi): kaplamanın dış kenarlarına değer.
        Tonozda alın sacı kemerin en alçak ucunu da örter. oluk=True: alçak iki kenarda alın sacının içinde sac oluk;
        inis=[kolonlar]: her kolonun hizasında oluktan zemine iniş borusu Ø100."""
        k = _kutusu(kaplama)
        x0, y0, x1, y1, zt = k[0], k[1], k[3], k[4], k[5]
        tonoz = getattr(self, "_tonoz", None)
        cati = [p_ for p_ in self.parcalar if not p_.donanim and (p_ is kaplama or hasattr(p_, "_kemer")
                                                                  )]
        z_alt = min([_kutusu(p_)[2] for p_ in cati] + [zt - yukseklik])
        od, oy = 120.0, 150.0                                     # oluk derinliği, genişliği
        if oluk:
            z_alt -= od + 5.0
        yukseklik = max(yukseklik, zt - z_alt)
        # alın sacı çatı bandındaki en dış parçanın dışına oturur (kemer kiriş, aşık ucu kaplamadan taşabilir)
        for p_ in self.parcalar:
            if p_.donanim or p_ is kaplama:
                continue
            kp = _kutusu(p_)
            if kp[5] > zt - yukseklik and kp[2] < zt:
                x0, y0, x1, y1 = min(x0, kp[0]), min(y0, kp[1]), max(x1, kp[3]), max(y1, kp[4])
        zc = zt - yukseklik / 2.0
        t = kalinlik
        parcalar = [("ON", plaka(x1 - x0 + 2 * t, t, yukseklik), Pos((x0 + x1) / 2.0, y0 - t / 2.0, zc)),
                    ("ARKA", plaka(x1 - x0 + 2 * t, t, yukseklik), Pos((x0 + x1) / 2.0, y1 + t / 2.0, zc)),
                    ("SOL", plaka(t, y1 - y0, yukseklik), Pos(x0 - t / 2.0, (y0 + y1) / 2.0, zc)),
                    ("SAG", plaka(t, y1 - y0, yukseklik), Pos(x1 + t / 2.0, (y0 + y1) / 2.0, zc))]
        sonuc = [self.ekle(f"{ad}_{y}", kati, f"Alın sacı (kanopi saçağı) {kalinlik:g} mm, yükseklik {yukseklik:.0f}", "sac",
                           yer=yer, renk=(0.85, 0.15, 0.12), lazer=False) for y, kati, yer in parcalar]
        if oluk:
            boyuna = (tonoz or {}).get("e", "y") == "y"           # kemer Y'de kıvrılıyorsa alçak kenarlar ön ve arka
            zo = z_alt + od / 2.0
            from build123d import Box as _B
            for yan, ic in (("1", 0), ("2", 1)):
                if boyuna:
                    L_ = x1 - x0
                    kati = _B(L_, oy, od) - Pos(0, 0, 2.0) * _B(L_ + 2, oy - 4.0, od)
                    yc = y0 + oy / 2.0 if ic == 0 else y1 - oy / 2.0
                    yer = Pos((x0 + x1) / 2.0, yc, zo)
                else:
                    L_ = y1 - y0
                    kati = _B(oy, L_, od) - Pos(0, 0, 2.0) * _B(oy - 4.0, L_ + 2, od)
                    xc = x0 + oy / 2.0 if ic == 0 else x1 - oy / 2.0
                    yer = Pos(xc, (y0 + y1) / 2.0, zo)
                sonuc.append(self.ekle(f"{ad}_OLUK_{yan}", kati, f"Yağmur oluğu sac 2 mm {oy:.0f}x{od:.0f}, L={L_:.0f}", "sac",
                                       yer=yer, renk=(0.62, 0.64, 0.68), yuzey="galvaniz", lazer=False))
            for i, kol in enumerate(inis or [], start=1):
                kk = _kutusu(kol)
                cx, cy = (kk[0] + kk[3]) / 2.0, (kk[1] + kk[4]) / 2.0
                if boyuna:
                    px, py = cx, (y0 + oy / 2.0 if abs(cy - y0) < abs(cy - y1) else y1 - oy / 2.0)
                else:
                    px, py = (x0 + oy / 2.0 if abs(cx - x0) < abs(cx - x1) else x1 - oy / 2.0), cy
                h_ = z_alt
                sonuc.append(self.ekle(f"{ad}_INIS_{i}", Pos(px, py, h_ / 2.0) * boru(100.0, 2.0, h_),
                                       f"Yağmur iniş borusu Ø100x2, L={h_:.0f}", "profil", renk=(0.62, 0.64, 0.68),
                                       yuzey="galvaniz", lazer=False))
        return sonuc

    for f in (capraz, alin_saci):
        setattr(m, f.__name__, f)


_ekle_yapi2(Makine)


# ================================================================ yük bildirimi: serbest tasarımda hesap
def _ekle_yuk(m):
    import re
    from . import yapisal as YS

    def _kesit_adi(p):
        t = p.tanim
        r = re.search(r"(IPE|HEA|HEB)\s?(\d+)", t)
        if r:
            return f"{r.group(1)} {r.group(2)}"
        r = re.search(r"Ø\s?(\d+(?:[.,]\d+)?)x(\d+(?:[.,]\d+)?)", t)
        if r:
            ad = f"Ø{float(r.group(1).replace(',', '.')):g}x{float(r.group(2).replace(',', '.')):g}"
            if ad in YS.BORU:
                return ad
        for r in re.finditer(r"(\d+)x(\d+)x(\d+(?:[.,]\d+)?)", t):
            a, b, s = r.group(1), r.group(2), r.group(3).replace(",", ".")
            for ad in (f"{a}x{b}x{float(s):g}", f"{min(int(a), int(b))}x{max(int(a), int(b))}x{float(s):g}"):
                if ad in YS.KUTU or ad in YS.KUTU_DIK:
                    return ad
        return None

    def yuk(self, parca, kg, dagilim="yayili", uc="basit"):
        """Yatay taşıyıcının (kiriş, raf kirişi, döşeme kirişi, aşık) taşıyacağı yükü bildirir; sistem eğilme ve
        sehimle denetler. kg: bu elemana düşen toplam yük. dagilim: 'yayili' | 'tekil' (ortada). uc: 'basit' | 'konsol'.
        Kesit yetmezse denetim KALIR; o zaman profili büyüt."""
        ad = _kesit_adi(parca)
        k = _kutusu(parca)
        L = max(k[3] - k[0], k[4] - k[1])
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        if ad is None:
            self.hesaplar.append(dict(eleman=f"{parca.ad} (kiriş)", kesit="?", gecti=False, kullanim=None,
                                      aciklama="Profil tanımda tanınmadı; tanıma '100x100x4', 'IPE 200' gibi kesit adını yaz"))
            return None
        F = kg * 9.81
        s = (YS.kiris_denetle(ad, L, F / L, uc=uc, sehim_orani=200) if dagilim == "yayili"
             else YS.kiris_denetle(ad, L, 0.0, uc=uc, P=F, sehim_orani=200))
        self.hesaplar.append(dict(eleman=f"{parca.ad} (kiriş)", kesit=ad, gecti=s["gecti"], kullanim=s["kullanim"],
                                  aciklama=f"açıklık {L / 1000:.2f} m, {kg:g} kg {dagilim}, gerilme {s['gerilme']} / {s['sinir']} MPa, "
                                           f"sehim {s['sehim']} / {s['sehim_sinir']} mm"))
        return s

    def dikme_yuku(self, parca, kg, burkulma_boyu=None, konsol=False):
        """Dikme/kolonun taşıyacağı eksenel yükü bildirir; burkulmayla denetlenir. burkulma_boyu verilmezse dikmenin
        boyu (konsol ise iki katı)."""
        ad = _kesit_adi(parca)
        k = _kutusu(parca)
        H = k[5] - k[2]
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        if ad is None:
            self.hesaplar.append(dict(eleman=f"{parca.ad} (dikme)", kesit="?", gecti=False, kullanim=None,
                                      aciklama="Profil tanımda tanınmadı; tanıma kesit adını yaz"))
            return None
        Lk = burkulma_boyu or (2 * H if konsol else H)
        s = YS.kolon_denetle(ad, Lk, kg * 9.81, K=1.0)
        self.hesaplar.append(dict(eleman=f"{parca.ad} (dikme)", kesit=ad, gecti=s["gecti"], kullanim=s["kullanim"],
                                  aciklama=f"{kg:g} kg eksenel, burkulma boyu {Lk / 1000:.2f} m, narinlik {s['narinlik']}"))
        return s

    def boru_dose(self, ad, kesit_ad, dayanaklar, eksen=None, kaydir=0.0, tasma=0.0, tanim=None):
        """Dayanakların (kiriş, travers) üstüne boydan boya boru döşer: boru en dıştaki dayanaklar arasında uzanır,
        üst yüzlerine oturur. kaydir: borunun dayanak ortasından yana kaçıklığı (mm)."""
        from . import yapisal as YS2
        k = [_kutusu(p) for p in dayanaklar]
        x0, y0, x1, y1, z = min(c[0] for c in k), min(c[1] for c in k), max(c[3] for c in k), max(c[4] for c in k), max(c[5] for c in k)
        if eksen is None:
            eksen = "x" if (x1 - x0) >= (y1 - y0) else "y"
        D = YS2.BORU[kesit_ad]["D"]
        if eksen == "x":
            boy = x1 - x0 + 2 * tasma
            yer = Pos((x0 + x1) / 2.0, (y0 + y1) / 2.0 + kaydir, z + D / 2.0)
        else:
            boy = y1 - y0 + 2 * tasma
            yer = Pos((x0 + x1) / 2.0 + kaydir, (y0 + y1) / 2.0, z + D / 2.0)
        o = YS2.ozellik(kesit_ad)
        return self.ekle(ad, YS2.kati(kesit_ad, boy, eksen), tanim or f"Boru {kesit_ad}, L={boy:.0f}", "profil", yer=yer,
                         boy=round(boy), kutle=o["kgm"] * boy / 1000.0, renk=(0.75, 0.55, 0.15), yuzey="boyali")

    for f in (yuk, dikme_yuku, boru_dose):
        setattr(m, f.__name__, f)


_ekle_yuk(Makine)


# ================================================================ döşeme ve merdiven (EN ISO 14122)
def _ekle_platform(m):
    from . import yapisal as YS

    def doseme(self, ad, ayaklar, kot, alan_yuku=300.0, kalinlik="hesapla", aile="KUTU", tanim="Damalı döşeme sacı"):
        """Ayakların üstünde çevre kirişi + ara (tali) kirişler + döşeme sacı. kot: döşemenin ÜST yüzü (bitmiş kat).
        alan_yuku kg/m². Sac kalınlığı ve ara kiriş aralığı sacın eğilme ve sehim hesabından, kiriş kesitleri yükten
        seçilir. Döndürür: dict(sac, kusaklar, talilar)."""
        k = [_kutusu(p) for p in ayaklar]
        x0, y0, x1, y1 = min(c[0] for c in k), min(c[1] for c in k), max(c[3] for c in k), max(c[4] for c in k)
        Lx, Ly = x1 - x0, y1 - y0
        uzun_x = Lx >= Ly
        kisa = Ly if uzun_x else Lx
        uzun = Lx if uzun_x else Ly
        q = alan_yuku * 9.81e-6                                   # N/mm²
        E, fy = 210_000.0, 235.0
        secim = None
        for t in ([kalinlik] if kalinlik != "hesapla" else [3, 4, 5, 6, 8, 10]):
            for s in (1200, 1000, 800, 700, 600, 500, 400):
                qs = q + t * 7.85e-6 * 9.81                      # öz ağırlık
                sig = qs * s * s / 8.0 / (t * t / 6.0)
                f = 5 * qs * s**4 / (384 * E * t**3 / 12.0)
                if sig <= fy / 1.5 and f <= s / 150.0:
                    secim = (t, s, sig, f)
                    break
            if secim:
                break
        t, s, sig, f = secim or (10, 400, 0, 0)
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        self.hesaplar.append(dict(eleman=f"{ad} (döşeme sacı)", kesit=f"{t:g} mm", gecti=bool(secim),
                                  kullanim=round(max(sig / (fy / 1.5), f / (s / 150.0)), 2) if secim else None,
                                  aciklama=f"{alan_yuku:g} kg/m², ara kiriş aralığı ≤ {s} mm, gerilme {sig:.0f} MPa, sehim {f:.1f} mm"))
        # ara kiriş sayısı: uzun kenar boyunca, aralık ≤ s
        n_ara = max(0, math.ceil(uzun / s) - 1)
        aralik = uzun / (n_ara + 1)
        # tali kiriş: kısa açıklık, aralık genişliğinde yük
        tali_kesit, sonuc = YS.kiris_sec(aile, kisa, q * aralik, sehim_orani=250)
        tali_kesit = tali_kesit or YS.sirali(aile)[-1]
        _hesap_ek(self, f"{ad}_TALI (kiriş)", tali_kesit, sonuc, f"açıklık {kisa / 1000:.2f} m, aralık {aralik:.0f} mm, {alan_yuku:g} kg/m²")
        # çevre kirişi: uzun kenar, yarım kısa açıklık genişliğinde yük
        cevre_kesit, sonuc2 = YS.kiris_sec(aile, uzun / max(1, (len(ayaklar) // 2) - 1), q * kisa / 2.0, sehim_orani=250)
        cevre_kesit = cevre_kesit or YS.sirali(aile)[-1]
        _hesap_ek(self, f"{ad}_KUSAK (kiriş)", cevre_kesit, sonuc2, f"açıklık {uzun / max(1, (len(ayaklar) // 2) - 1) / 1000:.2f} m, yük şeridi {kisa / 2000:.2f} m")
        h_c = YS.ozellik(cevre_kesit)["h"]
        z_kiris_ust = kot - t
        for ayak in ayaklar:                                  # ayaklar kirişlerin üst kotuna kadar uzar ya da kısalır
            ka_ = _kutusu(ayak)
            import re as _re
            r_ = _re.search(r"(\d+x\d+x\d+(?:[.,]\d+)?)", ayak.tanim)
            if r_ and abs(ka_[5] - z_kiris_ust) > 0.1 and r_.group(1) in K.KUTU:
                H_ = z_kiris_ust - ka_[2]
                ayak.sekil = Pos((ka_[0] + ka_[3]) / 2.0, (ka_[1] + ka_[4]) / 2.0, ka_[2]) * kutu_profil(r_.group(1), H_)
                ayak.sade, ayak.boy = None, round(H_)
                ayak.kutle = K.KUTU[r_.group(1)]["kgm"] * H_ / 1000.0
        kusaklar = []
        for i in range(len(ayaklar)):
            a, b = ayaklar[i], ayaklar[(i + 1) % len(ayaklar)]
            kusaklar.append(_kiris_arasi(self, f"{ad}_KUSAK_{i + 1}", cevre_kesit, a, b, z_kiris_ust - h_c))
        talilar = []
        o_t = YS.ozellik(tali_kesit)
        # ara kirişler iki uzun kenar kuşağının arasında, üst yüzü kuşak üstüyle aynı
        uzun_kusaklar = sorted(kusaklar, key=lambda p: -max(_kutusu(p)[3] - _kutusu(p)[0], _kutusu(p)[4] - _kutusu(p)[1]))[:2]
        ka, kb = _kutusu(uzun_kusaklar[0]), _kutusu(uzun_kusaklar[1])
        for j in range(1, n_ara + 1):
            u = (x0 if uzun_x else y0) + j * aralik
            if uzun_x:
                v0, v1 = min(ka[4], kb[4]), max(ka[1], kb[1])
                boy, yer, eks = v1 - v0, Pos(u, (v0 + v1) / 2.0, z_kiris_ust - o_t["h"] / 2.0), "y"
            else:
                v0, v1 = min(ka[3], kb[3]), max(ka[0], kb[0])
                boy, yer, eks = v1 - v0, Pos((v0 + v1) / 2.0, u, z_kiris_ust - o_t["h"] / 2.0), "x"
            talilar.append(self.ekle(f"{ad}_TALI_{j}", YS.kati(tali_kesit, boy, eks), f"Döşeme ara kirişi {tali_kesit}, L={boy:.0f}",
                                     "profil", yer=yer, boy=round(boy), kutle=o_t["kgm"] * boy / 1000.0, renk=RENK["sase"], kaynak="*"))
        sac = self.ekle(ad, plaka(Lx, Ly, t), f"{tanim} {Lx:.0f}x{Ly:.0f}x{t:g}", "sac",
                        yer=Pos((x0 + x1) / 2.0, (y0 + y1) / 2.0, kot - t / 2.0), renk=(0.6, 0.62, 0.65), yuzey="galvaniz")
        return dict(sac=sac, kusaklar=kusaklar, talilar=talilar, kalinlik=t)

    def merdiven(self, ad, ust_kiris, kot, genislik=800.0, yon=None, korkuluk=True):
        """Çelik merdiven (EN ISO 14122-3): iki yan limon (lama), aralarında damalı sac basamaklar, limon altlarında
        taban plakası, iki yanında korkuluk. Üst ucu 'ust_kiris'in (platform kenar kirişi) dış yüzüne dayanır.
        kot: üst döşemenin bitmiş kotu. yon: '+x' | '-x' | '+y' | '-y' (verilmezse kirişin dışa bakan yönü).
        Rıht ≤ 200 mm, 2r + g ≈ 630 mm, eğim 30–45°."""
        kk = _kutusu(ust_kiris)
        if yon is None:
            z_ = self.denetle()[2]["zarf"]
            if (kk[4] - kk[1]) >= (kk[3] - kk[0]):
                yon = "+x" if (kk[0] + kk[3]) / 2.0 >= (z_[0] + z_[3]) / 2.0 else "-x"
            else:
                yon = "+y" if (kk[1] + kk[4]) / 2.0 >= (z_[1] + z_[4]) / 2.0 else "-y"
        e = 0 if yon[1] == "x" else 1
        isaret = 1.0 if yon[0] == "+" else -1.0
        yuz = kk[e + 3] if isaret > 0 else kk[e]
        # kiriş üstündeki döşeme sacı kirişten taşabilir: merdiven en dıştaki yüze dayanır
        for p_ in self.parcalar:
            kp = _kutusu(p_)
            ust_ust = kp[5] >= kk[2] - 1 and kp[2] <= float(kot) + 1
            enine = kp[1 - e] < kk[1 - e + 3] and kp[1 - e + 3] > kk[1 - e]
            if ust_ust and enine and not p_.donanim:
                yuz = max(yuz, kp[e + 3]) if isaret > 0 else min(yuz, kp[e])
        orta = (kk[1 - e] + kk[1 - e + 3]) / 2.0
        H = float(kot)
        n = max(2, math.ceil(H / 200.0))
        r = H / n
        g = min(300.0, max(220.0, 630.0 - 2 * r))
        tan = r / g
        aci = math.degrees(math.atan(tan))
        cos = math.cos(math.radians(aci))
        W = float(genislik)
        uzun = math.hypot(n * g, H)
        lim_h, lim_t = (200.0, 10.0) if uzun > 3500 else (160.0, 8.0)
        TP = 10.0                                              # taban plakası kalınlığı
        if not hasattr(self, "hesaplar"):
            self.hesaplar = []
        self.hesaplar.append(dict(eleman=f"{ad} (merdiven)", kesit=f"{n} rıht × {r:.0f} mm, basamak {g:.0f} mm",
                                  gecti=30 <= aci <= 45 and r <= 200, kullanim=round(aci / 45.0, 2),
                                  aciklama=f"eğim {aci:.1f}° (EN ISO 14122-3: 30–45°), 2r+g = {2 * r + g:.0f} mm, genişlik {W:.0f} mm"))

        def P(u, v, z):
            p = [0.0, 0.0, float(z)]
            p[e] = yuz + isaret * u
            p[1 - e] = orta + v
            return Pos(*p)

        def kutu_(du, dv, dz, egim=False):
            olc = [0.0, 0.0, dz]
            olc[e], olc[1 - e] = du, dv
            k_ = Box(*olc)
            if egim:                                           # merdiven yönünde aşağı inen eğim
                a_ = aci * isaret if e == 0 else -aci * isaret
                k_ = (Rot(0, a_, 0) if e == 0 else Rot(a_, 0, 0)) * k_
            return k_

        def burun_z(u):                                        # basamak burun çizgisi (u: kiriş yüzünden uzaklık)
            return H - u * tan

        dz_c = 50.0 - (lim_h / 2.0) / cos                      # limon ekseni: üst kenarı burun çizgisinden 50 mm yukarıda
        u_son = (H + dz_c) / tan + (lim_h / 2.0) / math.sin(math.radians(aci))   # limonun yere değdiği uç
        L = u_son / cos + lim_h
        buyuk = 6 * L + 6 * H
        parcalar = []
        limonlar = []
        for yan, v in (("SAG", W / 2.0 + lim_t / 2.0), ("SOL", -(W / 2.0 + lim_t / 2.0))):
            u_m = u_son / 2.0
            lim = P(u_m, v, burun_z(u_m) + dz_c) * kutu_(L, lim_t, lim_h, egim=True)
            lim = lim - Pos(0, 0, TP - buyuk / 2.0) * Box(buyuk, buyuk, buyuk)          # altı taban plakasının üstünde
            lim = lim - P(-buyuk / 2.0, 0, 0) * Box(buyuk, buyuk, buyuk)                # üstü kiriş yüzünde
            lim = lim - Pos(0, 0, kot + buyuk / 2.0) * Box(buyuk, buyuk, buyuk)          # döşeme kotunda biter
            limonlar.append(self.ekle(f"{ad}_LIMON_{yan}", lim, f"Merdiven limonu lama {lim_h:.0f}x{lim_t:.0f}", "profil",
                                      boy=round(L), renk=RENK["sase"]))
            # taban plakası: limonun yere değdiği izin altında
            iz = [p_ for p_ in [limonlar[-1]]][0]
            ki = _kutusu(iz)
            u0_, u1_ = sorted([abs(ki[e] - yuz), abs(ki[e + 3] - yuz)])
            boy_tp = (lim_h / math.sin(math.radians(aci))) + 60.0
            parcalar.append(self.ekle(f"{ad}_TABAN_{yan}", P(u1_ - boy_tp / 2.0 + 30.0, v, TP / 2.0) * kutu_(boy_tp, 120.0, TP),
                                      "Limon taban plakası 120x10, 2xØ14 dübel", "sac", renk=RENK["sac"], kaynak=f"{ad}_LIMON"))
        for i in range(1, n):
            u_on = (n - i) * g
            parcalar.append(self.ekle(f"{ad}_BASAMAK_{i}", P(u_on + (g + 25.0) / 2.0 - 25.0, 0.0, i * r - 2.5) * kutu_(g + 25.0, W, 5.0),
                                      f"Basamak damalı sac {W:.0f}x{g + 25:.0f}x5 (köşebentle limona kaynaklı)", "sac",
                                      renk=(0.6, 0.62, 0.65), yuzey="galvaniz", kaynak=f"{ad}_LIMON"))
        if korkuluk:
            for yan, v in (("SAG", W / 2.0 + lim_t + 20.0), ("SOL", -(W / 2.0 + lim_t + 20.0))):
                u_k = (u_son - 300.0) / 2.0
                kup = self.ekle(f"{ad}_KUPESTE_{yan}", P(u_k, v, burun_z(u_k) + 900.0 + 20.0) * kutu_(u_son / cos, 40.0, 40.0, egim=True)
                                - P(-buyuk / 2.0, 0, 0) * Box(buyuk, buyuk, buyuk),
                                "Merdiven küpeştesi kutu profil 40x40x2", "profil", renk=RENK["sac"], kaynak="*")
                adim = max(1, round(1200.0 / g))
                for jj, i in enumerate(range(1, n, adim), start=1):
                    u = (n - i) * g + g / 2.0
                    z0 = max(burun_z(u) + 50.0 - lim_h / cos + 20.0, TP + 1.0)
                    z1 = burun_z(u) + 900.0 + 80.0
                    d = P(u, v, (z0 + z1) / 2.0) * Box(*([40.0, 40.0] if True else [0, 0]), z1 - z0)
                    d = d - kup.sekil
                    parcalar.append(self.ekle(f"{ad}_DIREK_{yan}_{jj}", d, "Merdiven korkuluk direği kutu profil 40x40x2", "profil",
                                              renk=RENK["sac"], kaynak="*"))
                parcalar.append(kup)
        return limonlar + parcalar

    for f in (doseme, merdiven):
        setattr(m, f.__name__, f)


def _hesap_ek(self, eleman, kesit, sonuc, aciklama):
    if not hasattr(self, "hesaplar"):
        self.hesaplar = []
    self.hesaplar.append(dict(eleman=eleman, kesit=kesit, gecti=bool(sonuc.get("gecti")), kullanim=sonuc.get("kullanim"),
                              aciklama=aciklama))


def _kiris_arasi(self, ad, kesit_ad, a, b, kot_alt):
    """İki dik parça arasına yapısal profil (yapisal kataloğundan); kot_alt: profil alt yüzü."""
    from . import yapisal as YS
    ka, kb = _kutusu(a), _kutusu(b)
    dx = max(kb[0] - ka[3], ka[0] - kb[3])
    dy = max(kb[1] - ka[4], ka[1] - kb[4])
    o = YS.ozellik(kesit_ad)
    if dx >= dy:
        boy = dx
        x = (min(ka[3], kb[3]) + max(ka[0], kb[0])) / 2.0
        y = ((ka[1] + ka[4]) + (kb[1] + kb[4])) / 4.0
        eks = "x"
    else:
        boy = dy
        y = (min(ka[4], kb[4]) + max(ka[1], kb[1])) / 2.0
        x = ((ka[0] + ka[3]) + (kb[0] + kb[3])) / 4.0
        eks = "y"
    return self.ekle(ad, YS.kati(kesit_ad, boy, eks), f"Kiriş {kesit_ad}, L={boy:.0f}", "profil", yer=Pos(x, y, kot_alt + o["h"] / 2.0),
                     boy=round(boy), kutle=o["kgm"] * boy / 1000.0, renk=RENK["sase"], kaynak="*")


_ekle_platform(Makine)


def _ekle_korkuluk(m):
    def korkuluk(self, ad, doseme_sac, kenarlar=("+x", "-x", "+y", "-y"), acikliklar=(), yukseklik=1100.0, aralik=1500.0):
        """Döşeme kenarına çepeçevre korkuluk (EN ISO 14122-3): direk, üst küpeşte (1100 mm), ara küpeşte, 100 mm topuk sacı.
        acikliklar: [(kenar, merkez, genişlik)] ör. [("+x", 0, 900)] merdiven girişi; merkez kenar ortasına göre mm."""
        k = _kutusu(doseme_sac)
        z0 = k[5]
        a = 40.0
        cikti = []
        for ke in kenarlar:
            e = 0 if ke[1] == "x" else 1                      # kenar hangi eksene dik
            isaret = 1.0 if ke[0] == "+" else -1.0
            hat = (k[e + 3] - a / 2.0) if isaret > 0 else (k[e] + a / 2.0)      # direk ekseni (kenardan içeri)
            t0, t1 = k[1 - e] + a / 2.0, k[1 - e + 3] - a / 2.0                 # kenar boyunca
            if e == 1:                                         # köşe direklerini x kenarları alır, y kenarları içeriden başlar
                t0, t1 = t0 + a, t1 - a
            orta = (k[1 - e] + k[1 - e + 3]) / 2.0
            parcalar_ = [(t0, t1)]
            for (ak, am, ag) in acikliklar:
                if ak != ke:
                    continue
                yeni = []
                for (p0, p1) in parcalar_:
                    b0, b1 = orta + am - ag / 2.0, orta + am + ag / 2.0
                    if b1 <= p0 or b0 >= p1:
                        yeni.append((p0, p1))
                        continue
                    if b0 - a / 2.0 > p0 + a:
                        yeni.append((p0, b0 - a / 2.0))
                    if b1 + a / 2.0 < p1 - a:
                        yeni.append((b1 + a / 2.0, p1))
                parcalar_ = yeni
            for si, (p0, p1) in enumerate(parcalar_, start=1):
                n = max(1, math.ceil((p1 - p0) / aralik))
                ts = [p0 + (p1 - p0) * j / n for j in range(n + 1)]

                def yer(t, z):
                    p = [0.0, 0.0, z]
                    p[e], p[1 - e] = hat, t
                    return Pos(*p)

                def kutu_(boy_t, dz):
                    o = [a, a, dz]
                    o[1 - e] = boy_t
                    return Box(*o)

                for j, t in enumerate(ts, start=1):
                    cikti.append(self.ekle(f"{ad}_{ke}_{si}_DIREK_{j}", yer(t, z0 + (yukseklik - a) / 2.0) * Box(a, a, yukseklik - a),
                                           "Korkuluk direği kutu profil 40x40x2", "profil", renk=RENK["sac"], kaynak="*"))
                L = (ts[-1] - ts[0]) + a
                cikti.append(self.ekle(f"{ad}_{ke}_{si}_UST", yer((ts[0] + ts[-1]) / 2.0, z0 + yukseklik - a / 2.0) * kutu_(L, a),
                                       f"Korkuluk üst küpeşte kutu profil 40x40x2, L={L:.0f}", "profil", renk=RENK["sac"], kaynak="*"))
                for j in range(len(ts) - 1):
                    bos = ts[j + 1] - ts[j] - a
                    tm = (ts[j] + ts[j + 1]) / 2.0
                    cikti.append(self.ekle(f"{ad}_{ke}_{si}_ARA_{j + 1}", yer(tm, z0 + 500.0) * kutu_(bos, a),
                                           f"Korkuluk ara küpeşte 40x40x2, L={bos:.0f}", "profil", renk=RENK["sac"], kaynak="*"))
                    o = [3.0, 3.0, 100.0]
                    o[1 - e] = bos
                    p = [0.0, 0.0, z0 + 50.0]
                    p[e], p[1 - e] = hat + isaret * (a / 2.0 - 1.5), tm
                    cikti.append(self.ekle(f"{ad}_{ke}_{si}_TOPUK_{j + 1}", Pos(*p) * Box(*o), f"Topuk sacı 100x3, L={bos:.0f}",
                                           "sac", renk=RENK["sac"], kaynak="*"))
        return cikti

    setattr(m, "korkuluk", korkuluk)


_ekle_korkuluk(Makine)


# ================================================================ hesap tutmazsa: seçenekleri hesapla, kullanıcıya sor
# Bir hesap tutmadığında sistem kendi kafasına göre büyütmez; uygulanabilir çözümleri sonuçlarıyla hesaplar ve kullanıcıya
# şıklı soru olarak sunar. Seçilen şık tarif yazarına kesin karar olarak gider.

def _secenekli(self, eleman, kesit, aciklama, soru, secenekler):
    if not hasattr(self, "hesaplar"):
        self.hesaplar = []
    self.hesaplar.append(dict(eleman=eleman, kesit=kesit, gecti=False, kullanim=None, aciklama=aciklama,
                              soru=soru, secenekler=secenekler))


def _ekle_secenek(m):
    from . import rulman as R
    from . import yapisal as YS

    eski_rulman = m.rulman_yatakla
    eski_yuk = m.yuk
    eski_dikme = m.dikme_yuku

    def rulman_yatakla(self, ad, mil, duvar, yuk=0.0, eksenel=0.0, devir=100.0, omur=20000.0, tur="sabit_bilyali"):
        try:
            return eski_rulman(self, ad, mil, duvar, yuk=yuk, eksenel=eksenel, devir=devir, omur=omur, tur=tur)
        except ValueError as hata:
            _, d, _, _ = _mil_ekseni(mil)
            sec = []
            for t in ("konik", "silindirik", "oynak"):
                try:
                    s_, r_, L_ = R.sec(round(d), Fr=yuk, Fa=eksenel, devir=devir, omur=omur, tur=t)
                    sec.append(dict(etiket=f"Makaralı rulman kullan ({r_['ad']})", oneri=not sec,
                                    aciklama=f"Aynı milde {R.katalog()[s_]['tur']} rulman {min(L_, 1e6):.0f} saat dayanır; biraz pahalıdır.",
                                    karar=f"{ad}: rulman türü {t}"))
                    break
                except ValueError:
                    continue
            for d2 in sorted({r["d"] for s_ in R.TUR_SERI[tur] for r in R.satirlar(s_) if "/" not in r["ad"]}):
                if d2 <= d:
                    continue
                try:
                    s_, r_, L_ = R.sec(d2, Fr=yuk, Fa=eksenel, devir=devir, omur=omur, tur=tur)
                    sec.append(dict(etiket=f"Mili Ø{d2:g} mm'ye büyüt ({r_['ad']})", oneri=not sec,
                                    aciklama=f"Daha kalın mil ve {r_['ad']} rulman istenen ömrü verir; mile bağlı parçalar da büyür.",
                                    karar=f"{ad}: mil çapı Ø{d2:g}"))
                    break
                except ValueError:
                    continue
            en_iyi = max((L for s_ in R.TUR_SERI[tur] for r in R.satirlar(s_) if abs(r["d"] - d) < 0.5
                          for L in [R.omur_saat(r, s_, yuk if eksenel <= 0.3 * yuk else 0.56 * yuk + 1.5 * eksenel, devir)]), default=0)
            if en_iyi:
                sec.append(dict(etiket=f"Daha kısa ömrü kabul et (~{en_iyi:.0f} saat)", oneri=False,
                                aciklama=f"Günde 8 saat çalışmada yaklaşık {en_iyi / 2000:.1f} yıl.",
                                karar=f"{ad}: ömür {int(en_iyi * 0.95)} saat kabul"))
            _secenekli(self, f"{ad} (rulman)", "—", str(hata),
                       f"Ø{d:g} mildeki rulman bu yükte ({yuk:.0f} N, {devir:.0f} d/dk) istenen {omur:.0f} saat dayanmıyor. Ne yapalım?", sec)
            return None

    def yuk(self, parca, kg, dagilim="yayili", uc="basit"):
        s = eski_yuk(self, parca, kg, dagilim=dagilim, uc=uc)
        if not s or s.get("gecti"):
            return s
        h = self.hesaplar[-1]
        ad = h["kesit"]
        k = _kutusu(parca)
        L = max(k[3] - k[0], k[4] - k[1])
        F = kg * 9.81
        sec = []
        aile = YS.aile(ad)
        for aday in YS.sirali(aile):
            if YS.ozellik(aday)["kgm"] <= YS.ozellik(ad)["kgm"]:
                continue
            s2 = (YS.kiris_denetle(aday, L, F / L, uc=uc, sehim_orani=200) if dagilim == "yayili"
                  else YS.kiris_denetle(aday, L, 0, uc=uc, P=F, sehim_orani=200))
            if s2["gecti"]:
                fark = (YS.ozellik(aday)["kgm"] - YS.ozellik(ad)["kgm"]) * L / 1000.0
                sec.append(dict(etiket=f"Daha güçlü profil: {aday}", oneri=True,
                                aciklama=f"Sorun çözülür, yapı yaklaşık {fark:.0f} kg ağırlaşır.", karar=f"{parca.ad}: kesit {aday}"))
                break
        if uc == "basit":
            s3 = YS.kiris_denetle(ad, L / 2.0, F / L, sehim_orani=200)
            if s3["gecti"]:
                sec.append(dict(etiket="Ortaya bir destek (kolon) ekle", oneri=not sec,
                                aciklama="Profil aynı kalır; açıklık ikiye bölünür ama altta bir kolon daha olur.",
                                karar=f"{parca.ad}: ortasına destek kolonu"))
        lo, hi = 0.0, kg
        for _ in range(25):
            mid = (lo + hi) / 2.0
            s4 = (YS.kiris_denetle(ad, L, mid * 9.81 / L, uc=uc, sehim_orani=200) if dagilim == "yayili"
                  else YS.kiris_denetle(ad, L, 0, uc=uc, P=mid * 9.81, sehim_orani=200))
            lo, hi = (mid, hi) if s4["gecti"] else (lo, mid)
        if lo > 1:
            sec.append(dict(etiket=f"Yükü azalt (en fazla {lo:.0f} kg)", oneri=False,
                            aciklama="Yapı değişmez; kullanımda bu sınır aşılmamalı.", karar=f"{parca.ad}: yük {lo:.0f} kg ile sınırlı"))
        h.update(soru=f"{parca.ad} ({ad}, {L / 1000:.1f} m) {kg:g} kg yükte çok zorlanıyor ya da esniyor. Ne yapalım?", secenekler=sec)
        return s

    def dikme_yuku(self, parca, kg, burkulma_boyu=None, konsol=False):
        s = eski_dikme(self, parca, kg, burkulma_boyu=burkulma_boyu, konsol=konsol)
        if not s or s.get("gecti"):
            return s
        h = self.hesaplar[-1]
        ad = h["kesit"]
        k = _kutusu(parca)
        H = k[5] - k[2]
        Lk = burkulma_boyu or (2 * H if konsol else H)
        sec = []
        for aday in YS.sirali(YS.aile(ad)):
            if YS.ozellik(aday)["kgm"] <= YS.ozellik(ad)["kgm"]:
                continue
            if YS.kolon_denetle(aday, Lk, kg * 9.81)["gecti"]:
                sec.append(dict(etiket=f"Daha güçlü dikme: {aday}", oneri=True, aciklama="Sorun çözülür, biraz ağırlaşır.",
                                karar=f"{parca.ad}: kesit {aday}"))
                break
        if YS.kolon_denetle(ad, Lk / 2.0, kg * 9.81)["gecti"]:
            sec.append(dict(etiket="Dikmeleri ortadan çapraz/kuşakla bağla", oneri=not sec,
                            aciklama="Profil aynı kalır; burkulma boyu yarıya iner.", karar=f"{parca.ad}: ortadan yatay bağlantı"))
        h.update(soru=f"{parca.ad} ({ad}) {kg:g} kg yükte burkulma tehlikesi taşıyor. Ne yapalım?", secenekler=sec)
        return s

    for f in (rulman_yatakla, yuk, dikme_yuku):
        setattr(m, f.__name__, f)


_ekle_secenek(Makine)


# ================================================================ tonoz (kemerli) çatı: kemer kiriş, kemer boyunca aşık, kavisli kaplama
def _ekle_tonoz(m):
    from build123d import Plane, Pos, Rot, ThreePointArc, Vector, sweep
    from . import yapisal as YS

    def _yay(c, R, a0, a1):
        """XZ düzleminde merkezi c=(x, z), yarıçapı R, a0..a1 (derece, +x'ten) yay."""
        def p(a):
            return Vector(c[0] + R * math.cos(math.radians(a)), 0, c[1] + R * math.sin(math.radians(a)))
        return ThreePointArc(p(a0), p((a0 + a1) / 2.0), p(a1))

    def kemer_kiris(self, ad, kolon_a, kolon_b, sehim, kesit="hesapla", aile="IPE", yuk_genisligi=None, tanim="Kemer kiriş",
                    tasma=0.0):
        """İki kolon başını birleştiren dairesel kemer kiriş (tonoz kiriş). sehim: kemerin orta yüksekliği (kiriş ekseni,
        uçlara göre). Kesit 'hesapla' ise yayılı çatı yükünden basit kiriş gibi seçilir (kemer etkisi güvenli yanda ihmal)."""
        ka, kb = _kutusu(kolon_a), _kutusu(kolon_b)
        ca = ((ka[0] + ka[3]) / 2.0, (ka[1] + ka[4]) / 2.0)
        cb = ((kb[0] + kb[3]) / 2.0, (kb[1] + kb[4]) / 2.0)
        eksen = "x" if abs(cb[0] - ca[0]) >= abs(cb[1] - ca[1]) else "y"
        L = abs(cb[0] - ca[0]) if eksen == "x" else abs(cb[1] - ca[1])
        basliklar = [getattr(self, "_baslik", {}).get(k.ad) for k in (kolon_a, kolon_b)]
        z0 = max([ka[5], kb[5]] + [_kutusu(p)[5] for p in basliklar if p is not None])
        if kesit == "hesapla":
            cati, aks_ = getattr(self, "_cati", None), getattr(self, "_aks", None)
            if yuk_genisligi is None and cati and aks_:
                hat = len({round(p[1]) for p in aks_}) if eksen == "x" else len({round(p[0]) for p in aks_})
                yuk_genisligi = (cati[1] if eksen == "x" else cati[0]) / max(hat, 1)
            q = YS.cati_yuku() * 1e-3 * (yuk_genisligi or 4000.0)
            kesit, sonuc = YS.kiris_sec(aile, L, q)
            kesit = kesit or YS.sirali(aile)[-1]
            if not hasattr(self, "hesaplar"):
                self.hesaplar = []
            self.hesaplar.append(dict(eleman=f"{ad} (kemer kiriş)", kesit=kesit, gecti=bool(sonuc.get("gecti")), kullanim=sonuc.get("kullanim"),
                                      aciklama=f"açıklık {L / 1000:.2f} m, sehim {sehim:.0f} mm, yük genişliği {(yuk_genisligi or 4000) / 1000:.1f} m"))
        o = YS.ozellik(kesit)
        h = o["h"]
        R = (L * L / 4.0 + sehim * sehim) / (2.0 * sehim)                 # kiriş ekseninin yarıçapı
        a = math.degrees(math.asin((L / 2.0) / R))
        bw = max(ka[3] - ka[0], ka[4] - ka[1]) / 2.0
        uc = L / 2.0 + max(tasma, bw)                            # kemerin yatay yarı boyu (taşma dahil)
        a_uz = math.degrees(math.asin(min(0.99, (uc + 2 * h) / R)))
        yol = _yay((0.0, z0 + h / 2.0 + sehim - R), R, 90 + a_uz, 90 - a_uz)
        profil = Plane(origin=yol @ 0, x_dir=(0, 1, 0), z_dir=yol % 0) * YS.kesit(kesit)
        kati = sweep(profil, path=yol)
        dev = 10 * (L + R)
        # kolon başlarında yatay oturma yüzü: yalnız kolon izinin altı kesilir; taşan uçlar serbest kalır
        for isaret in (-1, 1):
            kati = kati - Pos(isaret * L / 2.0, 0, z0 - dev / 2.0) * Box(2 * bw + 2.0, dev, dev)
            kati = kati - Pos(isaret * (uc + dev / 2.0), 0, 0) * Box(dev, dev, dev)      # uçlar düşey kesilir
        if tasma > bw:                                            # taşmada kemer kolon altına inmesin: oturma kotunun altı kesilir
            kati = kati - Pos(0, 0, z0 - dev / 2.0) * Box(2 * (L / 2.0 - bw), dev, dev)
        if eksen == "y":
            kati = Rot(0, 0, 90) * kati
        orta = ((ca[0] + cb[0]) / 2.0, (ca[1] + cb[1]) / 2.0)
        kati = Pos(orta[0], orta[1], 0) * kati
        a_top = math.degrees(math.asin(min(0.99, uc / R)))
        uzun = math.radians(2 * a_top) * R
        p = self.ekle(ad, kati, f"{tanim} {kesit}, açınım L={uzun:.0f}, R={R:.0f}", "profil", boy=round(uzun),
                      kutle=o["kgm"] * uzun / 1000.0, renk=RENK["sase"])
        p._kemer = dict(eksen=eksen, orta=orta, R=R, a=a_top, merkez_z=z0 + h / 2.0 + sehim - R, h=h, L=L)
        return p

    def kemer_asiklari(self, on_ek, kemer_a, kemer_b, aralik=1000.0, kesit="hesapla", aile="KUTU", tasma=0.0):
        """İki paralel kemer kirişin üstüne, kemer boyunca eşit aralıklı aşıklar; her aşık kemerin üst yüzüne teğet oturur."""
        ka = kemer_a._kemer
        kb = _kutusu(kemer_b)
        kk = _kutusu(kemer_a)
        e = ka["eksen"]
        dik = (kb[1] + kb[4]) / 2.0 - ka["orta"][1] if e == "x" else (kb[0] + kb[3]) / 2.0 - ka["orta"][0]
        aciklik = abs(dik)
        if kesit == "hesapla":
            kesit, sonuc = YS.kiris_sec(aile, aciklik, YS.cati_yuku() * 1e-3 * aralik)
            kesit = kesit or YS.sirali(aile)[-1]
            if not hasattr(self, "hesaplar"):
                self.hesaplar = []
            self.hesaplar.append(dict(eleman=f"{on_ek} (aşık)", kesit=kesit, gecti=bool(sonuc.get("gecti")), kullanim=sonuc.get("kullanim"),
                                      aciklama=f"açıklık {aciklik / 1000:.2f} m, kemer boyunca aralık ≤ {aralik:.0f} mm"))
        o = YS.ozellik(kesit)
        Rd = ka["R"] + ka["h"] / 2.0 + o["h"] / 2.0                       # aşık ekseninin yarıçapı (kemer üst yüzü + yarım aşık)
        yay = math.radians(2 * ka["a"]) * (ka["R"] + ka["h"] / 2.0)
        n = max(2, math.ceil(yay / aralik) + 1)
        boy = aciklik + 2 * tasma                    # kemer eksenleri arası: komşu açıklığın aşığıyla uç uca birleşir
        cikti = []
        for i in range(n):
            t = -ka["a"] + 2 * ka["a"] * i / (n - 1)
            # kemerin ucu düşey kesik: en dış aşığın dış kenarı kemer üst yüzünün bittiği yatay konumu (uc) geçmesin
            Rt = ka["R"] + ka["h"] / 2.0
            uc = ka["R"] * math.sin(math.radians(ka["a"]))
            t_son = math.degrees(math.asin(min(0.999, (uc - o["b"] / 2.0 - 2.0) / Rt)))
            t = max(-t_son, min(t_son, t))
            u = Rd * math.sin(math.radians(t))
            z = ka["merkez_z"] + Rd * math.cos(math.radians(t))
            kati = YS.kati(kesit, boy, "y" if e == "x" else "x")
            if e == "x":
                kati = Pos(ka["orta"][0] + u, ka["orta"][1] + dik / 2.0, z) * Rot(0, t, 0) * kati
            else:
                kati = Pos(ka["orta"][0] + dik / 2.0, ka["orta"][1] + u, z) * Rot(-t, 0, 0) * kati
            cikti.append(self.ekle(f"{on_ek}_{i + 1}", kati, f"Tonoz aşığı {kesit}, L={boy:.0f}", "profil", boy=round(boy),
                                   kutle=o["kgm"] * boy / 1000.0, renk=RENK["sase"]))
        v0 = (ka["orta"][1] if e == "x" else ka["orta"][0]) + min(0.0, dik) - tasma
        onceki = getattr(self, "_tonoz", None)
        alt, ust = v0, v0 + boy
        if onceki and onceki["e"] == e:                     # birden çok açıklık: kaplama hepsini örter
            alt, ust = min(alt, onceki["alt"]), max(ust, onceki["ust"])
        self._tonoz = dict(e=e, orta=ka["orta"], merkez_z=ka["merkez_z"], R_ust=Rd + o["h"] / 2.0, a=ka["a"], alt=alt, ust=ust,
                           b_asik=o["b"])
        return cikti

    def kemer_kaplama(self, ad, kalinlik=0.7, tanim="Tonoz kaplaması trapez sac"):
        """Kemer aşıklarının üstünü saran kavisli kaplama."""
        t = self._tonoz
        R = t["R_ust"]
        # aşığın düz üst yüzü kemere teğettir; kenarları yayın biraz dışına taşar: kaplama 0,3 mm yukarıda
        # düz aşık üstünün kenarı yaydan (b/2)²/2R kadar dışarı çıkar: kaplama o kadar + 0,3 mm yukarıda
        pay = (t.get("b_asik", 120.0) / 2.0) ** 2 / (2.0 * R) + 0.3
        a_k = t["a"] + math.degrees(20.0 / R)                    # uçta 20 mm saçak: en dış aşığın köşesi kaplamanın altında kalır
        yol = _yay((0.0, t["merkez_z"]), R + pay + kalinlik / 2.0, 90 + a_k, 90 - a_k)
        from build123d import Rectangle
        boy = t["ust"] - t["alt"]
        profil = Plane(origin=yol @ 0, x_dir=(0, 1, 0), z_dir=yol % 0) * Rectangle(boy, kalinlik)
        kati = sweep(profil, path=yol)
        if t["e"] == "y":
            kati = Rot(0, 0, 90) * kati
        vm = (t["alt"] + t["ust"]) / 2.0
        orta = (t["orta"][0], vm) if t["e"] == "x" else (vm, t["orta"][1])
        uzun = math.radians(2 * a_k) * R
        return self.ekle(ad, Pos(orta[0], orta[1], 0) * kati, f"{tanim} {kalinlik:g} mm, açınım {uzun / 1000:.2f} x {boy / 1000:.2f} m",
                         "sac", renk=(0.62, 0.64, 0.68), yuzey="galvaniz", lazer=False)

    for f in (kemer_kiris, kemer_asiklari, kemer_kaplama):
        setattr(m, f.__name__, f)


_ekle_tonoz(Makine)
