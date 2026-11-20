"""Ürün ailesi paketi: zincir tahrikli rulolu konveyör (birim yük: koli, kasa, palet).

Girdi ölçü değil ihtiyaçtır: boy, faydalı genişlik, taşıma yüksekliği, yük ve kapasite.

Sahadaki düzen (bu paketin kurduğu makine):
  - Rulolar çift dişlili, sabit milli; mil uçları iç dişli, şase gövdesine dışarıdan cıvatalı.
  - Rulodan ruloya kapalı zincir halkaları; komşu halkalar sırayla iç ve dış diş sırasında çalışır.
    Rulo aralığı zincir adımının tam katıdır (bakla sayısı tutsun diye).
  - Yan şase UPN, flanşlar dışa bakar. Rulo ekseni gövdenin ortasındadır; rulo üstü şase üstünden
    aşağıda kalır (şase yan kılavuz olur), dişliler ve zincir şase yüksekliğinin içinde kalır.
  - Tahrik: ruloların biri canlı millidir, iki ucundan flanşlı yatakla (UCFL) şaseye bağlanır; mil
    dişli tarafında uzar, sonsuz vidalı delik milli redüktör bu mile geçer, tork koluyla şaseye tutulur.
  - Ayak takımı: iki kutu profil ayak, üstte travers, yüksekse altta enine ve boyuna bağlantı.
  - Dişli tarafının üstünü bükme sac muhafaza kapatır.

Paket şunları sağlar:
  hesapla  -> mühendislik hesabı ve kural denetimleri
  modelle  -> standart parça kütüphanesinden kurulan 3B montaj
  tarama işlevleri -> model kurmadan aday üretme, tartma, maliyetlendirme
"""
import math

from build123d import Cylinder, Plane, Polygon, Pos, Rot, extrude, mirror

from cekirdek import katalog as K
from cekirdek import standart as S
from cekirdek.parca import Parca

AD = "Rulolu konveyör"
ACIKLAMA = "Zincir tahrikli rulolu konveyör: koli, kasa ve palet gibi birim yükleri taşır."
ORNEK = ("6 metre boyunda, 60 cm genişlikte, 80 cm yüksekte rulolu konveyör. 50 kiloluk 40x60 koliler taşınacak, "
         "saatte 600 koli.")
ANAHTAR = [r"konvey[öo]r", r"rulolu", r"rulo\b", r"bant", r"band", r"taşıma hat", r"hat\b", r"koli", r"palet", r"kasa"]
ALANLAR = {
    "boy_mm": dict(ad="Konveyör boyu", birim="mm", alt=500, ust=30000, zorunlu=True),
    "genislik_mm": dict(ad="Faydalı genişlik", birim="mm", alt=200, ust=2000, zorunlu=True),
    "yukseklik_mm": dict(ad="Taşıma yüksekliği", birim="mm", alt=250, ust=2000, zorunlu=True),
    "yuk_kutle_kg": dict(ad="Bir yükün ağırlığı", birim="kg", alt=0.5, ust=3000, zorunlu=True),
    "yuk_boy_mm": dict(ad="Yükün hareket yönündeki boyu", birim="mm", alt=150, ust=3000, zorunlu=True),
    "yuk_en_mm": dict(ad="Yükün eni", birim="mm", alt=50, ust=2000, zorunlu=True),
    "kapasite_adet_saat": dict(ad="Saatlik kapasite", birim="adet/saat", alt=1, ust=10000, zorunlu=False),
    "hiz_m_dk": dict(ad="Hat hızı", birim="m/dk", alt=1, ust=60, zorunlu=False),
}
VARSAYILAN_HIZ = 12.0   # m/dk; ne kapasite ne hız verildiğinde kabul edilen hat hızı
HIZ_SAPMA = 0.15        # istenen hat hızından izin verilen sapma (redüktör oranları kademelidir)
G = K.G


def tamamla(v):
    """Ne kapasite ne hız verilmişse tasarımı durdurmaz; yaygın bir hat hızı kabul eder ve bunu söyler."""
    if v.get("kapasite_adet_saat") is None and v.get("hiz_m_dk") is None:
        v["hiz_m_dk"] = VARSAYILAN_HIZ
        return [f"Kapasite ya da hat hızı verilmedi; hat hızı {VARSAYILAN_HIZ:g} m/dk kabul edildi (zincir tahrikli "
                "rulolu hatlarda yaygın değer). Farklıysa cümleye yazın ya da formdan değiştirin."]
    return []


def istek_kur(v):
    """Form/cümle değerlerinden hesabın okuduğu istek."""
    istek = dict(boy=v["boy_mm"], genislik=v["genislik_mm"], yukseklik=v["yukseklik_mm"],
                 yuk=dict(kutle=v["yuk_kutle_kg"], boy=v["yuk_boy_mm"], en=v["yuk_en_mm"]))
    if v.get("kapasite_adet_saat") is not None:
        istek["kapasite"] = v["kapasite_adet_saat"]
    if v.get("hiz_m_dk") is not None:
        istek["hiz"] = v["hiz_m_dk"]
    return istek

# Tasarım sabitleri
UC_PAYI = 150.0         # ilk/son ayak istasyonunun uçtan mesafesi, mm
AZAMI_ACIKLIK = 2000.0  # ayak istasyonları arası en büyük açıklık, mm
AZAMI_ADIM = 230.0      # denenen en büyük rulo aralığı, mm
TABAN_KAL = 8.0
BASLIK_KALINLIK = 6.0
TORK_KAL = 8.0
MUHAFAZA_KAL = 2.0
TRAVERS = "40x40x2"
SURTUNME = 0.06         # zincir tahrikli rulolu hat için yuvarlanma + zincir direnci
ZINCIR_VERIM = 0.95     # rulodan ruloya zincir aktarımının verimi
SERVIS = 1.4            # servis katsayısı
SEHIM_ORANI = 500.0     # izin verilen sehim = açıklık / 500
YUK_BOSLUK = 50.0       # ardışık yükler arası boşluk, mm
BURULMA_IZIN = 60.0     # tahrik mili izin verilen kayma gerilmesi, MPa (C45, kama kanallı)
MOTOR_KADEME = (0, 1, 2)  # taramada denenen motor büyüklükleri: gereken, bir ve iki boy üstü

VARSAYIMLAR = [
    "Yükün alt yüzeyi düz ve rijit kabul edildi; yük altındaki ruloların üçte ikisinin taşıdığı varsayıldı.",
    f"Sürtünme katsayısı {SURTUNME}, servis katsayısı {SERVIS} alındı. Verim: sonsuz vidalı redüktörün orana "
    f"bağlı verimi × zincir aktarımı {ZINCIR_VERIM}.",
    "Yan profiller ayak istasyonları arasında basit mesnetli kiriş olarak hesaplandı.",
    f"Zincir, kopma yüküne göre en az {K.ZINCIR_EMNIYET:g} emniyetle seçildi. Rulo aralığı zincir adımının tam katıdır.",
    "Profil, zincir, dişli, cıvata ve motor flanşı ölçüleri standart; redüktör, motor gövdesi ve yatak ölçüleri "
    "üretici kataloğundan alınmıştır. Kullanılacak marka farklıysa kendi kataloğuyla doğrulanmalıdır.",
    "Kaynak dikişleri, kama, tespit bileziği ve kablo modele çizilmedi.",
]

RENK_SASE = (0.20, 0.33, 0.52)
RENK_AYAK = (0.25, 0.27, 0.30)
RENK_RULO = (0.78, 0.80, 0.82)
RENK_MOTOR = (0.10, 0.45, 0.70)
RENK_REDUKTOR = (0.35, 0.37, 0.40)
RENK_SAC = (0.55, 0.57, 0.60)
RENK_ZINCIR = (0.16, 0.17, 0.19)
RENK_CIVATA = (0.70, 0.72, 0.74)
RENK_YATAK = (0.16, 0.42, 0.30)
RENK_MUHAFAZA = (0.86, 0.66, 0.12)


def _d(kod, ad, deger, sinir, gecti, aciklama="", uyari=False):
    sonuc = "GEÇTİ" if gecti else ("UYARI" if uyari else "KALDI")
    return dict(kod=kod, ad=ad, deger=deger, sinir=sinir, sonuc=sonuc, aciklama=aciklama)


def _tahrik_sec(s, p_mil, oran):
    """Motor ve redüktörü birlikte seçer. Redüktörün verimi boyuna göre değiştiği için küçükten büyüğe denenir:
    o boyun verimiyle gereken güç ve motor bulunur; redüktör motorun tam güçteki torkunu taşıyor, motor gövdesini
    kabul ediyor ve delik mili burulmaya dayanıyorsa seçilir.
    (motor, motor yeterli mi, redüktör ya da None, tork, gereken güç, verim, son denenen redüktör)"""
    son = None
    for r in K.REDUKTOR:
        if oran not in r["T2"]:
            continue
        verim = r["verim"][oran] * ZINCIR_VERIM
        p_gerek = p_mil / verim * SERVIS
        if s.get("motor_kw"):
            # Motor seçimde sabitlenmiş: yük artsa da aynı motor sınanır (yük yedeği hesabı böyle yapılır)
            motor = next((mt for mt in K.MOTOR if mt[0] == s["motor_kw"]), None)
            motor_ok = motor is not None and p_gerek <= motor[0]
        else:
            sira = next((i for i, mt in enumerate(K.MOTOR) if mt[0] >= p_gerek), None)
            motor_ok = sira is not None
            motor = None if sira is None else K.MOTOR[min(sira + int(s.get("motor_kademe", 0)), len(K.MOTOR) - 1)]
        motor = motor or K.MOTOR[-1]
        tork = motor[0] * 9550.0 / (K.MOTOR_DEVIR / oran) * r["verim"][oran]
        son = (motor, motor_ok, None, tork, p_gerek, verim, r)
        if r["T2"][oran] >= tork and motor[1] in r["iec"] and 16 * tork * 1000.0 / (math.pi * r["D"] ** 3) <= BURULMA_IZIN:
            return motor, motor_ok, r, tork, p_gerek, verim, r
    return son


def hesapla(istek, s):
    L, W, H = float(istek["boy"]), float(istek["genislik"]), float(istek["yukseklik"])
    yuk = istek["yuk"]
    m, lb, eb = float(yuk["kutle"]), float(yuk["boy"]), float(yuk["en"])
    egim = math.radians(float(istek.get("egim", 0)))
    r = K.RULO[s["rulo"]]
    d, ds = r["d"], r["mil"]
    zincir, z = r["disli"][s["disli"]]
    c = K.ZINCIR[zincir]
    o = K.disli(zincir, z)
    zd = o["zincir_dis"]                       # dişliye sarılı zincirin dış çapı
    p = s["m"] * c["p"]                        # rulo aralığı = zincir adımının tam katı
    bakla = 2 * s["m"] + z
    u = K.UPN[s["upn"]]
    uh = u["h"]
    ayak = K.KUTU[s["ayak"]]
    den = []

    # --- Rulo yerleşimi
    n = int((L - zd - 10) // p) + 1
    x0 = (L - (n - 1) * p) / 2.0
    alt_rulo = int(lb // p)
    den.append(_d("yuk_alti_rulo", "Yükün altındaki rulo sayısı", alt_rulo, "≥ 3", alt_rulo >= 3))
    den.append(_d("rulo_araligi", "Rulolar arası boşluk (mm)", round(p - d, 1), "≥ 10", p - d >= 10))
    den.append(_d("zincir_araligi", "Komşu zincir halkaları arası boşluk (mm)", round(p - zd, 1), "≥ 5", p - zd >= 5,
                  f"{zincir}, z={z}: dişlideki zincir dış çapı {zd:.1f} mm"))
    asgari_d = 89 if m > 500 else 76 if m > 200 else 60 if m > 80 else 50
    den.append(_d("asgari_rulo", "Yük ağırlığına göre asgari rulo çapı (mm)", d, f"≥ {asgari_d}", d >= asgari_d,
                  "Uygulama kuralı: ağır birim yükte ince rulo kullanılmaz"))
    den.append(_d("yuk_genislik", "Yük eni faydalı genişliğe sığıyor (mm)", eb, f"≤ {W:g}", eb <= W))

    # --- Rulo kapasitesi: rulman + boru sehimi
    # Ruloların 2/3'ü taşır kabulü. Yükün altına hiç rulo düşmeyen adım da taranır; o aday
    # "yükün altındaki rulo sayısı" denetiminden kalır, burada yalnız sıfıra bölme önlenir.
    f_rulo = m * G / (max(alt_rulo, 1) * 2.0 / 3.0)
    kap_rulman = 2 * r["C0"] / 2.0                     # iki rulman, statik emniyet 2
    i_boru = math.pi * (d**4 - (d - 2 * r["et"]) ** 4) / 64.0
    kap_sehim = 384 * K.E_CELIK * i_boru * (W / 1000.0) / (5 * W**3)   # sehim ≤ W/1000
    kap = min(kap_rulman, kap_sehim)
    den.append(_d("rulo_kapasite", f"Rulo yükü {r['ad']} (N)", round(f_rulo), f"≤ {kap / 1.25:.0f}",
                  f_rulo * 1.25 <= kap, "Rulman C0 ve boru sehimi sınırı, 1.25 emniyet"))

    # --- Enine yerleşim ve kütleler
    bolge = S.dislili_bolge(zincir)                    # dişli tarafında boru ucu – şase gövdesi
    ic = W + S.SERBEST_BOSLUK + bolge                  # şase gövdelerinin iç yüzleri arası
    y_rulo = (S.SERBEST_BOSLUK - bolge) / 2.0          # boru ortasının şase eksenine göre kaçıklığı
    gobek_r = S.bas_gobek_r(zincir, z)
    m_bas = (math.pi * (gobek_r**2 - (ds / 2.0 + 1) ** 2) * S.bas_boyu(zincir)
             + 2 * math.pi / 4.0 * (o["dp"] ** 2 - (2 * gobek_r) ** 2) * c["bf"] * 0.85) * K.RHO_CELIK
    m_rulo = (math.pi * (d - r["et"]) * r["et"] * W + math.pi * ds**2 / 4 * ic) * K.RHO_CELIK + 0.15 + m_bas
    m_halka = c["kgm"] * bakla * c["p"] / 1000.0
    yuk_adet = int(L // (lb + YUK_BOSLUK))
    m_yuk = yuk_adet * m
    m_rulolar = n * m_rulo + (n - 1) * m_halka

    # --- Hız ve kapasite
    kapasite = float(istek.get("kapasite", 0))
    v_gerek = kapasite * (lb + YUK_BOSLUK) / 1000.0 / 60.0       # m/dk
    if istek.get("hiz"):
        v = float(istek["hiz"])
    else:
        v = next((h for h in K.HIZ if h >= v_gerek * 1.2), K.HIZ[-1])
    n_rulo = v * 1000.0 / (math.pi * d)                          # d/dk
    oran = min(K.ORAN, key=lambda x: abs(K.MOTOR_DEVIR / x - n_rulo))
    v_gercek = K.MOTOR_DEVIR / oran * math.pi * d / 1000.0
    kap_gercek = v_gercek * 1000.0 * 60.0 / (lb + YUK_BOSLUK)
    if istek.get("hiz"):
        sapma = abs(v_gercek - v) / v
        den.append(_d("hiz", "Gerçekleşen hat hızı (m/dk)", round(v_gercek, 2),
                      f"{v * (1 - HIZ_SAPMA):.2f} – {v * (1 + HIZ_SAPMA):.2f}", sapma <= HIZ_SAPMA,
                      f"İstenen {v:g} m/dk; Ø{d:g} rulo ve katalogdaki en yakın redüktör oranı {oran:g} ile"))
    if kapasite:
        den.append(_d("kapasite", "Gerçekleşen kapasite (adet/saat)", round(kap_gercek),
                      f"≥ {kapasite:g}", kap_gercek >= kapasite,
                      f"Redüktör oranı {oran:g}, hat hızı {v_gercek:.1f} m/dk"))

    # --- Tahrik: güç, motor, redüktör, mil
    f_surt = SURTUNME * G * (m_yuk * math.cos(egim) + m_rulolar)
    f_egim = m_yuk * G * math.sin(egim)
    f_ivme = (m_yuk + 0.5 * m_rulolar) * (v_gercek / 60.0) / 1.0     # 1 sn'de kalkış
    f_top = f_surt + f_egim + f_ivme
    p_mil = f_top * (v_gercek / 60.0) / 1000.0                       # kW
    motor, motor_ok, red, tork, p_gerek, verim, aday_red = _tahrik_sec(s, p_mil, oran)
    den.append(_d("motor", "Gerekli motor gücü (kW)", round(p_gerek, 3), f"≤ {motor[0]}", motor_ok,
                  f"Servis katsayısı {SERVIS}, verim {verim:.2f} ({aday_red['ad']} i={oran:g} × zincir {ZINCIR_VERIM})"))
    den.append(_d("reduktor", "Redüktör çıkış torku (Nm)", round(tork, 1), f"≤ {aday_red['T2'][oran]:g}", red is not None,
                  (f"{red['ad']}, delik mil Ø{red['D']}, katalog torku i={oran:g} için" if red else
                   f"IEC {motor[1]} motoru kabul eden ve bu torku taşıyan redüktör katalogda yok")))
    red = red or aday_red
    kayma = 16 * tork * 1000.0 / (math.pi * red["D"] ** 3)
    den.append(_d("tahrik_mili", f"Tahrik mili Ø{red['D']} burulma gerilmesi (MPa)",
                  round(kayma, 1 if kayma <= BURULMA_IZIN else 2), f"≤ {BURULMA_IZIN:g}", kayma <= BURULMA_IZIN,
                  "Mil ucu redüktörün delik mil çapındadır"))
    mil_yatak = next((k for k in sorted(K.YATAK) if k >= red["D"]), max(K.YATAK))
    yatak = K.YATAK[mil_yatak]

    # --- Zincir: en çok yüklenen halka bütün çekme kuvvetini dişli yarıçapında taşır
    f_zincir = f_top * d / o["dp"]
    emniyet = c["kopma"] / f_zincir if f_zincir > 0 else 999.0
    den.append(_d("zincir_emniyet", f"Zincir emniyeti {zincir}", round(emniyet, 1), f"≥ {K.ZINCIR_EMNIYET:g}",
                  emniyet >= K.ZINCIR_EMNIYET, f"Zincir kuvveti {f_zincir:.0f} N, kopma yükü {c['kopma']} N"))

    # --- Düşey yerleşim: rulo ekseni şase gövdesinin ortasında
    gomme = uh / 2.0 - d / 2.0                 # rulo üstü şase üstünden bu kadar aşağıda
    ust = H + gomme
    alt = ust - uh
    zr = H - d / 2.0
    duz_alt, _duz_ust = K.upn_duz_govde(s["upn"])
    den.append(_d("rulo_gomme", "Rulo üstü şase üstünden aşağıda (mm)", round(gomme, 1), "≥ 5", gomme >= 5,
                  f"Ø{d:g} rulo {s['upn']} gövdesinin ortasında"))
    den.append(_d("zincir_sase", "Zincir – şase alt/üst kenarı boşluğu (mm)", round(uh / 2.0 - zd / 2.0, 1), "≥ 3",
                  uh / 2.0 - zd / 2.0 >= 3, "Dişli ve zincir şase yüksekliğinin içinde kalmalı"))
    yatak_bos = uh / 2.0 - duz_alt - yatak["en"] / 2.0
    den.append(_d("yatak_govde", f"{yatak['ad']} yatağı şase gövdesinin düz bölgesine sığıyor (mm)",
                  round(yatak_bos, 1), "≥ 0.5", yatak_bos >= 0.5,
                  f"Yatak flanşı {yatak['en']} mm, {s['upn']} düz gövde {uh - 2 * duz_alt:.1f} mm"))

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

    # --- Tahrik grubunun yeri: şasenin dışında, ilk açıklıkta
    g = K.IEC[motor[1]]
    AC = motor[2]
    motor_boy = motor[3] - g["E"]
    en_red = red["L"]
    cikma = max(u["b"], u["tw"] + yatak["der"])                      # şase gövdesinden dışa en çok taşan şey
    y_tahrik = ic / 2.0 + cikma + max(en_red / 2.0 + 26.0, AC / 2.0 + 8.0, g["P"] / 2.0 + 8.0)
    flans_x = red["G"]
    ayak_yari = ayak["a"] / 2.0 + 30.0                               # başlık plakasının yarı boyu
    x_asgari = istasyon[0] + ayak_yari + 10.0 + red["H1"]
    kd = next((i for i in range(n) if x0 + i * p >= x_asgari), n - 1)
    x_tahrik = x0 + kd * p
    x_marj = (istasyon[1] - ayak_yari) - (x_tahrik + flans_x + motor_boy + 10.0)
    y_marj = (y_tahrik - AC / 2.0) - (ic / 2.0 + u["b"] / 2.0 + max(ayak["a"], u["b"]) / 2.0)
    tahrik_bos = max(x_marj, y_marj)
    den.append(_d("tahrik_ayak", "Tahrik grubu – ayak takımı boşluğu (mm)", round(tahrik_bos, 1), "≥ 0",
                  tahrik_bos >= 0, "Redüktör ve motor ya iki ayak istasyonunun arasına sığar ya da ayakların dışından geçer"))
    zemin = zr - max(red["H"], AC / 2.0 - red["a"])
    den.append(_d("tahrik_zemin", "Tahrik grubunun zeminden yüksekliği (mm)", round(zemin), "≥ 30", zemin >= 30,
                  "Taşıma yüksekliği bu tahrik grubu için çok alçak" if zemin < 30 else ""))

    # --- Ayak burkulması
    ayak_boy = alt - BASLIK_KALINLIK - TABAN_KAL
    i_ayak, a_ayak = K.kutu_atalet(ayak["a"], ayak["t"])
    m_sase = 2 * u["kgm"] * L / 1000.0
    m_tahrik = motor[4] + red["kg"] + 2 * yatak["kg"]
    p_ayak = (m_yuk + m_rulolar + m_sase + m_tahrik) * G / (2 * ist_say) * 1.5
    p_kritik = math.pi**2 * K.E_CELIK * i_ayak / (2.0 * ayak_boy) ** 2 if ayak_boy > 0 else 0
    narinlik = 2.0 * ayak_boy / math.sqrt(i_ayak / a_ayak) if ayak_boy > 0 else 999
    asgari_ayak = K.KUTU[TRAVERS]["a"] + 60.0
    den.append(_d("ayak_boy", "Ayak boyu (mm)", round(ayak_boy), f"≥ {asgari_ayak:g}", ayak_boy >= asgari_ayak,
                  "Taşıma yüksekliği bu şase için çok alçak" if ayak_boy < asgari_ayak else ""))
    den.append(_d("burkulma", f"Ayak burkulma emniyeti {s['ayak']}", round(p_kritik / p_ayak, 1) if p_ayak else 0,
                  "≥ 3", p_ayak > 0 and p_kritik / p_ayak >= 3, f"Ayak yükü {p_ayak:.0f} N, K=2"))
    den.append(_d("narinlik", "Ayak narinliği", round(narinlik), "≤ 150", narinlik <= 150))

    return dict(
        L=L, W=W, H=H, d=d, ds=ds, adim=p, bakla=bakla, zincir=zincir, z=z, rulo_say=n, x0=x0,
        rulo_kutle=m_rulo, halka_kutle=m_halka, bolge=bolge, ic=ic, y_rulo=y_rulo,
        yuk_adet=yuk_adet, yuk_kutle=m_yuk, hiz=v_gercek, hiz_hedef=v, kapasite=kap_gercek,
        rulo_devir=K.MOTOR_DEVIR / oran, oran=oran, verim=verim, kuvvet=f_top, guc_mil=p_mil, guc_gerek=p_gerek,
        motor_kw=motor[0], motor=motor, tork=tork, reduktor=red, mil_yatak=mil_yatak, yatak=yatak,
        zincir_kuvvet=f_zincir, zincir_emniyet=emniyet, gomme=gomme, ust=ust, alt=alt, zr=zr,
        istasyon=istasyon, aciklik=aciklik, sehim=sehim, gerilme=gerilme, kd=kd, x_tahrik=x_tahrik,
        y_tahrik=y_tahrik, ayak_boy=ayak_boy, alt_bag=ayak_boy >= 350, rulo_yuk=f_rulo,
        denetimler=den,
    )


# ---------------------------------------------------------------- ortak adlar, ağırlıklar, sayılar
def _tanimlar(s, h):
    """Malzeme listesi satır adları. Model de, modelsiz öngörü listesi de buradan alır."""
    r = K.RULO[s["rulo"]]
    u = K.UPN[s["upn"]]
    aa = K.KUTU[s["ayak"]]["a"]
    red, yatak = h["reduktor"], h["yatak"]
    cv = r["civata"]
    return dict(
        yan=f"{s['upn']} yan profil, {h['rulo_say']} rulo delikli",
        tahrik_rulo=f"Tahrik rulosu {r['ad']}, boru {h['W']:g} mm, canlı mil Ø{h['mil_yatak']}/Ø{red['D']}, "
                    f"çift dişli {h['zincir']} z={h['z']}",
        rulo=f"Rulo {r['ad']}, boru {h['W']:g} mm, mil Ø{r['mil']} iç dişli {cv}, rulman {r['rulman']}, "
             f"çift dişli {h['zincir']} z={h['z']}",
        zincir=f"Zincir halkası {h['zincir']}, {h['bakla']} bakla",
        rulo_civata=f"Cıvata {cv}x{_rulo_civata_boyu(s):g} DIN 933, pullu (rulo mili)",
        yatak=f"Flanşlı yatak {yatak['ad']}",
        yatak_civata=f"Cıvata {yatak['civata']}x{_yatak_civata_boyu(s, h):g} DIN 933, somun ve pullu (yatak)",
        reduktor=f"Sonsuz vidalı redüktör {red['ad']}, i={h['oran']:g}, delik mil Ø{red['D']}, çıkış {h['tork']:.0f} Nm",
        motor=f"Elektrik motoru {h['motor'][0]} kW, 4 kutup, IEC {h['motor'][1]} B14",
        tork_kolu=f"Tork kolu {red['ad']}, sac {TORK_KAL:g} mm",
        tork_sabit=f"Tork kolu bağlantı plakası 60x{u['h']:g}x{TORK_KAL:g}",
        tork_burc=f"Mesafe burcu Ø30x{_tork_bosluk(s, h):.0f}",
        tork_civata=f"Cıvata M12x{S.civata_boyu('M12', 2 * TORK_KAL + _tork_bosluk(s, h)):g} DIN 933, somun ve pullu (tork kolu)",
        taban=f"Taban plakası {aa + 60:g}x{aa + 60:g}x{TABAN_KAL:g}, 2xØ14",
        ayak=f"Kutu profil {s['ayak']} ayak",
        baslik=f"Başlık plakası {aa + 60:g}x{max(aa, u['b']):g}x{BASLIK_KALINLIK:g}, 2xØ11",
        dubel="Dübel M12x100",
        ayak_civata=f"Cıvata M10x{S.civata_boyu('M10', u['tf'] + BASLIK_KALINLIK):g} DIN 933, somun ve pullu (şase–ayak)",
        ust_travers=f"Kutu profil {TRAVERS} ayak üst traversi",
        enine=f"Kutu profil {TRAVERS} enine bağlantı",
        boyuna=f"Kutu profil {TRAVERS} boyuna bağlantı",
        muhafaza=f"Zincir muhafazası, bükme sac {MUHAFAZA_KAL:g} mm",
        muhafaza_civata="Cıvata M8x20 DIN 933, somun ve pullu (muhafaza)",
    )


def _rulo_civata_boyu(s):
    return float(5 * math.ceil((K.UPN[s["upn"]]["tw"] + 12.0) / 5.0))


def _yatak_civata_boyu(s, h):
    return S.civata_boyu(h["yatak"]["civata"], K.UPN[s["upn"]]["tw"] + h["yatak"]["kal"])


def _tork_bosluk(s, h):
    """Şaseye kaynaklı bağlantı plakası ile tork kolu arasındaki boşluk (mesafe burcunun boyu)."""
    u = K.UPN[s["upn"]]
    en_red = h["reduktor"]["L"]
    return (h["y_tahrik"] - en_red / 2.0 - TORK_KAL) - (h["ic"] / 2.0 + u["b"] + TORK_KAL)


def _civata_kg(olcu, boy, somunlu=False):
    c = K.CIVATA[olcu]
    hacim = math.pi / 4 * c["d"] ** 2 * (boy + 1.2 * c["k"]) + math.pi / 4 * c["pul"] ** 2 * c["pul_t"] * 0.6
    return hacim * (1.6 if somunlu else 1.0) * K.RHO_CELIK


def _muhafaza(s, h):
    """Zincir muhafazasının kesiti (y, z), alanı ve cıvata sayısı. Üst kanat şase flanşına oturur, dudak
    boru ucunun üstüne iner."""
    u = K.UPN[s["upn"]]
    t = MUHAFAZA_KAL
    y_dis = h["ic"] / 2.0 + u["b"]
    y_dudak = h["ic"] / 2.0 - h["bolge"] + 0.5
    z_alt = h["H"] + 3.0
    nokta = [(y_dis, h["ust"]), (y_dis, h["ust"] + t), (y_dudak, h["ust"] + t), (y_dudak, z_alt),
             (y_dudak + t, z_alt), (y_dudak + t, h["ust"])]
    alan = (y_dis - y_dudak) * t + (h["ust"] - z_alt) * t
    return nokta, alan, max(2, round(h["L"] / 600.0) + 1)


def _sayilar(s, h):
    """Model de öngörü de aynı adetleri buradan okur."""
    ist, n = len(h["istasyon"]), h["rulo_say"]
    return dict(ist=ist, n=n, rulo=n - 1, zincir=n - 1, rulo_civata=2 * (n - 1), yatak=2, yatak_civata=4,
                taban=2 * ist, ayak=2 * ist, baslik=2 * ist, dubel=4 * ist, ayak_civata=4 * ist, ust_travers=ist,
                enine=ist if h["alt_bag"] else 0, boyuna=2 * (ist - 1) if h["alt_bag"] else 0,
                muhafaza_civata=_muhafaza(s, h)[2])


# ---------------------------------------------------------------- 3B model
def modelle(istek, s, h):
    L, W = h["L"], h["W"]
    r = K.RULO[s["rulo"]]
    zincir, z = h["zincir"], h["z"]
    u = K.UPN[s["upn"]]
    uh, ub, tw, tf = u["h"], u["b"], u["tw"], u["tf"]
    aa = K.KUTU[s["ayak"]]["a"]
    tr = K.KUTU[TRAVERS]
    cv, red, yatak = K.CIVATA[r["civata"]], h["reduktor"], h["yatak"]
    ycv = K.CIVATA[yatak["civata"]]
    ic, ust, alt, zr, y_rulo = h["ic"], h["ust"], h["alt"], h["zr"], h["y_rulo"]
    yc = ic / 2 + ub / 2                       # ayak ekseni (flanş ortası)
    bof = aa / 2 + 16.0                        # başlık ve taban plakasında cıvatanın ayak ekseninden uzaklığı
    xs = [h["x0"] + i * h["adim"] for i in range(h["rulo_say"])]
    kd, xk, yt = h["kd"], h["x_tahrik"], h["y_tahrik"]
    T, N = _tanimlar(s, h), _sayilar(s, h)
    P = []

    def donanim(ad, sekil, tanim, kg, fiyat):
        P.append(Parca(ad, sekil, "satinalma", tanim, kutle=kg, renk=RENK_CIVATA, fiyat=fiyat, donanim=True))

    def yatay(x, y, z_, r_, boy):              # ekseni Y olan delik
        return Pos(x, y, z_) * Cylinder(r_, boy, rotation=(90, 0, 0))

    # --- Yan U profiller (flanşlar dışa bakar): rulo cıvata delikleri, tahrik mili ve yatak delikleri,
    #     alt flanşta ayak başlığı cıvata delikleri
    delikler = []
    for i, x in enumerate(xs):
        if i == kd:
            delikler.append(yatay(x, ic / 2 + tw / 2, zr, h["mil_yatak"] / 2 + 2.0, tw + 4))
            delikler += [yatay(x + sx * yatak["J"] / 2, ic / 2 + tw / 2, zr, ycv["d"] / 2 + 0.5, tw + 4) for sx in (1, -1)]
        else:
            delikler.append(yatay(x, ic / 2 + tw / 2, zr, cv["d"] / 2 + 0.5, tw + 4))
    for x in h["istasyon"]:
        delikler += [Pos(x + sx * bof, yc, alt + tf / 2) * Cylinder(5.5, tf + 8) for sx in (1, -1)]
    sag = Pos(0, ic / 2, alt) * extrude(Plane.YZ * S.upn_kesit(s["upn"]), L) - delikler
    sol = mirror(sag, Plane.XZ)
    for ad, sekil in (("YAN_PROFIL_SAG", sag), ("YAN_PROFIL_SOL", sol)):
        P.append(Parca(ad, sekil, "profil", T["yan"], kutle=u["kgm"] * L / 1000.0, renk=RENK_SASE, boy=L))

    # --- Rulolar ve mil cıvataları
    ayr, sade, boru, sira = S.rulo_sabit_milli(r["ad"], W, zincir, z)
    rc_boy = _rulo_civata_boyu(s)
    rc = S.civata(r["civata"], rc_boy)
    rc_kg = _civata_kg(r["civata"], rc_boy)
    for i, x in enumerate(xs):
        yer = Pos(x, y_rulo, zr)
        if i == kd:
            y_alt, y_kad = -(ic / 2 + tw + yatak["der"] + 3.0), ic / 2 + tw + yatak["der"] + 3.0
            y_ust = yt + red["G1"] / 2 + 5.0
            ta, ts, tb = S.rulo_canli_milli(r["ad"], W, zincir, z, h["mil_yatak"], red["D"], round(y_alt - y_rulo, 3),
                                            round(y_kad - y_rulo, 3), round(y_ust - y_rulo, 3))
            P.append(Parca("TAHRIK_RULOSU", yer * ta, "satinalma", T["tahrik_rulo"], kutle=_tahrik_rulo_kg(s, h),
                           renk=RENK_RULO, fiyat=f"rulo:{r['ad']}", sade=yer * ts, olcu=yer * tb))
            continue
        P.append(Parca(f"RULO_{i + 1:03d}", yer * ayr, "satinalma", T["rulo"], kutle=h["rulo_kutle"], renk=RENK_RULO,
                       fiyat=f"rulo:{r['ad']}", sade=yer * sade, olcu=yer * boru))
        for yon, ek in ((1, "SAG"), (-1, "SOL")):
            donanim(f"RULO_CIVATA_{i + 1:03d}_{ek}", Pos(x, yon * (ic / 2 + tw), zr) * Rot(-90 * yon, 0, 0) * rc,
                    T["rulo_civata"], rc_kg, f"civata:{r['civata']}")

    # --- Zincir halkaları: komşu halkalar sırayla iç ve dış diş sırasında
    ha, hs = S.zincir_halkasi(zincir, z, s["m"])
    for j in range(len(xs) - 1):
        yer = Pos(xs[j], y_rulo + sira[j % 2], zr)
        P.append(Parca(f"ZINCIR_{j + 1:03d}", yer * ha, "satinalma", T["zincir"], kutle=h["halka_kutle"],
                       renk=RENK_ZINCIR, fiyat=f"zincir:{zincir}", sade=yer * hs))

    # --- Tahrik rulosunun yatakları (şase gövdesinin dış yüzünde, U'nun içinde)
    yatak_kati, yatak_sade = S.yatak_ucfl(h["mil_yatak"])
    yc_boy = _yatak_civata_boyu(s, h)
    ycs = S.civata(yatak["civata"], yc_boy, True, tw + yatak["kal"])
    for yon, ek in ((1, "SAG"), (-1, "SOL")):
        yer = Pos(xk, yon * (ic / 2 + tw), zr) * Rot(0, 0, 0 if yon == 1 else 180)
        P.append(Parca(f"YATAK_{ek}", yer * yatak_kati, "satinalma", T["yatak"], kutle=yatak["kg"], renk=RENK_YATAK,
                       fiyat=f"yatak:{yatak['ad']}", sade=yer * yatak_sade))
        for sx in (1, -1):                      # baş içeride, somun dışarıda
            donanim(f"YATAK_CIVATA_{ek}_{'A' if sx == 1 else 'B'}",
                    Pos(xk + sx * yatak["J"] / 2, yon * ic / 2, zr) * Rot(90 * yon, 0, 0) * ycs,
                    T["yatak_civata"], _civata_kg(yatak["civata"], yc_boy, True), f"civata:{yatak['civata']}")

    # --- Redüktör (mile geçme), motor, tork kolu
    govde = h["motor"][1]
    ra, rs = S.reduktor(red["ad"], govde)
    flans_x = red["G"]
    yer = Pos(xk, yt, zr)
    P.append(Parca("REDUKTOR", yer * ra, "satinalma", T["reduktor"], kutle=red["kg"], renk=RENK_REDUKTOR,
                   fiyat=f"reduktor:{red['ad']}", sade=yer * rs))
    ma, ms, _mboy = S.motor(govde, h["motor"][2], h["motor"][3])
    yer = Pos(xk + flans_x, yt, zr + red["a"])
    P.append(Parca("MOTOR", yer * ma, "satinalma", T["motor"], kutle=h["motor"][4], renk=RENK_MOTOR,
                   fiyat=f"motor:{h['motor'][0]}", sade=yer * ms))
    kesit, kol_boy, _rh = S.tork_kolu_kesit(red["D"], red["a"], red["H1"])
    y_kol = yt - red["L"] / 2 - TORK_KAL           # kolun şaseye bakan yüzü
    P.append(Parca("TORK_KOLU", Pos(xk, y_kol, zr) * extrude(Plane.XZ * kesit, -TORK_KAL), "sac", T["tork_kolu"],
                   renk=RENK_SAC))
    x_sabit, y_flans = xk - kol_boy, ic / 2 + ub
    P.append(Parca("TORK_SABIT", Pos(x_sabit, y_flans + TORK_KAL / 2, alt + uh / 2) * Rot(90, 0, 0)
                   * S.duz_sac(60.0, uh, TORK_KAL, ((0, 0, 13.0),)), "sac", T["tork_sabit"], renk=RENK_SASE, kaynak="YAN_PROFIL"))
    bos = _tork_bosluk(s, h)
    burc = Cylinder(15.0, bos, rotation=(90, 0, 0)) - Cylinder(6.5, bos + 2, rotation=(90, 0, 0))
    P.append(Parca("TORK_BURC", Pos(x_sabit, y_flans + TORK_KAL + bos / 2, zr) * burc, "satinalma", T["tork_burc"],
                   kutle=_burc_kg(bos), renk=RENK_SAC, fiyat="burc"))
    tc_boy = S.civata_boyu("M12", 2 * TORK_KAL + bos)
    donanim("TORK_CIVATA",
            Pos(x_sabit, y_kol + TORK_KAL, zr) * Rot(-90, 0, 0) * S.civata("M12", tc_boy, True, 2 * TORK_KAL + bos),
            T["tork_civata"], _civata_kg("M12", tc_boy, True), "civata:M12")

    # --- Ayak takımları
    kenar, be = aa + 60.0, max(aa, ub)
    taban = S.duz_sac(kenar, kenar, TABAN_KAL, ((bof, 0, 14.0), (-bof, 0, 14.0)))
    baslik = S.duz_sac(kenar, be, BASLIK_KALINLIK, ((bof, 0, 11.0), (-bof, 0, 11.0)))
    ayak_govde = S.kutu_dik(s["ayak"], h["ayak_boy"])
    ayak_kg = K.KUTU[s["ayak"]]["kgm"] * h["ayak_boy"] / 1000.0
    tr_boy = 2 * yc - aa
    travers = S.kutu_yatay(TRAVERS, tr_boy, "y")
    tr_kg = tr["kgm"] * tr_boy / 1000.0
    alt_kot = min(250.0, TABAN_KAL + h["ayak_boy"] / 2)
    dubel = S.civata("M12", TABAN_KAL)
    ac_boy = S.civata_boyu("M10", tf + BASLIK_KALINLIK)
    ac = S.civata("M10", ac_boy, True, tf + BASLIK_KALINLIK)
    for k, x in enumerate(h["istasyon"], start=1):
        for yon, ek in ((1, "SAG"), (-1, "SOL")):
            y = yon * yc
            P.append(Parca(f"TABAN_{k}_{ek}", Pos(x, y, TABAN_KAL / 2) * taban, "sac", T["taban"], renk=RENK_SAC))
            P.append(Parca(f"AYAK_{k}_{ek}", Pos(x, y, TABAN_KAL) * ayak_govde, "profil", T["ayak"], kutle=ayak_kg,
                           renk=RENK_AYAK, boy=h["ayak_boy"]))
            P.append(Parca(f"BASLIK_{k}_{ek}", Pos(x, y, alt - BASLIK_KALINLIK / 2) * baslik, "sac", T["baslik"],
                           renk=RENK_SAC))
            for sx, uc in ((1, "A"), (-1, "B")):
                donanim(f"DUBEL_{k}_{ek}_{uc}", Pos(x + sx * bof, y, TABAN_KAL) * dubel, T["dubel"], 0.08, "dubel")
                donanim(f"AYAK_CIVATA_{k}_{ek}_{uc}", Pos(x + sx * bof, y, alt + tf) * ac, T["ayak_civata"],
                        _civata_kg("M10", ac_boy, True), "civata:M10")
        P.append(Parca(f"UST_TRAVERS_{k}", Pos(x, 0, alt - BASLIK_KALINLIK - tr["a"] / 2) * travers, "profil",
                       T["ust_travers"], kutle=tr_kg, renk=RENK_AYAK, boy=tr_boy))
        if h["alt_bag"]:
            P.append(Parca(f"ALT_BAG_{k}", Pos(x, 0, alt_kot) * travers, "profil", T["enine"], kutle=tr_kg,
                           renk=RENK_AYAK, boy=tr_boy))
    if h["alt_bag"]:
        boyuna_boy = h["aciklik"] - aa
        boyuna = S.kutu_yatay(TRAVERS, boyuna_boy, "x")
        for k in range(len(h["istasyon"]) - 1):
            xm = (h["istasyon"][k] + h["istasyon"][k + 1]) / 2
            for yon, ek in ((1, "SAG"), (-1, "SOL")):
                P.append(Parca(f"BOYUNA_BAG_{k + 1}_{ek}", Pos(xm, yon * yc, alt_kot) * boyuna, "profil", T["boyuna"],
                               kutle=tr["kgm"] * boyuna_boy / 1000.0, renk=RENK_AYAK, boy=boyuna_boy))

    # --- Zincir muhafazası: dişli tarafının üstünü kapatır, şase üst flanşına cıvatalı
    nokta, _alan, mc_say = _muhafaza(s, h)
    P.append(Parca("MUHAFAZA", extrude(Plane.YZ * Polygon(*nokta, align=None), L), "sac", T["muhafaza"],
                   renk=RENK_MUHAFAZA, lazer=False))
    mc = S.civata("M8", 20.0, True, MUHAFAZA_KAL + tf)
    for j in range(mc_say):
        x = 100.0 + j * (L - 200.0) / (mc_say - 1)
        donanim(f"MUHAFAZA_CIVATA_{j + 1}", Pos(x, yc, ust + MUHAFAZA_KAL) * mc, T["muhafaza_civata"],
                _civata_kg("M8", 20.0, True), "civata:M8")
    beklenen = N["rulo_civata"] + N["yatak_civata"] + 1 + N["dubel"] + N["ayak_civata"] + N["muhafaza_civata"]
    assert sum(1 for p_ in P if p_.donanim) == beklenen, "donanım sayısı öngörüyle uyuşmuyor"

    # Makine düşey eksende yarım tur döndürülür: dişli ve tahrik tarafı öne (-Y) gelir, böylece ön görünüş
    # ve 3B görünümün açılış bakışı tahrik grubunu gösterir. Taşıma katı harekettir, kopyalar paylaşılmaya devam eder.
    don = Pos(L, 0, 0) * Rot(0, 0, 180)
    for p_ in P:
        p_.grup = _grup(p_.ad)
        p_.yuzey = _yuzey(p_)
        p_.sekil = don * p_.sekil
        if p_.sade is not None:
            p_.sade = don * p_.sade
        if p_.olcu is not None:
            p_.olcu = don * p_.olcu
    return P


# Montaj ağacındaki alt montajlar: parça adının başına göre (uzun önek önce)
_GRUPLAR = [("YAN_PROFIL", "Şase"), ("RULO_CIVATA", "Rulolar"), ("RULO_", "Rulolar"), ("ZINCIR", "Zincir aktarma"),
            ("TAHRIK_RULOSU", "Tahrik grubu"), ("YATAK", "Tahrik grubu"), ("REDUKTOR", "Tahrik grubu"),
            ("MOTOR", "Tahrik grubu"), ("TORK", "Tahrik grubu"), ("MUHAFAZA", "Muhafaza")]


def _grup(ad):
    return next((g for onek, g in _GRUPLAR if ad.startswith(onek)), "Ayak takımı")


# 3B görünümün malzemesi: parça adının başına göre yüzey sınıfı
_YUZEYLER = [("RULO_", "galvaniz"), ("TAHRIK_RULOSU", "galvaniz"), ("ZINCIR", "siyah"), ("REDUKTOR", "aluminyum"),
             ("TORK_BURC", "celik")]


def _yuzey(p):
    if p.donanim:
        return "galvaniz"
    return next((y for onek, y in _YUZEYLER if p.ad.startswith(onek)), "boyali")


def _tahrik_rulo_kg(s, h):
    """Canlı milli tahrik rulosu: sabit milli rulonun mili yerine boydan boya kalın mil."""
    r = K.RULO[s["rulo"]]
    u, red, yatak = K.UPN[s["upn"]], h["reduktor"], h["yatak"]
    mil_boy = 2 * (h["ic"] / 2 + u["tw"] + yatak["der"] + 3.0)
    uc_boy = h["y_tahrik"] + red["G1"] / 2 + 5.0 - mil_boy / 2
    mil = (math.pi * h["mil_yatak"] ** 2 / 4 * mil_boy + math.pi * red["D"] ** 2 / 4 * uc_boy) * K.RHO_CELIK
    return h["rulo_kutle"] - math.pi * r["mil"] ** 2 / 4 * h["ic"] * K.RHO_CELIK + mil + 0.4


def _burc_kg(boy):
    return math.pi * (15.0**2 - 6.5**2) * boy * K.RHO_CELIK


def secim_ozeti(s):
    r = K.RULO[s["rulo"]]
    zincir, z = r["disli"][s["disli"]]
    return (f"rulo {r['ad']}, zincir {zincir} z={z}, adım {s['m'] * K.ZINCIR[zincir]['p']:g}, yan profil {s['upn']}, "
            f"ayak {s['ayak']}, açıklık ≤ {s['aciklik']:g}"
            + (f", motor {s['motor_kw']:g} kW" if s.get("motor_kw") else ""))


def olcu_denetimi(istek, h, parcalar):
    """Üretilen geometri, istenen ölçüleri gerçekten veriyor mu? (modelden ölçülür)"""
    borular = [p.olcu.bounding_box() for p in parcalar if p.olcu is not None]
    profiller = [p.sekil.bounding_box() for p in parcalar if p.ad.startswith("YAN_PROFIL")]
    ust_kot = max(b.max.Z for b in borular)
    profil_ust = max(b.max.Z for b in profiller)
    boy = max(b.max.X for b in profiller) - min(b.min.X for b in profiller)
    ic = min(b.min.Y for b in profiller if b.min.Y > 0) - max(b.max.Y for b in profiller if b.max.Y < 0)
    boru_en = max(b.max.Y for b in borular) - min(b.min.Y for b in borular)
    return [
        _d("olcu_kot", "Modelden ölçülen taşıma kotu (mm)", round(ust_kot, 2), f"= {h['H']:g}",
           abs(ust_kot - h["H"]) < 0.05),
        _d("olcu_boy", "Modelden ölçülen şase boyu (mm)", round(boy, 2), f"= {h['L']:g}", abs(boy - h["L"]) < 0.05),
        _d("olcu_genislik", "Modelden ölçülen rulo boru boyu (mm)", round(boru_en, 2), f"= {h['W']:g}",
           abs(boru_en - h["W"]) < 0.05, f"Şase gövdeleri arası {ic:.1f} mm"),
        _d("olcu_gomme", "Modelden ölçülen: rulo üstü şase üstünden aşağıda (mm)", round(profil_ust - ust_kot, 2),
           f"= {h['gomme']:g}", abs(profil_ust - ust_kot - h["gomme"]) < 0.05),
    ]


def ek_kalemler(istek, s, h):
    """Modele çizilmeyen ama satın alınan kalemler. Zincir, yatak, cıvata ve muhafaza artık modelde; liste boş."""
    return []


def iscilik(istek, s, h, parcalar):
    """İşlem sayıları, kurulan parçalardan sayılır. Süreler fiyat tablosundaki birim sürelerle çarpılır."""
    ad = [p.ad for p in parcalar]
    ist = len(h["istasyon"])
    kaynakli = ("TABAN", "BASLIK", "UST_TRAVERS", "ALT_BAG", "BOYUNA_BAG")
    return dict(
        kesim=sum(1 for p in parcalar if p.tur == "profil"),
        delik=2 * h["rulo_say"] + 4 + 4 * ist,
        lazer_parca=sum(1 for p in parcalar if p.tur == "sac" and p.lazer),
        bukum=sum(1 for p in parcalar if p.tur == "sac" and not p.lazer),
        kaynak_birlesim=2 * sum(1 for a in ad if a.startswith(kaynakli)) + 2 * ad.count("TORK_SABIT"),
        rulo_montaj=h["rulo_say"],
        civata=sum(1 for p in parcalar if p.donanim),
        tahrik_montaj=1,
    )


# ---------------------------------------------------------------- tasarım uzayı taraması
# Aşağıdaki işlevler model kurmaz; tarama binlerce birleşimi yalnız bunlarla değerlendirir.

SINIR_ADI = {
    "yuk_alti_rulo": "yükün altındaki rulo sayısı", "rulo_araligi": "rulolar arası boşluk",
    "zincir_araligi": "zincir halkaları arası boşluk", "asgari_rulo": "rulo çapı kuralı", "yuk_genislik": "yük eni",
    "rulo_kapasite": "rulo taşıma kapasitesi", "kapasite": "saatlik kapasite", "hiz": "hat hızı",
    "motor": "motor gücü",
    "reduktor": "redüktör torku", "tahrik_mili": "tahrik mili", "zincir_emniyet": "zincir emniyeti",
    "rulo_gomme": "rulo – şase yüksekliği", "zincir_sase": "zincir – şase yüksekliği",
    "yatak_govde": "yatağın şase gövdesine sığması", "sehim": "yan profil sehimi", "gerilme": "yan profil gerilmesi",
    "tahrik_ayak": "tahrik grubu – ayak boşluğu", "tahrik_zemin": "tahrik grubunun zeminden yüksekliği",
    "ayak_boy": "ayak boyu", "burkulma": "ayak burkulması", "narinlik": "ayak narinliği",
}


def secenek_uzayi(istek):
    """Denenecek bütün seçimler: rulo × dişli/zincir × bakla sayısı × yan profil × ayak × istasyon × motor."""
    aralik = max(1.0, float(istek["boy"]) - 2 * UC_PAYI)
    asgari_ist = max(2, math.ceil(aralik / AZAMI_ACIKLIK) + 1)
    for rulo, r in enumerate(K.RULO):
        for di, (zincir, z) in enumerate(r["disli"]):
            adim = K.ZINCIR[zincir]["p"]
            en_az = max(r["d"] + 10.0, K.disli(zincir, z)["zincir_dis"] + 5.0)
            for m in range(math.ceil(en_az / adim), int(AZAMI_ADIM // adim) + 1):
                for upn in K.UPN_SIRA:
                    for ayak in K.KUTU_SIRA:
                        for ist in range(asgari_ist, asgari_ist + 3):
                            aciklik = float(math.ceil(aralik / (ist - 1)))
                            for kademe in MOTOR_KADEME:
                                yield dict(rulo=rulo, disli=di, m=m, upn=upn, ayak=ayak, aciklik=aciklik,
                                           motor_kademe=kademe)


def aday_anahtari(s, h):
    """Aynı makineyi veren seçimler tek aday sayılır."""
    return (s["rulo"], s["disli"], s["m"], s["upn"], s["ayak"], len(h["istasyon"]), h["motor_kw"])


def secimi_sabitle(s, h):
    """Hesabın seçtiği motoru seçime yazar; aday artık yük değişse de aynı makinedir."""
    sabit = {k: v for k, v in s.items() if k != "motor_kademe"}
    sabit["motor_kw"] = h["motor_kw"]
    return sabit


def aday_ozeti(s, h):
    return (f"Rulo {K.RULO[s['rulo']]['ad']}, adım {h['adim']:g} mm ({h['rulo_say']} rulo), zincir {h['zincir']} · "
            f"{s['upn']} · ayak {s['ayak']}, {len(h['istasyon'])} istasyon · motor {h['motor_kw']:g} kW, "
            f"{h['reduktor']['ad']}")


def aday_kisa(s, h):
    """Tablo satırına sığan özet."""
    return (f"{K.RULO[s['rulo']]['ad']} · {h['zincir']} · adım {h['adim']:g} · {s['upn']} · ayak {s['ayak']} "
            f"×{len(h['istasyon'])} · {h['motor_kw']:g} kW")


def yuk_olcekle(istek, kat):
    """Birim yük kütlesi 'kat' katına çıkmış istek (yük yedeği hesabı için)."""
    return dict(istek, yuk=dict(istek["yuk"], kutle=float(istek["yuk"]["kutle"]) * kat))


def yedek_aciklamasi(istek, kat, sinirlayan):
    """Yük yedeğinin belgeye yazılan cümlesi."""
    kg = math.floor(float(istek["yuk"]["kutle"]) * kat)
    if sinirlayan is None:
        return f"×{kat:g} ve üstü: birim yük {kg} kg olsa da bütün hesap denetimleri geçer"
    return f"×{kat:g}: birim yük {kg} kg olana kadar bütün hesap denetimleri geçer (sınırlayan: {sinirlayan})"


def kalemler(istek, s, h):
    """Model kurulmadan malzeme listesi: modelle() ile aynı parçalar, ağırlıklar formülle.

    Seçilen aday kurulduktan sonra motor bu öngörüyü modelden çıkan listeyle karşılaştırır."""
    r = K.RULO[s["rulo"]]
    u = K.UPN[s["upn"]]
    ak = K.KUTU[s["ayak"]]
    tr = K.KUTU[TRAVERS]
    aa = ak["a"]
    red, yatak = h["reduktor"], h["yatak"]
    T, N = _tanimlar(s, h), _sayilar(s, h)
    rho = K.RHO_CELIK
    tr_boy = h["ic"] + u["b"] - aa
    bos = _tork_bosluk(s, h)
    rc_boy, yc_boy = _rulo_civata_boyu(s), _yatak_civata_boyu(s, h)
    tc_boy = S.civata_boyu("M12", 2 * TORK_KAL + bos)
    ac_boy = S.civata_boyu("M10", u["tf"] + BASLIK_KALINLIK)
    kol_alan = S.tork_kolu_kesit(red["D"], red["a"], red["H1"])[0].area
    _nokta, muh_alan, _say = _muhafaza(s, h)

    def satin(tanim, adet, kg, fiyat):
        return dict(tur="satinalma", tanim=tanim, adet=adet, kg=kg, fiyat=fiyat)

    def profil(tanim, boy, adet, kgm):
        return dict(tur="profil", tanim=tanim, boy=boy, adet=adet, kg=kgm * boy / 1000.0)

    def sac(tanim, adet, hacim):
        return dict(tur="sac", tanim=tanim, adet=adet, kg=hacim * rho)

    return [
        profil(T["yan"], h["L"], 2, u["kgm"]),
        satin(T["tahrik_rulo"], 1, _tahrik_rulo_kg(s, h), f"rulo:{r['ad']}"),
        satin(T["rulo"], N["rulo"], h["rulo_kutle"], f"rulo:{r['ad']}"),
        satin(T["rulo_civata"], N["rulo_civata"], _civata_kg(r["civata"], rc_boy), f"civata:{r['civata']}"),
        satin(T["zincir"], N["zincir"], h["halka_kutle"], f"zincir:{h['zincir']}"),
        satin(T["yatak"], N["yatak"], yatak["kg"], f"yatak:{yatak['ad']}"),
        satin(T["yatak_civata"], N["yatak_civata"], _civata_kg(yatak["civata"], yc_boy, True), f"civata:{yatak['civata']}"),
        satin(T["reduktor"], 1, red["kg"], f"reduktor:{red['ad']}"),
        satin(T["motor"], 1, h["motor"][4], f"motor:{h['motor'][0]}"),
        sac(T["tork_kolu"], 1, kol_alan * TORK_KAL),
        sac(T["tork_sabit"], 1, (60.0 * u["h"] - math.pi * 6.5**2) * TORK_KAL),
        satin(T["tork_burc"], 1, _burc_kg(bos), "burc"),
        satin(T["tork_civata"], 1, _civata_kg("M12", tc_boy, True), "civata:M12"),
        sac(T["taban"], N["taban"], ((aa + 60.0) ** 2 - 2 * math.pi * 7.0**2) * TABAN_KAL),
        profil(T["ayak"], h["ayak_boy"], N["ayak"], ak["kgm"]),
        sac(T["baslik"], N["baslik"], ((aa + 60.0) * max(aa, u["b"]) - 2 * math.pi * 5.5**2) * BASLIK_KALINLIK),
        satin(T["dubel"], N["dubel"], 0.08, "dubel"),
        satin(T["ayak_civata"], N["ayak_civata"], _civata_kg("M10", ac_boy, True), "civata:M10"),
        profil(T["ust_travers"], tr_boy, N["ust_travers"], tr["kgm"]),
        profil(T["enine"], tr_boy, N["enine"], tr["kgm"]),
        profil(T["boyuna"], h["aciklik"] - aa, N["boyuna"], tr["kgm"]),
        sac(T["muhafaza"], 1, muh_alan * h["L"]),
        satin(T["muhafaza_civata"], N["muhafaza_civata"], _civata_kg("M8", 20.0, True), "civata:M8"),
    ]


def islem_ongoru(istek, s, h):
    """iscilik() ile aynı sayılar, parça listesi olmadan."""
    N = _sayilar(s, h)
    ist = N["ist"]
    return dict(
        kesim=2 + N["ayak"] + N["ust_travers"] + N["enine"] + N["boyuna"],
        delik=2 * N["n"] + 4 + 4 * ist,
        lazer_parca=N["taban"] + N["baslik"] + 2,
        bukum=1,
        kaynak_birlesim=2 * (N["taban"] + N["baslik"] + N["ust_travers"] + N["enine"] + N["boyuna"]) + 2,
        rulo_montaj=N["n"],
        civata=N["rulo_civata"] + N["yatak_civata"] + 1 + N["dubel"] + N["ayak_civata"] + N["muhafaza_civata"],
        tahrik_montaj=1,
    )


def resim_bilgisi(istek, s, h):
    """Teknik resim ve teklif için ürüne özgü bilgiler."""
    r = K.RULO[s["rulo"]]
    red = h["reduktor"]
    xk = h["L"] - h["x_tahrik"]                       # model yarım tur döndürüldüğü için tahrik sağ uçtadır
    komsu = xk - h["adim"] if h["kd"] + 1 < h["rulo_say"] else xk + h["adim"]
    return dict(
        urun=AD,
        istasyonlar=h["istasyon"], kot=h["H"], boy=h["L"], faydali_genislik=h["W"],
        detay=dict(x=(xk - 480.0, xk + 300.0), z=(h["H"] - 300.0, h["H"] + 120.0),
                   olcu=(min(xk, komsu), max(xk, komsu), h["H"], f"{h['adim']:g}")),
        ust_not=f"{h['rulo_say']} rulo × adım {h['adim']:g} mm · zincir {h['zincir']}, halka {h['bakla']} bakla",
        ozellikler=[
            ("Boy × faydalı genişlik × taşıma kotu", f"{h['L']:g} × {h['W']:g} × {h['H']:g} mm"),
            ("Rulo", f"{h['rulo_say']} adet {r['ad']}, adım {h['adim']:g} mm, rulman {r['rulman']}"),
            ("Zincir", f"{h['zincir']}, çift dişli z={h['z']}, halka {h['bakla']} bakla, emniyet {h['zincir_emniyet']:.0f}"),
            ("Yan profil / ayak", f"{s['upn']} / kutu profil {s['ayak']}, {len(h['istasyon'])} istasyon"),
            ("Motor / redüktör", f"{h['motor_kw']} kW IEC {h['motor'][1]} / {red['ad']} i={h['oran']:g}, çıkış {h['tork']:.0f} Nm"),
            ("Tahrik mili / yatak", f"Ø{h['mil_yatak']} (redüktörde Ø{red['D']}) / 2 × {h['yatak']['ad']}"),
            ("Hat hızı / kapasite", f"{h['hiz']:.1f} m/dk / {h['kapasite']:.0f} adet/saat"),
            ("Tasarım yükü", f"{h['yuk_adet']} adet × {istek['yuk']['kutle']:g} kg = {h['yuk_kutle']:.0f} kg"),
        ],
    )


def rapor_ozeti(istek, s, h):
    """Arayüzün ve raporun gösterdiği özet satırlar: [etiket, değer]."""
    r = K.RULO[s["rulo"]]
    red = h["reduktor"]
    return [
        ["Boy × faydalı genişlik × taşıma kotu", f"{h['L']:g} × {h['W']:g} × {h['H']:g} mm"],
        ["Rulo", f"{h['rulo_say']} adet {r['ad']}, adım {h['adim']:g} mm"],
        ["Zincir", f"{h['zincir']}, çift dişli z={h['z']}, halka {h['bakla']} bakla, emniyet {h['zincir_emniyet']:.0f}"],
        ["Şase / ayak", f"{s['upn']} / kutu profil {s['ayak']}, {len(h['istasyon'])} istasyon"],
        ["Hat hızı", f"{h['hiz']:.1f} m/dk" + (f" (istenen {h['hiz_hedef']:g})" if istek.get("hiz") else "")],
        ["Kapasite", f"{h['kapasite']:.0f} adet/saat"],
        ["Tahrik", f"{h['motor_kw']:g} kW IEC {h['motor'][1]}, {red['ad']} i={h['oran']:g}, çıkış {h['tork']:.0f} Nm"],
        ["Çekme kuvveti / gereken güç", f"{h['kuvvet']:.0f} N / {h['guc_gerek']:.2f} kW"],
        ["Tahrik mili / yatak", f"Ø{h['mil_yatak']} (redüktörde Ø{red['D']}) / 2 × {h['yatak']['ad']}"],
        ["Tasarım yükü", f"{h['yuk_adet']} adet × {istek['yuk']['kutle']:g} kg = {h['yuk_kutle']:.0f} kg"],
    ]


def kesim_notlari(istek, s, h):
    r = K.RULO[s["rulo"]]
    u = K.UPN[s["upn"]]
    cv, ycv = K.CIVATA[r["civata"]], K.CIVATA[h["yatak"]["civata"]]
    bof = K.KUTU[s["ayak"]]["a"] / 2 + 16.0
    return [
        f"{s['upn']} yan profil: gövdede {h['rulo_say']} rulo ekseni, ilk eksen baştan {h['x0']:g} mm, "
        f"adım {h['adim']:g} mm, eksenler gövde ortasında (alttan {u['h'] / 2:g} mm).",
        f"Rulo delikleri Ø{cv['d'] + 1:g} ({r['civata']} cıvata). Tahrik ucundan {h['kd'] + 1}. eksen tahrik rulosudur: "
        f"Ø{h['mil_yatak'] + 4:g} mil deliği ve iki yanında {h['yatak']['J'] / 2:g} mm'de Ø{ycv['d'] + 1:g} yatak cıvata deliği.",
        f"Alt flanşta her ayak istasyonunda 2 × Ø11 delik: istasyon ekseninden ±{bof:g} mm, flanş ortasında.",
        "Sağ ve sol profil ayna simetriğidir.",
    ]
