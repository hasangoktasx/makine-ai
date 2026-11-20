"""Ürün ailesi paketi: kaynaklı çelik çalışma masası / tezgâh.

Girdi ihtiyaçtır: tabla boyu, eni, yüksekliği ve üstüne konacak yük (düzgün yayılı).

Düzen: kutu profilden ayaklar; ayakların üst ucunda aralarına kaynaklı çevre kuşağı; tablanın altında en fazla
600 mm arayla enine kayıtlar; altta, ayakların arasında enine bağlantılar ve onları birleştiren boyuna kayıt;
ayak altlarında zemine dübellenen taban plakaları; üstte çevreden 20 mm taşan tabla sacı.

Bu aile cekirdek/yapi.py kurucusuyla yazılmıştır: yeni bir ürün ailesinin ne kadar kısa olabildiğinin örneğidir.
"""
import math

from build123d import Pos

from cekirdek import cumle as C
from cekirdek import katalog as K
from cekirdek import yapi as Y

AD = "Çelik çalışma masası"
ACIKLAMA = "Kaynaklı kutu profil şaseli, sac tablalı çalışma masası ya da tezgâh; taşıyacağı yüke göre boyutlanır."
ORNEK = "2000x800 mm, 850 mm yüksekliğinde çelik çalışma masası, üstünde 600 kg yük taşıyacak."
ANAHTAR = [r"masa", r"tezg[aâ]h", r"sehpa", r"çalışma masası", r"montaj masası"]
ALANLAR = {
    "boy_mm": dict(ad="Tabla boyu", birim="mm", alt=500, ust=4000, zorunlu=True, sinif="uzunluk", soz=r"boy|uzun"),
    "en_mm": dict(ad="Tabla eni", birim="mm", alt=400, ust=1500, zorunlu=True, sinif="uzunluk", soz=r"en\b|eninde|geniş|derin"),
    "yukseklik_mm": dict(ad="Tabla yüksekliği", birim="mm", alt=400, ust=1200, zorunlu=False, varsayilan=850,
                         sinif="uzunluk", soz=r"yüksek"),
    "yuk_kg": dict(ad="Taşınacak yük (yayılı)", birim="kg", alt=50, ust=5000, zorunlu=True, sinif="kutle"),
}

TASMA = 30.0            # tablanın şaseden her yanda taşması
AZAMI_KAYIT = 600.0     # tabla altı kayıtların en büyük aralığı
ALT_KOT = 150.0         # alt bağlantıların zeminden yüksekliği (eksen)
TABAN_KAL = 8.0
SAC_SIRA = [3.0, 4.0, 5.0, 6.0, 8.0, 10.0]
PROFIL_SIRA = ["40x40x2", "60x60x3", "80x80x3", "80x80x4", "100x100x4"]
DINAMIK = 1.5           # yükün konurken yaptığı darbe için katsayı

VARSAYIMLAR = [
    "Yük tablaya düzgün yayılı kabul edildi; tek noktaya konan ağır yük için ayrıca denetlenmelidir.",
    f"Yük konurken oluşan darbe için {DINAMIK:g} katsayısı alındı. Çelik S235.",
    "Kuşak ve kayıtlar basit mesnetli kiriş, tabla kayıtlar arasında tek yönlü şerit olarak hesaplandı.",
    "Kaynak dikişleri modele çizilmedi; bütün birleşimler çepeçevre köşe kaynağıdır.",
]


def _d(kod, ad, deger, sinir, gecti, aciklama=""):
    return dict(kod=kod, ad=ad, deger=deger, sinir=sinir, sonuc="GEÇTİ" if gecti else "KALDI", aciklama=aciklama)


def cumle_coz(cumle, mevcut=None):
    """"2000x800" gibi çarpımlı ölçü boy ve endir (üçüncü sayı varsa yükseklik); gerisi genel alan çıkarıcıyla."""
    olcu, kalan = C.carpimli_olcu(cumle)
    v, notlar, artan = C.alan_cikar(kalan, ALANLAR)
    if olcu:
        if v["boy_mm"] is None and v["en_mm"] is None:
            v["boy_mm"], v["en_mm"] = max(olcu[:2]), min(olcu[:2])
        if len(olcu) > 2 and v["yukseklik_mm"] is None:
            v["yukseklik_mm"] = olcu[2]
    return v, notlar, artan


def istek_kur(v):
    return dict(boy=v["boy_mm"], en=v["en_mm"], yukseklik=v["yukseklik_mm"], yuk=v["yuk_kg"])


def sec(istek):
    """En hafif seçimden başlar; kalan her denetim için ilgili ölçüyü bir boy büyütür."""
    s = dict(profil=PROFIL_SIRA[0], sac=SAC_SIRA[0], ayak=4 if float(istek["boy"]) <= 2200 else 6)
    yukselt = dict(tabla_sehim="sac", tabla_gerilme="sac", kusak_sehim="profil", kusak_gerilme="profil",
                   kayit_gerilme="profil", ayak_burkulma="profil", ayak_narinlik="profil")
    siralar = dict(sac=SAC_SIRA, profil=PROFIL_SIRA)
    for _ in range(20):
        kalan = [d["kod"] for d in hesapla(istek, s)["denetimler"] if d["sonuc"] == "KALDI"]
        degisti = False
        for kod in kalan:
            a = yukselt.get(kod)
            if a and not degisti:
                i = siralar[a].index(s[a])
                if i + 1 < len(siralar[a]):
                    s[a], degisti = siralar[a][i + 1], True
        if not degisti:
            break
    return s


def secim_ozeti(s):
    return f"şase kutu profil {s['profil']}, tabla {s['sac']:g} mm sac, {s['ayak']} ayak"


def hesapla(istek, s):
    L, W, H, yuk = float(istek["boy"]), float(istek["en"]), float(istek["yukseklik"]), float(istek["yuk"])
    k = K.KUTU[s["profil"]]
    a, t, ts = k["a"], k["t"], float(s["sac"])
    den = []
    Ls, Ws = L - 2 * TASMA, W - 2 * TASMA                       # şasenin dış ölçüsü
    acik_say = s["ayak"] // 2 - 1                               # boyuna açıklık sayısı
    aciklik = (Ls - a) / acik_say                               # ayak eksenleri arası
    kayit_say = max(0, math.ceil(aciklik / AZAMI_KAYIT) - 1)    # her açıklıkta ara kayıt
    c = aciklik / (kayit_say + 1)                               # tablanın kayıtlar arası açıklığı
    F = yuk * K.G * DINAMIK                                     # N
    q_alan = F / (L * W)                                        # N/mm2
    i_profil, alan_profil = K.kutu_atalet(a, t)
    w_profil = i_profil / (a / 2.0)

    # Tabla: kayıtlar arasında 1 mm genişliğinde şerit
    sehim_t = 5 * q_alan * c**4 / (384 * K.E_CELIK * ts**3 / 12.0)
    ger_t = q_alan * c**2 / 8.0 / (ts**2 / 6.0)
    den.append(_d("tabla_sehim", f"Tabla sacı sehimi, {ts:g} mm (mm)", round(sehim_t, 2), f"≤ {c / 200.0:.2f}",
                  sehim_t <= c / 200.0, f"Kayıt aralığı {c:.0f} mm, yük {q_alan * 1e6 / K.G:.0f} kg/m² (darbe katsayılı)"))
    den.append(_d("tabla_gerilme", "Tabla sacı eğilme gerilmesi (MPa)", round(ger_t, 1), f"≤ {K.AKMA / 1.5:.0f}",
                  ger_t <= K.AKMA / 1.5))
    # Boyuna kuşak: yükün yarısı, ayaklar arasında
    q_kusak = F / 2.0 / Ls
    sehim_k = 5 * q_kusak * aciklik**4 / (384 * K.E_CELIK * i_profil)
    ger_k = q_kusak * aciklik**2 / 8.0 / w_profil
    den.append(_d("kusak_sehim", f"Boyuna kuşak sehimi {s['profil']} (mm)", round(sehim_k, 2), f"≤ {aciklik / 300.0:.2f}",
                  sehim_k <= aciklik / 300.0, f"Ayak açıklığı {aciklik:.0f} mm, basit mesnetli"))
    den.append(_d("kusak_gerilme", "Boyuna kuşak eğilme gerilmesi (MPa)", round(ger_k, 1), f"≤ {K.AKMA / 1.5:.0f}",
                  ger_k <= K.AKMA / 1.5))
    # Enine kayıt: c genişliğinde tabla şeridini taşır
    q_kayit = q_alan * c
    ger_y = q_kayit * (Ws - 2 * a) ** 2 / 8.0 / w_profil
    den.append(_d("kayit_gerilme", "Enine kayıt eğilme gerilmesi (MPa)", round(ger_y, 1), f"≤ {K.AKMA / 1.5:.0f}",
                  ger_y <= K.AKMA / 1.5, f"Kayıt boyu {Ws - 2 * a:.0f} mm"))
    # Ayak: alt bağlantılarla tutulu, K=1
    ayak_boy = H - ts - TABAN_KAL
    p = F / s["ayak"] * 1.5
    p_kr = math.pi**2 * K.E_CELIK * i_profil / ayak_boy**2
    narin = ayak_boy / math.sqrt(i_profil / alan_profil)
    den.append(_d("ayak_burkulma", f"Ayak burkulma emniyeti {s['profil']}", round(p_kr / p, 1), "≥ 3", p_kr / p >= 3,
                  f"Ayak yükü {p:.0f} N (eşit dağılmama için 1.5 kat)"))
    den.append(_d("ayak_narinlik", "Ayak narinliği", round(narin), "≤ 120", narin <= 120))
    den.append(_d("denge", "Yükseklik / en oranı", round(H / W, 2), "≤ 2", H / W <= 2.0, "Devrilmeye karşı"))
    return dict(L=L, W=W, H=H, yuk=yuk, a=a, t=t, ts=ts, Ls=Ls, Ws=Ws, acik_say=acik_say, aciklik=aciklik,
                kayit_say=kayit_say, kayit_aralik=c, ayak_boy=ayak_boy, sehim_tabla=sehim_t, sehim_kusak=sehim_k,
                denetimler=den)


def modelle(istek, s, h):
    L, W, a, ts, Ls, Ws = h["L"], h["W"], h["a"], h["ts"], h["Ls"], h["Ws"]
    ad_p, kgm = s["profil"], K.KUTU[s["profil"]]["kgm"]
    z_ust = TABAN_KAL + h["ayak_boy"]                              # şasenin üstü = tablanın altı
    xs = [-(Ls - a) / 2.0 + i * h["aciklik"] for i in range(h["acik_say"] + 1)]
    ys = (-(Ws - a) / 2.0, (Ws - a) / 2.0)
    m = Y.Makine(istek["ad"])

    def profil(ad, boy, eksen, yer, tanim):
        # Masa şasesi tek kaynaklı gövdedir: kuşak ve kayıtlar ayaklara (ve birbirine) kaynaklı
        kaynak = "" if ad.startswith("AYAK") else "*"
        return m.ekle(ad, Y.kutu_profil(ad_p, boy, eksen), f"Kutu profil {ad_p} {tanim}", "profil", yer=yer,
                      kutle=kgm * boy / 1000.0, renk=Y.RENK["sase"], boy=boy, kaynak=kaynak)

    with m.grup("Ayaklar"):
        kenar = a + 60.0
        for i, x in enumerate(xs, start=1):
            for y, ek in zip(ys, ("A", "B")):
                m.ekle(f"TABAN_{i}{ek}", Y.plaka(kenar, kenar, TABAN_KAL, [(a / 2 + 16, 0, 12.0), (-a / 2 - 16, 0, 12.0)]),
                       f"Taban plakası {kenar:g}x{kenar:g}x{TABAN_KAL:g}, 2xØ12", yer=Pos(x, y, TABAN_KAL / 2.0),
                       renk=Y.RENK["sac"])
                profil(f"AYAK_{i}{ek}", h["ayak_boy"], "z", Pos(x, y, TABAN_KAL), "ayak")
                for sx, uc in ((1, "1"), (-1, "2")):
                    m.ekle(f"DUBEL_{i}{ek}{uc}", Y.S.civata("M10", TABAN_KAL), "Dübel M10x80", "satinalma",
                           yer=Pos(x + sx * (a / 2 + 16), y, TABAN_KAL), kutle=0.05, renk=Y.RENK["civata"],
                           yuzey="galvaniz", donanim=True, fiyat="dubel")
    with m.grup("Şase"):
        zk = z_ust - a / 2.0                                       # üst kuşağın ekseni
        for i in range(h["acik_say"]):
            xm = (xs[i] + xs[i + 1]) / 2.0
            for y, ek in zip(ys, ("A", "B")):
                profil(f"KUSAK_BOYUNA_{i + 1}{ek}", h["aciklik"] - a, "x", Pos(xm, y, zk), "boyuna kuşak")
            for j in range(h["kayit_say"]):
                profil(f"KAYIT_{i + 1}_{j + 1}", Ws - 2 * a, "y", Pos(xs[i] + (j + 1) * h["kayit_aralik"], 0, zk), "tabla kaydı")
        for i, x in enumerate(xs, start=1):
            profil(f"KUSAK_ENINE_{i}", Ws - 2 * a, "y", Pos(x, 0, zk), "enine kuşak")
            profil(f"ALT_BAG_{i}", Ws - 2 * a, "y", Pos(x, 0, ALT_KOT), "alt enine bağlantı")
        for i in range(h["acik_say"]):
            profil(f"ALT_BOYUNA_{i + 1}", h["aciklik"] - a, "x", Pos((xs[i] + xs[i + 1]) / 2.0, 0, ALT_KOT), "alt boyuna kayıt")
    with m.grup("Tabla"):
        m.ekle("TABLA", Y.plaka(L, W, ts), f"Tabla sacı {L:g}x{W:g}x{ts:g}", yer=Pos(0, 0, z_ust + ts / 2.0),
               renk=Y.RENK["sac"], yuzey="celik")
    m.tasi(Pos(L / 2.0, 0, 0))                                     # çizim kökeni tablanın sol kenarında
    return m.parcalar


def olcu_denetimi(istek, h, parcalar):
    b = next(p for p in parcalar if p.ad == "TABLA").sekil.bounding_box()
    return [
        _d("olcu_kot", "Modelden ölçülen tabla üst kotu (mm)", round(b.max.Z, 2), f"= {h['H']:g}", abs(b.max.Z - h["H"]) < 0.05),
        _d("olcu_tabla", "Modelden ölçülen tabla boyu × eni (mm)", f"{b.max.X - b.min.X:.1f} × {b.max.Y - b.min.Y:.1f}",
           f"= {h['L']:g} × {h['W']:g}", abs(b.max.X - b.min.X - h["L"]) < 0.05 and abs(b.max.Y - b.min.Y - h["W"]) < 0.05),
    ]


def rapor_ozeti(istek, s, h):
    return [
        ["Tabla", f"{h['L']:g} × {h['W']:g} mm, {h['ts']:g} mm sac, üst kotu {h['H']:g} mm"],
        ["Şase", f"kutu profil {s['profil']}, {s['ayak']} ayak, ayak açıklığı {h['aciklik']:.0f} mm"],
        ["Tabla altı kayıt", f"{h['kayit_say'] * h['acik_say']} adet, aralık {h['kayit_aralik']:.0f} mm"],
        ["Tasarım yükü", f"{h['yuk']:g} kg yayılı (darbe katsayısı {DINAMIK:g})"],
        ["Sehim", f"tabla {h['sehim_tabla']:.2f} mm, boyuna kuşak {h['sehim_kusak']:.2f} mm"],
    ]


def resim_bilgisi(istek, s, h):
    x0 = TASMA + h["a"] / 2.0
    eksenler = [x0 + i * h["aciklik"] for i in range(h["acik_say"] + 1)]
    return dict(urun=AD, istasyonlar=eksenler, kot=h["H"], boy=h["L"], faydali_genislik=h["W"],
                detay=dict(x=(-60.0, 540.0), z=(h["H"] - 330.0, h["H"] + 60.0),
                           olcu=(0.0, x0, h["H"], f"{x0:g}")),
                ust_not=f"şase kutu profil {s['profil']}", ozellikler=[tuple(x) for x in rapor_ozeti(istek, s, h)])


def kesim_notlari(istek, s, h):
    return [f"Tabla sacı şaseden her yanda {TASMA:g} mm taşar.",
            "Ayaklar boydan boya; kuşak ve kayıtlar ayakların arasına alın kaynağıyla bağlanır.",
            f"Alt bağlantıların ekseni zeminden {ALT_KOT:g} mm yukarıdadır."]
