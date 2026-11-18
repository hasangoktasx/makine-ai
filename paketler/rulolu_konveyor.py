"""Ürün ailesi paketi: zincir tahrikli rulolu konveyör (birim yük: koli, kasa).

Girdi ölçü değil ihtiyaçtır: boy, faydalı genişlik, taşıma yüksekliği, yük ve
kapasite. Paket üç iş yapar:
  hesapla  -> mühendislik hesabı ve kural denetimleri
  modelle  -> parametrik 3B montaj
  duzelt   -> kalan denetimlere göre seçimi değiştirir
"""
import math

from build123d import Box, Cylinder, Plane, Polygon, Pos, extrude, mirror

from cekirdek import katalog as K
from cekirdek.parca import Parca

AD = "Rulolu konveyör"
G = K.G

# Tasarım sabitleri
YAN_BOSLUK = 5.0        # rulo ucu ile U profil gövdesi arası, mm
CIKINTI = 3.0           # rulonun şase üstünden taşması, mm
UC_PAYI = 150.0         # ilk/son ayak istasyonunun uçtan mesafesi, mm
AZAMI_ACIKLIK = 2000.0  # ayak istasyonları arası en büyük açıklık, mm
TABAN = (120.0, 120.0, 8.0)
BASLIK_KALINLIK = 6.0
TRAVERS = "40x40x2"
SURTUNME = 0.06         # zincir tahrikli rulolu hat için yuvarlanma + zincir direnci
VERIM = 0.80            # redüktör + zincir toplam verimi
SERVIS = 1.4            # servis katsayısı
SEHIM_ORANI = 500.0     # izin verilen sehim = açıklık / 500
YUK_BOSLUK = 50.0       # ardışık yükler arası boşluk, mm
BURULMA_IZIN = 40.0     # tahrik mili izin verilen kayma gerilmesi, MPa (kama kanallı çelik mil)

VARSAYIMLAR = [
    "Yükün alt yüzeyi düz ve rijit kabul edildi; yük altındaki ruloların üçte ikisinin taşıdığı varsayıldı.",
    f"Sürtünme katsayısı {SURTUNME}, toplam verim {VERIM}, servis katsayısı {SERVIS} alındı.",
    "Yan profiller ayak istasyonları arasında basit mesnetli kiriş olarak hesaplandı.",
    "Tahrik: mile geçmeli redüktör ve canlı milli tahrik rulosu. Yatak gövdeleri, zincir ve dişliler "
    "modele çizilmedi; malzeme listesinde yer alır.",
    "UPN kesiti köşe yuvarlamaları ve flanş eğimi olmadan modellendi; ağırlığı standart tablodan alındı.",
    "Motor ve redüktör ölçüleri yaklaşık değerlerdir; tedarikçi kataloğu ile doğrulanmalıdır.",
]

RENK_SASE = (0.20, 0.33, 0.52)
RENK_AYAK = (0.25, 0.27, 0.30)
RENK_RULO = (0.78, 0.80, 0.82)
RENK_MOTOR = (0.10, 0.45, 0.70)
RENK_REDUKTOR = (0.35, 0.37, 0.40)
RENK_SAC = (0.55, 0.57, 0.60)


def _d(kod, ad, deger, sinir, gecti, aciklama="", uyari=False):
    sonuc = "GEÇTİ" if gecti else ("UYARI" if uyari else "KALDI")
    return dict(kod=kod, ad=ad, deger=deger, sinir=sinir, sonuc=sonuc, aciklama=aciklama)


def ilk_secim(istek):
    """Yalnızca yüke bakarak en hafif başlangıç seçimi. Gerisini döngü düzeltir."""
    boy_yuk = istek["yuk"]["boy"]
    uygun = [p for p in K.ADIM if p <= boy_yuk / 3.0]
    if not uygun:
        raise ValueError("Yük boyu çok kısa: altında en az 3 rulo olacak adım bulunamadı.")
    return dict(rulo=0, adim=max(uygun), upn="UPN 80", ayak="60x60x3", aciklik=AZAMI_ACIKLIK)


def hesapla(istek, s):
    L, W, H = float(istek["boy"]), float(istek["genislik"]), float(istek["yukseklik"])
    yuk = istek["yuk"]
    m, lb, eb = float(yuk["kutle"]), float(yuk["boy"]), float(yuk["en"])
    egim = math.radians(float(istek.get("egim", 0)))
    r = K.RULO[s["rulo"]]
    d, ds = r["d"], r["mil"]
    p = s["adim"]
    u = K.UPN[s["upn"]]
    ayak = K.KUTU[s["ayak"]]
    den = []

    # --- Rulo yerleşimi
    n = int((L - d - 10) // p) + 1
    x0 = (L - (n - 1) * p) / 2.0
    alt_rulo = int(lb // p)
    den.append(_d("yuk_alti_rulo", "Yükün altındaki rulo sayısı", alt_rulo, "≥ 3", alt_rulo >= 3))
    den.append(_d("rulo_araligi", "Rulolar arası boşluk (mm)", round(p - d, 1), "≥ 10", p - d >= 10))
    asgari_d = 89 if m > 500 else 76 if m > 200 else 60 if m > 80 else 50
    den.append(_d("asgari_rulo", "Yük ağırlığına göre asgari rulo çapı (mm)", d, f"≥ {asgari_d}", d >= asgari_d,
                  "Uygulama kuralı: ağır birim yükte ince rulo kullanılmaz"))
    den.append(_d("yuk_genislik", "Yük eni faydalı genişliğe sığıyor (mm)", eb, f"≤ {W:g}", eb <= W))

    # --- Rulo kapasitesi: rulman + boru sehimi
    f_rulo = m * G / (alt_rulo * 2.0 / 3.0)            # ruloların 2/3'ü taşır kabulü
    kap_rulman = 2 * r["C0"] / 2.0                     # iki rulman, statik emniyet 2
    i_boru = math.pi * (d**4 - (d - 2 * r["et"]) ** 4) / 64.0
    kap_sehim = 384 * K.E_CELIK * i_boru * (W / 1000.0) / (5 * W**3)   # sehim ≤ W/1000
    kap = min(kap_rulman, kap_sehim)
    den.append(_d("rulo_kapasite", f"Rulo yükü {r['ad']} (N)", round(f_rulo), f"≤ {kap / 1.25:.0f}",
                  f_rulo * 1.25 <= kap, "Rulman C0 ve boru sehimi sınırı, 1.25 emniyet"))

    # --- Kütleler
    mil_boy = W + 2 * YAN_BOSLUK + 2 * u["tw"] + 24
    m_rulo = (math.pi * (d - r["et"]) * r["et"] * W + math.pi * ds**2 / 4 * mil_boy) * K.RHO_CELIK + 0.15
    yuk_adet = int(L // (lb + YUK_BOSLUK))
    m_yuk = yuk_adet * m
    m_rulolar = n * m_rulo

    # --- Hız ve kapasite
    kapasite = float(istek.get("kapasite", 0))
    v_gerek = kapasite * (lb + YUK_BOSLUK) / 1000.0 / 60.0       # m/dk
    if istek.get("hiz"):
        v = float(istek["hiz"])
    else:
        v = next((h for h in K.HIZ if h >= v_gerek * 1.2), K.HIZ[-1])
    n_rulo = v * 1000.0 / (math.pi * d)                          # d/dk
    oran = min(K.ORAN, key=lambda o: abs(K.MOTOR_DEVIR / o - n_rulo))
    v_gercek = K.MOTOR_DEVIR / oran * math.pi * d / 1000.0
    kap_gercek = v_gercek * 1000.0 * 60.0 / (lb + YUK_BOSLUK)
    if kapasite:
        den.append(_d("kapasite", "Gerçekleşen kapasite (adet/saat)", round(kap_gercek),
                      f"≥ {kapasite:g}", kap_gercek >= kapasite,
                      f"Redüktör oranı {oran:g}, hat hızı {v_gercek:.1f} m/dk"))

    # --- Tahrik
    f_surt = SURTUNME * G * (m_yuk * math.cos(egim) + m_rulolar)
    f_egim = m_yuk * G * math.sin(egim)
    f_ivme = (m_yuk + 0.5 * m_rulolar) * (v_gercek / 60.0) / 1.0     # 1 sn'de kalkış
    f_top = f_surt + f_egim + f_ivme
    p_mil = f_top * (v_gercek / 60.0) / 1000.0                       # kW
    p_gerek = p_mil / VERIM * SERVIS
    motor = next((mt for mt in K.MOTOR if mt[0] >= p_gerek), None)
    den.append(_d("motor", "Gerekli motor gücü (kW)", round(p_gerek, 3),
                  f"≤ {motor[0] if motor else K.MOTOR[-1][0]}", motor is not None,
                  f"Servis katsayısı {SERVIS}, verim {VERIM}"))
    motor = motor or K.MOTOR[-1]
    tork = motor[0] * 9550.0 / (K.MOTOR_DEVIR / oran) * VERIM       # Nm, çıkış

    # --- Tahrik mili: motorun tam torkunu burulmayla taşımalı
    def kayma(cap):
        return 16 * tork * 1000.0 / (math.pi * cap**3)

    dt = next((x for x in K.TAHRIK_MILI if x >= ds and kayma(x) <= BURULMA_IZIN), None)
    ic_cap = d - 2 * r["et"]
    dt_ok = dt is not None and dt <= ic_cap - 10
    dt = dt or K.TAHRIK_MILI[-1]
    den.append(_d("tahrik_mili", f"Tahrik mili Ø{dt} burulma gerilmesi (MPa)", round(kayma(dt), 1),
                  f"≤ {BURULMA_IZIN:g}", dt_ok,
                  f"Çıkış torku {tork:.0f} Nm" + ("" if dt_ok else f"; mil rulo borusuna (iç Ø{ic_cap:g}) sığmıyor")))

    # --- Şase: ayak istasyonları ve U profil
    ist_say = max(2, math.ceil((L - 2 * UC_PAYI) / s["aciklik"]) + 1)
    aciklik = (L - 2 * UC_PAYI) / (ist_say - 1)
    istasyon = [UC_PAYI + i * aciklik for i in range(ist_say)]
    q = (m_yuk + m_rulolar) * G / (2 * L) + u["kgm"] * G / 1000.0    # N/mm, tek yan
    sehim = 5 * q * aciklik**4 / (384 * K.E_CELIK * u["Ix"])
    gerilme = q * aciklik**2 / 8.0 / u["Wx"]
    den.append(_d("sehim", f"Yan profil sehimi {s['upn']} (mm)", round(sehim, 2),
                  f"≤ {aciklik / SEHIM_ORANI:.2f}", sehim <= aciklik / SEHIM_ORANI,
                  f"Açıklık {aciklik:.0f} mm, basit mesnetli kabul"))
    den.append(_d("gerilme", "Yan profil eğilme gerilmesi (MPa)", round(gerilme, 1),
                  f"≤ {K.AKMA / 1.5:.0f}", gerilme <= K.AKMA / 1.5))

    # --- Rulo mil deliği ile flanş arası
    bosluk_flans = d / 2 - CIKINTI - (max(ds, dt) + 0.2) / 2 - u["tf"]
    den.append(_d("delik_flans", "Tahrik mili deliği – flanş arası et (mm)", round(bosluk_flans, 1), "≥ 5",
                  bosluk_flans >= 5))

    # --- Ayak burkulması
    ust = H - CIKINTI
    alt = ust - u["h"]
    ayak_boy = alt - BASLIK_KALINLIK - TABAN[2]
    i_ayak, a_ayak = K.kutu_atalet(ayak["a"], ayak["t"])
    m_sase = 2 * u["kgm"] * L / 1000.0
    p_ayak = (m_yuk + m_rulolar + m_sase + motor[4] * 2.5) * G / (2 * ist_say) * 1.5
    p_kritik = math.pi**2 * K.E_CELIK * i_ayak / (2.0 * ayak_boy) ** 2 if ayak_boy > 0 else 0
    narinlik = 2.0 * ayak_boy / math.sqrt(i_ayak / a_ayak) if ayak_boy > 0 else 999
    den.append(_d("ayak_boy", "Ayak boyu (mm)", round(ayak_boy), "≥ 100", ayak_boy >= 100,
                  "Taşıma yüksekliği bu şase için çok alçak" if ayak_boy < 100 else ""))
    den.append(_d("burkulma", f"Ayak burkulma emniyeti {s['ayak']}", round(p_kritik / p_ayak, 1) if p_ayak else 0,
                  "≥ 3", p_ayak > 0 and p_kritik / p_ayak >= 3, f"Ayak yükü {p_ayak:.0f} N, K=2"))
    den.append(_d("narinlik", "Ayak narinliği", round(narinlik), "≤ 150", narinlik <= 150))

    return dict(
        L=L, W=W, H=H, d=d, ds=ds, adim=p, rulo_say=n, x0=x0, rulo_kutle=m_rulo, mil_boy=mil_boy,
        yuk_adet=yuk_adet, yuk_kutle=m_yuk, hiz=v_gercek, hiz_hedef=v, kapasite=kap_gercek,
        rulo_devir=K.MOTOR_DEVIR / oran, oran=oran, kuvvet=f_top, guc_mil=p_mil, guc_gerek=p_gerek,
        motor_kw=motor[0], motor=motor, tork=tork, dt=dt, istasyon=istasyon, aciklik=aciklik,
        sehim=sehim, gerilme=gerilme, ust=ust, alt=alt, ayak_boy=ayak_boy, rulo_yuk=f_rulo,
        denetimler=den,
    )


def _kutu_profil(a, t, boy):
    """Z ekseni boyunca, tabanı Z=0'da kare kutu profil."""
    dis = Box(a, a, boy)
    ic = Box(a - 2 * t, a - 2 * t, boy + 2)
    return Pos(0, 0, boy / 2) * (dis - ic)


def _yatay_kutu(a, t, boy, eksen):
    """Merkezi orijinde, X ya da Y ekseni boyunca kare kutu profil."""
    if eksen == "x":
        return Box(boy, a, a) - Box(boy + 2, a - 2 * t, a - 2 * t)
    return Box(a, boy, a) - Box(a - 2 * t, boy + 2, a - 2 * t)


def modelle(istek, s, h):
    L, W, H = h["L"], h["W"], h["H"]
    r = K.RULO[s["rulo"]]
    d, ds = r["d"], r["mil"]
    u = K.UPN[s["upn"]]
    uh, ub, tw, tf = u["h"], u["b"], u["tw"], u["tf"]
    ayak = K.KUTU[s["ayak"]]
    aa, at = ayak["a"], ayak["t"]
    tr = K.KUTU[TRAVERS]
    ic = W + 2 * YAN_BOSLUK            # U profil gövde iç yüzleri arası
    ust, alt = h["ust"], h["alt"]
    zr = H - d / 2.0                   # rulo ekseni kotu
    yc = ic / 2 + ub / 2               # ayak ekseni (flanş ortası)
    xs = [h["x0"] + i * h["adim"] for i in range(h["rulo_say"])]
    P = []

    # --- Yan U profiller (flanşlar dışa bakar), mil delikleri açılmış
    kesit = Polygon((0, 0), (ub, 0), (ub, tf), (tw, tf), (tw, uh - tf), (ub, uh - tf), (ub, uh), (0, uh),
                    align=None)
    upn = Pos(0, ic / 2, alt) * extrude(Plane.YZ * kesit, L)
    dt = h["dt"]                       # tahrik mili çapı (ilk rulo)
    delikler = [Pos(x, ic / 2 + tw / 2, zr) * Cylinder(((dt if i == 0 else ds) + 0.2) / 2, tw + 4,
                                                       rotation=(90, 0, 0)) for i, x in enumerate(xs)]
    sag = upn - delikler
    sol = mirror(sag, Plane.XZ)
    for ad, sekil in (("YAN_PROFIL_SAG", sag), ("YAN_PROFIL_SOL", sol)):
        P.append(Parca(ad, sekil, "profil", f"{s['upn']} yan profil, {len(xs)} mil delikli",
                       kutle=u["kgm"] * L / 1000.0, renk=RENK_SASE, boy=L))

    # --- Tahrik grubu ölçüleri (tahrik rulosunun mili buna göre uzar)
    kw, govde, md, ml, mk = h["motor"]
    g = md + 20.0                                  # redüktör gövde kenarı
    y_red = ic / 2 + ub + 15 + g / 2               # redüktör ekseni

    # --- Rulolar
    govde_r = Cylinder(d / 2, W, rotation=(90, 0, 0))
    rulo = govde_r + Cylinder(ds / 2, h["mil_boy"], rotation=(90, 0, 0))
    uc_sol = -(ic / 2 + tw + 12)
    uc_sag = y_red + g / 2 + 5
    tahrik = govde_r + Pos(0, (uc_sol + uc_sag) / 2, 0) * Cylinder(dt / 2, uc_sag - uc_sol, rotation=(90, 0, 0))
    for i, x in enumerate(xs):
        if i == 0:
            P.append(Parca("TAHRIK_RULOSU", Pos(x, 0, zr) * tahrik, "satinalma",
                           f"Tahrik rulosu {r['ad']}, boru {W:g} mm, canlı mil Ø{dt}",
                           kutle=h["rulo_kutle"] + 0.4, renk=RENK_RULO, fiyat=f"rulo:{r['ad']}"))
        else:
            P.append(Parca(f"RULO_{i:03d}", Pos(x, 0, zr) * rulo, "satinalma",
                           f"Rulo {r['ad']}, boru {W:g} mm, mil Ø{ds}, rulman {r['rulman']}, çift dişli",
                           kutle=h["rulo_kutle"], renk=RENK_RULO, fiyat=f"rulo:{r['ad']}"))

    # --- Ayak istasyonları
    taban = Box(*TABAN) - [Pos(dx, 0, 0) * Cylinder(7, TABAN[2] + 2) for dx in (-40, 40)]
    baslik_en = max(aa, ub)
    baslik = Box(120, baslik_en, BASLIK_KALINLIK)
    ayak_govde = _kutu_profil(aa, at, h["ayak_boy"])
    travers = _yatay_kutu(tr["a"], tr["t"], ic, "y")
    alt_bag_boy = 2 * (yc - aa / 2)
    alt_bag = _yatay_kutu(tr["a"], tr["t"], alt_bag_boy, "y")
    alt_kot = min(250.0, TABAN[2] + h["ayak_boy"] / 2)
    alt_bag_var = h["ayak_boy"] >= 350
    for k, x in enumerate(h["istasyon"], start=1):
        for yon, ek in ((1, "SAG"), (-1, "SOL")):
            y = yon * yc
            P.append(Parca(f"TABAN_{k}_{ek}", Pos(x, y, TABAN[2] / 2) * taban, "sac",
                           f"Taban plakası {TABAN[0]:g}x{TABAN[1]:g}x{TABAN[2]:g}, 2xØ14", renk=RENK_SAC))
            P.append(Parca(f"AYAK_{k}_{ek}", Pos(x, y, TABAN[2]) * ayak_govde, "profil",
                           f"Kutu profil {s['ayak']} ayak", renk=RENK_AYAK, boy=h["ayak_boy"]))
            P.append(Parca(f"BASLIK_{k}_{ek}", Pos(x, y, alt - BASLIK_KALINLIK / 2) * baslik, "sac",
                           f"Başlık plakası 120x{baslik_en:g}x{BASLIK_KALINLIK:g}", renk=RENK_SAC))
        P.append(Parca(f"TRAVERS_{k}", Pos(x, 0, alt + tr["a"] / 2) * travers, "profil",
                       f"Kutu profil {TRAVERS} travers", renk=RENK_SASE, boy=ic))
        if alt_bag_var:
            P.append(Parca(f"ALT_BAG_{k}", Pos(x, 0, alt_kot) * alt_bag, "profil",
                           f"Kutu profil {TRAVERS} enine bağlantı", renk=RENK_AYAK, boy=alt_bag_boy))
    if alt_bag_var:
        boyuna_boy = h["aciklik"] - aa
        boyuna = _yatay_kutu(tr["a"], tr["t"], boyuna_boy, "x")
        for k in range(len(h["istasyon"]) - 1):
            xm = (h["istasyon"][k] + h["istasyon"][k + 1]) / 2
            for yon, ek in ((1, "SAG"), (-1, "SOL")):
                P.append(Parca(f"BOYUNA_BAG_{k + 1}_{ek}", Pos(xm, yon * yc, alt_kot) * boyuna, "profil",
                               f"Kutu profil {TRAVERS} boyuna bağlantı", renk=RENK_AYAK, boy=boyuna_boy))

    # --- Tahrik grubu: mile geçmeli redüktör + motor + tork kolu
    x_t = xs[0]
    reduktor = Box(g, g, g) - Cylinder((dt + 0.2) / 2, g + 4, rotation=(90, 0, 0))
    P.append(Parca("REDUKTOR", Pos(x_t, y_red, zr) * reduktor, "satinalma",
                   f"Delik milli redüktör i={h['oran']:g}, Ø{dt} delik, çıkış {h['tork']:.0f} Nm",
                   kutle=mk * 1.5, renk=RENK_REDUKTOR, fiyat=f"reduktor:{kw}"))
    motor = Pos(x_t + g / 2 + ml / 2, y_red, zr) * Cylinder(md / 2, ml, rotation=(0, 90, 0))
    P.append(Parca("MOTOR", motor, "satinalma", f"Elektrik motoru {kw} kW, 4 kutup, IEC {govde}",
                   kutle=mk, renk=RENK_MOTOR, fiyat=f"motor:{kw}"))
    tork = Pos(x_t, ic / 2 + ub + 7.5, ust - tf / 2) * Box(60, 15, tf)
    P.append(Parca("TORK_KOLU", tork, "sac", f"Tork kolu 60x15x{tf:g}", renk=RENK_SAC))
    return P


def secim_ozeti(s):
    return (f"rulo {K.RULO[s['rulo']]['ad']}, adım {s['adim']:g}, yan profil {s['upn']}, "
            f"ayak {s['ayak']}, açıklık ≤ {s['aciklik']:g}")


def olcu_denetimi(istek, h, parcalar):
    """Üretilen geometri, istenen ölçüleri gerçekten veriyor mu? (modelden ölçülür)"""
    rulolar = [p.sekil.bounding_box() for p in parcalar if p.ad.startswith(("RULO", "TAHRIK"))]
    profiller = [p.sekil.bounding_box() for p in parcalar if p.ad.startswith("YAN_PROFIL")]
    ust_kot = max(b.max.Z for b in rulolar)
    profil_ust = max(b.max.Z for b in profiller)
    boy = max(b.max.X for b in profiller) - min(b.min.X for b in profiller)
    ic = min(b.min.Y for b in profiller if b.min.Y > 0) - max(b.max.Y for b in profiller if b.max.Y < 0)
    return [
        _d("olcu_kot", "Modelden ölçülen taşıma kotu (mm)", round(ust_kot, 2), f"= {h['H']:g}",
           abs(ust_kot - h["H"]) < 0.05),
        _d("olcu_boy", "Modelden ölçülen şase boyu (mm)", round(boy, 2), f"= {h['L']:g}", abs(boy - h["L"]) < 0.05),
        _d("olcu_genislik", "Modelden ölçülen şase iç genişliği (mm)", round(ic, 2), f"≥ {h['W']:g}",
           ic >= h["W"]),
        _d("olcu_cikinti", "Rulo şase üstünden taşıyor (mm)", round(ust_kot - profil_ust, 2), "> 0",
           ust_kot > profil_ust),
    ]


def ek_kalemler(istek, s, h):
    """Modele çizilmeyen ama satın alınan kalemler."""
    n = h["rulo_say"]
    return [
        dict(tur="satinalma", tanim='Zincir halkası 08B-1 (1/2"), rulodan ruloya', adet=n - 1, birim_kg=0.35,
             fiyat="zincir_halka"),
        dict(tur="satinalma", tanim=f"Flanşlı yataklı rulman, Ø{h['dt']} mil (tahrik rulosu, çizilmedi)", adet=2,
             birim_kg=0.6, fiyat="yatak"),
        dict(tur="satinalma", tanim="Dübel M12x100", adet=4 * len(h["istasyon"]), birim_kg=0.08, fiyat="dubel"),
        dict(tur="satinalma", tanim="Cıvata takımı M10 (şase–ayak, travers)", adet=12 * len(h["istasyon"]),
             birim_kg=0.05, fiyat="civata"),
        dict(tur="satinalma", tanim="Zincir muhafaza sacı 1.5 mm (çizilmedi)", adet=1,
             birim_kg=round(h["L"] / 1000 * 0.18 * 1.5 * 7.85, 1), fiyat="muhafaza_m:" + str(h["L"] / 1000)),
    ]


def iscilik(istek, s, h, parcalar):
    """İşlem sayıları. Süreler fiyat tablosundaki birim sürelerle çarpılır."""
    profil = [p for p in parcalar if p.tur == "profil"]
    sac = [p for p in parcalar if p.tur == "sac"]
    ist = len(h["istasyon"])
    return dict(
        kesim=len(profil),
        delik=2 * h["rulo_say"] + 2 * 2 * ist + 8 * ist,
        lazer_parca=len(sac),
        kaynak_birlesim=4 * ist + (ist * 2 if any(p.ad.startswith("ALT_BAG") for p in parcalar) else 0)
        + sum(2 for p in parcalar if p.ad.startswith("BOYUNA_BAG")),
        rulo_montaj=h["rulo_say"],
        tahrik_montaj=1,
    )


def duzelt(s, kalan, girisimler):
    """Kalan denetimlere göre seçimi bir adım değiştirir. Yapılan değişikliği döndürür."""
    kodlar = {k["kod"] for k in kalan}

    def sonraki(sira, simdiki):
        i = sira.index(simdiki)
        return sira[i + 1] if i + 1 < len(sira) else None

    if kodlar & {"rulo_kapasite", "delik_flans", "asgari_rulo", "tahrik_mili"}:
        if s["rulo"] + 1 < len(K.RULO):
            s["rulo"] += 1
            return f"Rulo büyütüldü: {K.RULO[s['rulo']]['ad']}"
    if "rulo_araligi" in kodlar:
        kucuk = [p for p in K.ADIM if p < s["adim"]]
        if kucuk:
            s["adim"] = max(kucuk)
            return f"Rulo adımı küçültüldü: {s['adim']:g} mm"
    if "sehim" in kodlar or "gerilme" in kodlar:
        yeni = sonraki(K.UPN_SIRA, s["upn"])
        if yeni:
            s["upn"] = yeni
            return f"Yan profil büyütüldü: {yeni} (sehim/gerilme)"
        if s["aciklik"] > 800:
            s["aciklik"] -= 400
            return f"Ayak açıklığı azaltıldı: {s['aciklik']:g} mm"
    if "burkulma" in kodlar or "narinlik" in kodlar:
        yeni = sonraki(K.KUTU_SIRA, s["ayak"])
        if yeni:
            s["ayak"] = yeni
            return f"Ayak profili büyütüldü: {yeni}"
    if "girisim" in kodlar:
        cift = {(g["a"].split("_")[0], g["b"].split("_")[0]) for g in girisimler}
        if any({"RULO", "TAHRIK"} & set(c) and "TRAVERS" in c for c in cift):
            yeni = sonraki(K.UPN_SIRA, s["upn"])
            if yeni:
                s["upn"] = yeni
                return f"Yan profil yükseltildi: {yeni} (rulo–travers çakışması)"
    return None


def resim_bilgisi(istek, s, h):
    """Teknik resim ve teklif için ürüne özgü bilgiler."""
    r = K.RULO[s["rulo"]]
    return dict(
        urun=AD,
        istasyonlar=h["istasyon"], kot=h["H"], boy=h["L"], faydali_genislik=h["W"],
        detay=dict(x=(-80.0, 620.0), z=(h["H"] - 300.0, h["H"] + 110.0),
                   olcu=(h["x0"], h["x0"] + h["adim"], h["H"], f"{h['adim']:g}")),
        ust_not=f"{h['rulo_say']} rulo × adım {h['adim']:g} mm",
        ozellikler=[
            ("Boy × faydalı genişlik × taşıma kotu", f"{h['L']:g} × {h['W']:g} × {h['H']:g} mm"),
            ("Rulo", f"{h['rulo_say']} adet {r['ad']}, adım {h['adim']:g} mm, rulman {r['rulman']}"),
            ("Yan profil / ayak", f"{s['upn']} / kutu profil {s['ayak']}, {len(h['istasyon'])} istasyon"),
            ("Motor / redüktör", f"{h['motor_kw']} kW, 4 kutup / i={h['oran']:g}, çıkış {h['tork']:.0f} Nm"),
            ("Tahrik mili", f"Ø{h['dt']} mm"),
            ("Hat hızı / kapasite", f"{h['hiz']:.1f} m/dk / {h['kapasite']:.0f} adet/saat"),
            ("Tasarım yükü", f"{h['yuk_adet']} adet × {istek['yuk']['kutle']:g} kg = {h['yuk_kutle']:.0f} kg"),
        ],
    )


def kesim_notlari(istek, s, h):
    r = K.RULO[s["rulo"]]
    zr = h["H"] - r["d"] / 2 - h["alt"]
    return [
        f"{s['upn']} yan profil: gövdede {h['rulo_say']} delik, ilk delik baştan {h['x0']:g} mm, "
        f"adım {h['adim']:g} mm, delik ekseni profil altından {zr:g} mm.",
        f"İlk delik (tahrik rulosu) Ø{h['dt'] + 0.2:g}, diğerleri Ø{r['mil'] + 0.2:g}.",
        "Sağ ve sol profil ayna simetriğidir.",
    ]
