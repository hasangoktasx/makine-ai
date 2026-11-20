"""Ürün ailesi paketi: ısıtmalı, ceketli, karıştırıcılı tank (benmari kazan), atmosferik.

Girdi ihtiyaçtır: faydalı hacim, hedef sıcaklık ve ısınma süresi, ürün yoğunluğu, boşaltma yüksekliği.

Sahadaki düzen (bu paketin kurduğu makine):
  - İç gövde: paslanmaz silindir ve hafif konik taban; ürün tabanın ortasındaki flanşlı ağızdan, kelebek vanadan boşalır.
  - Ceket: iç gövdeyi sıvı seviyesine kadar saran ikinci gövde. Aradaki boşluk su kanalıdır (benmari); ceket
    atmosfere açıktır, dolum ve havalık borusu üstte, boşaltma tapası en altta.
  - Isıtma: ceketin alt odasına yatay giren vidalı daldırma rezistanslar (üç fazı dengelemek için 3'ün katı adet).
    Rezistanslar ürüne değil ceket suyuna dalar; ürün yanmaz.
  - İzolasyon: ceketin silindirik kısmında 50 mm taş yünü ve paslanmaz kaplama sacı. Rezistans kuşağı servis için açıktır.
  - Taban gergileri: sığ konik iç ve dış taban, ceket basıncında düz sac gibi çalışır; aralarına gergi pimleri kaynaklıdır.
  - Karıştırıcı: üstte iki UPN'den köprü; köprü plakasında flanşlı yatak, fenerin üstünde delik milli sonsuz vidalı
    redüktör ve motor. Mil redüktöre alttan girer, omuzla dayanır, üstten pul ve cıvatayla çekilir. Milin ucunda
    45° eğik dört kanatlı türbin; iç gövdede dört dalgakıran.
  - Köprünün iki yanında yarım ay kapaklar. Ayaklar kutu profil; cekete bindirme sacıyla kaynaklı, tabanı dübelli.

Bu aile taranmaz: seçimi (çap, sac kalınlıkları, ayak, köprü, mil) sec() kurallarla yapar; her seçim hesap
denetimlerinden, kurulan model de paketten bağımsız geometri denetiminden geçer.
"""
import math

from build123d import Box, Circle, Cylinder, Pos, Rectangle, Rot, extrude, mirror, Plane

from cekirdek import katalog as K
from cekirdek import standart as S
from cekirdek import yapi as Y

AD = "Isıtmalı karıştırıcılı tank"
ACIKLAMA = ("Ceketli, rezistanslı, karıştırıcılı paslanmaz tank (benmari kazan): ürünü ısıtır ve karıştırır, "
            "alttan vanayla boşaltır.")
ORNEK = "500 litre ısıtmalı karıştırıcılı tank, 80 dereceye 2 saatte ısıtacak, boşaltma yüksekliği 40 cm."
ANAHTAR = [r"tank", r"kazan", r"karıştırıcı", r"mikser", r"reakt[öo]r", r"ceketli", r"benmari", r"ısıtmalı", r"litre"]
ALANLAR = {
    "hacim_l": dict(ad="Faydalı hacim", birim="L", alt=100, ust=5000, zorunlu=True, sinif="hacim"),
    "sicaklik_c": dict(ad="Hedef sıcaklık", birim="°C", alt=30, ust=90, zorunlu=False, varsayilan=80,
                       sinif="sicaklik", soz=r"sıcaklı"),
    "isinma_dk": dict(ad="Isınma süresi", birim="dk", alt=20, ust=600, zorunlu=False, varsayilan=120, sinif="sure",
                      soz=r"ısınma|süre"),
    "yogunluk_kg_m3": dict(ad="Ürün yoğunluğu", birim="kg/m³", alt=500, ust=1800, zorunlu=False, varsayilan=1000,
                           sinif="yogunluk", soz=r"yoğunlu"),
    "devir_d_dk": dict(ad="Karıştırıcı devri", birim="d/dk", alt=20, ust=300, zorunlu=False, varsayilan=None,
                       sinif="devir", soz=r"devir|karıştırıcı devri"),
    "bosaltma_mm": dict(ad="Boşaltma ağzı yüksekliği", birim="mm", alt=250, ust=1500, zorunlu=False, varsayilan=400,
                        sinif="uzunluk", soz=r"boşaltma|çıkış|yerden|yüksek"),
}

# Tasarım sabitleri
EGIM = 10.0             # konik tabanın yatayla açısı, derece
CEKET_ARALIK = 40.0     # iç gövde – ceket arası su kanalı, mm
IZOLASYON = 50.0        # taş yünü kalınlığı, mm
KAPLAMA_KAL = 1.0       # izolasyon kaplama sacı, mm
AGIZ_LAMA = (50.0, 6.0)  # ağız çemberi lama kesiti (en, kalınlık)
HD_HEDEF = 1.0          # sıvı yüksekliği / çap hedefi
HD_SINIR = (0.8, 1.7)   # (düz gövde + koni) / çap için kabul edilen aralık
KANAT_ORANI = 0.4       # kanat çapı / tank çapı
UC_HIZI = 3.5           # devir verilmezse kanat uç hızı, m/s (orta şiddette karıştırma)
SERVIS = 1.5            # karıştırıcı servis katsayısı
DEVIR_SAPMA = 0.15
CEKET_BASINC = 0.05     # MPa; ceket atmosfere açık, havalık tıkanmasına karşı tasarım basıncı 0,5 bar
BURKULMA_EMNIYET = 3.0
GERGI_CAP = 16.0        # ceket tabanlarını birbirine bağlayan gergi pimi, mm
GERGI_C = 2.1           # gergili düz yüzey formülünde kaynaklı pim katsayısı
MIL_GERILME = 60.0      # MPa; paslanmaz mil, yorulma ve kama kanalı için düşük tutuldu
KRITIK_ORAN = 0.6       # çalışma devri / birinci kritik devir üst sınırı
MIL_NARINLIK = 40.0     # konsol boyu / mil çapı üst sınırı (uygulama kuralı)
T_ORTAM = 20.0          # °C; başlangıç ve ortam sıcaklığı
T_CEKET = 95.0          # °C; ısınma sırasında ceket suyunun sıcaklığı (atmosferik, kaynamadan)
U_CEKET = 400.0         # W/m2K; su ceketi – karıştırılan sıvı arası toplam ısı geçiş katsayısı (temkinli)
U_IZOLE, U_ACIK = 0.8, 9.0   # W/m2K; izoleli ve çıplak yüzeyden ortama kayıp
TABAN_KAL = 10.0
BINDIRME_KAL = 6.0
KOPRU_PLAKA = 10.0
FENER_KAL = 8.0
YATAY_YUK = 0.2         # ayak hesabında yatay kuvvet / dolu ağırlık
STUB = 60.0             # vananın altındaki çıkış ağzının boyu
BOYUN = 70.0            # ceket tabanı ile çıkış flanşı arası (cıvata ve kaynak payı)
MOTOR_YON = 0.0         # motor +X yönüne bakar

VARSAYIMLAR = [
    "Tank atmosferiktir (basınçlı kap değildir); ceket atmosfere açık su ceketidir. Basınçlı buhar ya da kızgın yağ "
    "için bu tasarım kullanılmaz.",
    f"Ürünün özgül ısısı su gibi ({K.CP_SU:g} J/kgK) alındı; başlangıç ve ortam sıcaklığı {T_ORTAM:g} °C. "
    f"Isı geçişi için ceket suyu {T_CEKET:g} °C ve U = {U_CEKET:g} W/m²K kabul edildi.",
    f"Karıştırıcı gücü türbülanslı akışta 45° eğik dört kanatlı türbin için güç sayısı {K.KANAT_GUC_SAYISI} ile, "
    f"su benzeri akışkan için hesaplandı; servis katsayısı {SERVIS}. Koyu (viskoz) ürünlerde yeniden hesaplanmalıdır.",
    f"İç gövdenin ceket basıncına karşı burkulması kısa silindir formülüyle (Windenburg–Trilling), {BURKULMA_EMNIYET:g} "
    f"emniyetle ve {CEKET_BASINC * 10:g} bar ceket tasarım basıncıyla denetlendi.",
    "Konik tabanlar sığ olduğu için düz yüzey gibi çalışır: iç ve dış taban gergi pimleriyle birbirine bağlandı; pim "
    f"aralığı gergili düz yüzey formülüyle (aralık ≤ t·√(C·S/P), C = {GERGI_C:g}) belirlendi.",
    "Mil, alt yatakta ankastre konsol kabul edilerek eğilme + burulma ve birinci kritik devir için denetlendi.",
    "Rezistans, vana, flanş ve boru ölçüleri standart ya da yaygın katalog değerleridir; sipariş edilen ürünün "
    "kataloğuyla doğrulanmalıdır. Elektrik panosu, termostat, seviye şalteri, sıcaklık duyargası ve kablolama çizilmedi.",
    "Kaynak dikişleri, menteşe ve contalar modele çizilmedi.",
]


def _d(kod, ad, deger, sinir, gecti, aciklama="", uyari=False):
    sonuc = "GEÇTİ" if gecti else ("UYARI" if uyari else "KALDI")
    return dict(kod=kod, ad=ad, deger=deger, sinir=sinir, sonuc=sonuc, aciklama=aciklama)


def tamamla(v):
    """Verilmeyen isteğe bağlı alanları kabul edilen değerle doldurur; kabulleri tek notta toplar."""
    kabul = []
    for alan, t in ALANLAR.items():
        if v.get(alan) is None and t.get("varsayilan") is not None:
            v[alan] = t["varsayilan"]
            kabul.append(f"{t['ad'].replace('I', 'ı').replace('İ', 'i').lower()} {t['varsayilan']:g} {t['birim']}")
    notlar = ["Verilmeyen değerler kabul edildi: " + ", ".join(kabul) + ". Farklıysa yazın ya da formdan değiştirin."] if kabul else []
    if v.get("devir_d_dk") is None:
        notlar.append(f"Karıştırıcı devri verilmedi; kanat uç hızı {UC_HIZI:g} m/s olacak şekilde seçilecek.")
    return notlar


def istek_kur(v):
    istek = dict(hacim=v["hacim_l"], sicaklik=v["sicaklik_c"], isinma=v["isinma_dk"], yogunluk=v["yogunluk_kg_m3"],
                 bosaltma=v["bosaltma_mm"])
    if v.get("devir_d_dk") is not None:
        istek["devir"] = v["devir_d_dk"]
    return istek


# ---------------------------------------------------------------- seçim
_YUKSELT = {   # kalan denetim -> büyütülecek seçim
    "sac_ic": "sac_ic", "ic_burkulma": "sac_ic", "sac_ceket": "sac_ceket", "ceket_gerilme": "sac_ceket",
    "ayak_burkulma": "ayak", "ayak_narinlik": "ayak", "ayak_yatay": "ayak", "ayak_kural": "ayak",
    "kopru_sehim": "kopru", "kopru_en": "kopru", "kopru_oran": "kopru",
    "mil_kademe": "mil", "mil_gerilme": "mil", "mil_kritik": "mil", "mil_narinlik": "mil",
}
_SIRALAR = dict(sac_ic=K.SAC_KALINLIK, sac_ceket=K.SAC_KALINLIK, ayak=K.KUTU_SIRA, kopru=K.UPN_SIRA, mil=K.YATAK_SIRA)


def sec(istek):
    """Seçimi kurallarla yapar: hacimden çap, sonra her kalan denetim için ilgili ölçü katalogda bir boy büyütülür."""
    hedef = (4.0 * float(istek["hacim"]) * 1e6 / (math.pi * HD_HEDEF)) ** (1.0 / 3.0)
    s = dict(cap=min(K.TANK_CAP, key=lambda d: abs(d - hedef)), sac_ic=K.SAC_KALINLIK[0], sac_ceket=K.SAC_KALINLIK[0],
             ayak=K.KUTU_SIRA[0], kopru=K.UPN_SIRA[0], mil=K.YATAK_SIRA[0])
    for _ in range(80):
        kalan = [d["kod"] for d in hesapla(istek, s)["denetimler"] if d["sonuc"] == "KALDI"]
        degisti = False
        if "oran" in kalan:
            i = K.TANK_CAP.index(s["cap"])
            h = hesapla(istek, s)
            j = i + (1 if h["oran"] > HD_SINIR[1] else -1)
            if 0 <= j < len(K.TANK_CAP):
                s["cap"], degisti = K.TANK_CAP[j], True
        for kod in kalan:
            anahtar = _YUKSELT.get(kod)
            if not anahtar or degisti:
                continue
            sira = _SIRALAR[anahtar]
            i = sira.index(s[anahtar])
            if i + 1 < len(sira):
                s[anahtar], degisti = sira[i + 1], True
        if not degisti:
            break
    return s


def secim_ozeti(s):
    return (f"iç çap Ø{s['cap']:g}, iç sac {s['sac_ic']:g} mm, ceket sacı {s['sac_ceket']:g} mm, ayak {s['ayak']}, "
            f"köprü {s['kopru']}, mil Ø{s['mil']}")


# ---------------------------------------------------------------- hesap
def _acilar(n_isitici, n_ayak):
    """Ayak ve rezistans açıları: rezistanslar eşit aralıkla, ayaklardan en uzak olacak şekilde kaydırılır.
    (ayak açıları, rezistans açıları, en küçük ayak–rezistans açısı)"""
    ayak = [90.0 + i * 360.0 / n_ayak for i in range(n_ayak)] if n_ayak == 3 else [45.0 + i * 90.0 for i in range(4)]
    en_iyi = (-1.0, 0.0)
    adim = 360.0 / n_isitici
    for k in range(int(adim * 2)):
        o = k / 2.0
        uzak = min(abs((o + i * adim - a + 180.0) % 360.0 - 180.0) for i in range(n_isitici) for a in ayak)
        if uzak > en_iyi[0] + 1e-9:
            en_iyi = (uzak, o)
    return ayak, [en_iyi[1] + i * adim for i in range(n_isitici)], en_iyi[0]


def _tahrik(p_mil_kw, oran, devir):
    """Motor ve redüktör: küçükten büyüğe, o boyun verimiyle. (motor, redüktör ya da None, tork Nm, gereken kW, verim)"""
    son = None
    for r in K.REDUKTOR:
        if oran not in r["T2"]:
            continue
        verim = r["verim"][oran]
        p_gerek = p_mil_kw / verim * SERVIS
        motor = next((mt for mt in K.MOTOR if mt[0] >= p_gerek), None)
        if motor is None:
            son = son or (K.MOTOR[-1], None, K.MOTOR[-1][0] * 9550.0 / devir * verim, p_gerek, verim, r)
            continue
        tork = motor[0] * 9550.0 / devir * verim
        son = (motor, None, tork, p_gerek, verim, r)
        if r["T2"][oran] >= tork and motor[1] in r["iec"]:
            return motor, r, tork, p_gerek, verim, r
    return son


def hesapla(istek, s):
    V = float(istek["hacim"])                     # L
    T, t_dk, rho = float(istek["sicaklik"]), float(istek["isinma"]), float(istek["yogunluk"])
    bos = float(istek["bosaltma"])
    D, ti, tj = float(s["cap"]), float(s["sac_ic"]), float(s["sac_ceket"])
    R = D / 2.0
    tg = math.tan(math.radians(EGIM))
    den = []

    # --- İç gövde geometrisi
    dn = 50 if V <= 2000 else 65 if V <= 4000 else 80
    r0 = K.BORU[dn]["d"] / 2.0
    hk = (R - r0) * tg                                             # koni yüksekliği
    v_koni = math.pi * hk * (R**2 + R * r0 + r0**2) / 3.0          # mm3
    h_sivi = (V * 1e6 - v_koni) / (math.pi * R**2)                 # silindirdeki sıvı yüksekliği
    pay = max(100.0, 10.0 * round(0.12 * D / 10.0))                # sıvı üstü boşluk
    Hs = 10.0 * math.ceil((max(h_sivi, 0.0) + pay) / 10.0)         # düz gövde boyu
    oran_hd = (Hs + hk) / D
    v_brut = (v_koni + math.pi * R**2 * Hs) / 1e6
    den.append(_d("oran", "Gövde boyu / çap oranı", round(oran_hd, 2), f"{HD_SINIR[0]:g} – {HD_SINIR[1]:g}",
                  HD_SINIR[0] <= oran_hd <= HD_SINIR[1], f"Düz gövde {Hs:g} mm + koni {hk:.0f} mm, iç çap Ø{D:g}"))
    den.append(_d("hacim", "Brüt hacim (L)", round(v_brut), f"≥ {V * 1.1:.0f}", v_brut >= V * 1.1,
                  f"Faydalı {V:g} L dolulukta sıvı üstünde {Hs - h_sivi:.0f} mm boşluk kalır"))
    asgari_ic = 3.0 if D <= 1000 else 4.0 if D <= 1600 else 5.0
    asgari_cek = 3.0 if D <= 1600 else 4.0
    den.append(_d("sac_ic", "İç gövde sac kalınlığı (mm)", ti, f"≥ {asgari_ic:g}", ti >= asgari_ic,
                  "Uygulama kuralı: ceketli gövdede kaynak çekmesi ve biçim rijitliği için asgari kalınlık"))
    den.append(_d("sac_ceket", "Ceket sac kalınlığı (mm)", tj, f"≥ {asgari_cek:g}", tj >= asgari_cek, "Uygulama kuralı"))

    # --- Ceket
    Rj = R + ti + CEKET_ARALIK                                     # ceketin iç yarıçapı
    Rjo = Rj + tj
    h_ceket = 10.0 * math.floor(min(max(h_sivi, 100.0), Hs - 60.0) / 10.0)    # ceketin iç gövde kenarından yukarı boyu
    p_dis = CEKET_BASINC + K.RHO_SU * K.G * (h_ceket + hk) / 1e9   # MPa: tasarım basıncı + su sütunu
    td = ti / D
    p_kr = (2.42 * K.E_PASLANMAZ / (1 - 0.3**2) ** 0.75 * td**2.5 / max(h_ceket / D - 0.45 * math.sqrt(td), 0.05))
    den.append(_d("ic_burkulma", "İç gövde burkulma emniyeti (ceket basıncı)", round(p_kr / p_dis, 1),
                  f"≥ {BURKULMA_EMNIYET:g}", p_kr / p_dis >= BURKULMA_EMNIYET,
                  f"Dış basınç {p_dis * 10:.2f} bar, kritik basınç {p_kr * 10:.1f} bar (kısa silindir, {ti:g} mm sac)"))
    cevre = p_dis * 2 * Rj / (2 * tj)
    den.append(_d("ceket_gerilme", "Ceket sacı çevresel gerilmesi (MPa)", round(cevre, 1),
                  f"≤ {K.AKMA_PASLANMAZ / 1.5:.0f}", cevre <= K.AKMA_PASLANMAZ / 1.5))

    # --- Karıştırıcı: devir, güç, motor, redüktör
    d_kanat = 10.0 * round(KANAT_ORANI * D / 10.0)
    n_hedef = float(istek["devir"]) if istek.get("devir") else UC_HIZI / (math.pi * d_kanat / 1000.0) * 60.0
    oranlar = sorted(K.REDUKTOR[1]["T2"])
    oran = min(oranlar, key=lambda x: abs(K.MOTOR_DEVIR / x - n_hedef))
    devir = K.MOTOR_DEVIR / oran
    uc = math.pi * d_kanat / 1000.0 * devir / 60.0
    if istek.get("devir"):
        sapma = abs(devir - n_hedef) / n_hedef
        den.append(_d("devir", "Gerçekleşen karıştırıcı devri (d/dk)", round(devir, 1),
                      f"{n_hedef * (1 - DEVIR_SAPMA):.0f} – {n_hedef * (1 + DEVIR_SAPMA):.0f}", sapma <= DEVIR_SAPMA,
                      f"İstenen {n_hedef:g} d/dk; katalogdaki en yakın redüktör oranı {oran:g}"))
    den.append(_d("uc_hizi", "Kanat uç hızı (m/s)", round(uc, 2), "≤ 6", uc <= 6.0,
                  f"Kanat Ø{d_kanat:g}, {devir:.0f} d/dk"))
    p_mil = K.KANAT_GUC_SAYISI * rho * (devir / 60.0) ** 3 * (d_kanat / 1000.0) ** 5 / 1000.0      # kW
    motor, red, tork, p_gerek, verim, aday_red = _tahrik(p_mil, oran, devir)
    den.append(_d("motor", "Gerekli motor gücü (kW)", round(p_gerek, 3), f"≤ {motor[0]}", p_gerek <= motor[0],
                  f"Kanat gücü {p_mil * 1000:.0f} W, servis katsayısı {SERVIS}, redüktör verimi {verim:.2f}"))
    den.append(_d("reduktor", "Redüktör çıkış torku (Nm)", round(tork, 1), f"≤ {aday_red['T2'][oran]:g}",
                  red is not None, (f"{red['ad']} i={oran:g}, delik mil Ø{red['D']}" if red else
                                    f"IEC {motor[1]} motoru kabul eden ve bu torku taşıyan redüktör katalogda yok")))
    red = red or aday_red
    ustte = h_sivi - (D / 3.0 - hk)                                 # kanadın üstündeki sıvı
    den.append(_d("dalma", "Kanadın üstündeki sıvı yüksekliği (mm)", round(ustte), f"≥ {0.5 * d_kanat:.0f}",
                  ustte >= 0.5 * d_kanat, "Girdap oluşmaması için kanat çapının yarısı kadar sıvı örtüsü"))

    # --- Rezistanslar
    n_ayak = 3 if D <= 1100 else 4
    m_urun = V * rho / 1000.0
    alan_sil = 2 * math.pi * R * min(h_ceket, max(h_sivi, 0.0)) / 1e6          # ısı geçen ıslak alan, m2
    alan_koni = math.pi * (R + r0) * math.hypot(R - r0, hk) / 1e6
    alan_isi = alan_sil + alan_koni
    oda_on = 170.0                                                              # ilk tahmin; aşağıda kesinleşir
    v_ceket = (math.pi * (Rj**2 - (R + ti) ** 2) * h_ceket + math.pi * Rj**2 * oda_on) / 1e9   # m3
    m_ceket_su = v_ceket * K.RHO_SU
    m_sac = (2 * math.pi * R * Hs * ti + 2 * math.pi * Rj * (h_ceket + oda_on) * tj
             + math.pi * R**2 * ti + math.pi * Rj**2 * tj) * K.RHO_PASLANMAZ
    dT = T - T_ORTAM
    enerji = (m_urun * K.CP_SU + m_ceket_su * K.CP_SU + m_sac * K.CP_CELIK) * dT            # J
    alan_izole = 2 * math.pi * (Rjo + IZOLASYON) * h_ceket / 1e6
    alan_acik = (2 * math.pi * Rjo * oda_on + math.pi * Rjo**2 + math.pi * R**2) / 1e6      # kuşak, taban, üst
    kayip = (U_IZOLE * alan_izole + U_ACIK * alan_acik) * (dT / 2.0 + 10.0) / 1000.0         # kW, ısınma ortalaması
    p_isi = enerji / (t_dk * 60.0) / 1000.0 + kayip                                          # kW
    cikinti = 25.0                                                    # manşonun ceket dış yüzünden taşması
    boy_azami = Rjo + cikinti - r0 - 30.0                             # uç, çıkış borusuna 30 mm kala biter
    kutu_a = K.KUTU[s["ayak"]]["a"]

    def yay_boslugu(n, rz):
        """Rezistans manşonu ile ayak bindirme sacı arasında ceket çevresinde kalan yay ve gereken en az değer."""
        return (math.radians(_acilar(n, n_ayak)[2]) * Rjo,
                kutu_a / 2.0 + 25.0 + K.MANSON[rz["dis"]]["D"] / 2.0 + 15.0)

    secilen = None
    for n in (3, 6, 9, 12):                       # üç fazı dengelemek için 3'ün katı
        for rz in K.REZISTANS:
            yay, gerek = yay_boslugu(n, rz)
            if rz["boy"] <= boy_azami and n * rz["kw"] >= p_isi and yay >= gerek:
                secilen = (n, rz)
                break
        if secilen:
            break
    isi_ok = secilen is not None
    if not secilen:
        sigan = [rz for rz in K.REZISTANS if rz["boy"] <= boy_azami] or K.REZISTANS[:1]
        secilen = (12, sigan[-1])
    n_isi, rz = secilen
    den.append(_d("isitici_guc", "Kurulu ısıtma gücü (kW)", round(n_isi * rz["kw"], 1), f"≥ {p_isi:.1f}", isi_ok,
                  f"{m_urun:.0f} kg ürün + {m_ceket_su:.0f} kg ceket suyu + {m_sac:.0f} kg sac, {dT:g} K, {t_dk:g} dk; "
                  f"kayıp {kayip:.1f} kW. {n_isi} × {rz['kw']:g} kW"
                  + ("" if isi_ok else f"; bu çapa sığan en uzun rezistans {rz['boy']} mm. Isınma süresini uzatın")))
    yuzey = math.pi * K.REZISTANS_BORU / 10.0 * 6 * (rz["boy"] - K.REZISTANS_SOGUK) / 10.0   # cm2
    yuk = rz["kw"] * 1000.0 / yuzey
    den.append(_d("isitici_yuk", "Rezistans yüzey yükü (W/cm²)", round(yuk, 1), f"≤ {K.REZISTANS_YUK_SU:g}",
                  yuk <= K.REZISTANS_YUK_SU, "Suda kireçlenme ve erken yanmaya karşı üretici sınırı"))
    lmtd = ((T_CEKET - T_ORTAM) - (T_CEKET - T)) / math.log((T_CEKET - T_ORTAM) / (T_CEKET - T))
    p_gecis = U_CEKET * alan_isi * lmtd / 1000.0
    p_urun = m_urun * K.CP_SU * dT / (t_dk * 60.0) / 1000.0
    den.append(_d("isi_gecisi", "Ceketin ürüne aktarabildiği güç (kW)", round(p_gecis, 1), f"≥ {p_urun:.1f}",
                  p_gecis >= p_urun, f"Islak ceket yüzeyi {alan_isi:.2f} m², ortalama sıcaklık farkı {lmtd:.0f} K"))
    rc_dis = 0.33 * rz["dis_cap"] + K.REZISTANS_BORU / 2.0 + 1.0     # ısıtıcı demetinin yarıçapı
    ms = K.MANSON[rz["dis"]]
    oda = 10.0 * math.ceil((2 * rc_dis + (rz["boy"] - cikinti) * tg + 50.0) / 10.0)   # iki koni arası düşey açıklık
    oda = max(oda, ms["D"] + 60.0)
    ayak_aci, isi_aci, _aci_bos = _acilar(n_isi, n_ayak)
    yay, yay_gerek = yay_boslugu(n_isi, rz)
    den.append(_d("isitici_yerlesim", "Rezistans – ayak arası yay boşluğu (mm)", round(yay), f"≥ {yay_gerek:.0f}",
                  yay >= yay_gerek, f"{n_isi} rezistans ve {n_ayak} ayak ceket kuşağına eşit aralıkla dizilir"))

    # --- Taban gergileri: iç ve dış koniyi birbirine bağlar; aralık en ince tabana göre
    t_taban = min(ti, tj)
    p_azami = t_taban * math.sqrt(GERGI_C * K.AKMA_PASLANMAZ / 1.5 / p_dis)
    halka_say = max(1, math.ceil((R - r0) / p_azami) - 1)
    radyal = (R - r0) / (halka_say + 1)
    bolme = 360.0 / n_isi
    gergiler, en_buyuk = [], radyal
    for k in range(1, halka_say + 1):
        rg = r0 + k * radyal
        kat = next(c for c in range(1, 12) if 2 * rg * math.sin(math.pi / (c * n_isi)) <= p_azami or c == 11)
        en_buyuk = max(en_buyuk, 2 * rg * math.sin(math.pi / (kat * n_isi)))
        # Her rezistans bölmesine 'kat' pim; rezistans hattından en uzak açılarda
        gergiler += [(rg, isi_aci[0] + i * bolme + bolme * (j + 0.5) / kat) for i in range(n_isi) for j in range(kat)]
    den.append(_d("taban_gergi", "Taban gergi pimleri arası en büyük aralık (mm)", round(en_buyuk), f"≤ {p_azami:.0f}",
                  en_buyuk <= p_azami, f"{len(gergiler)} pim Ø{GERGI_CAP:g}, {halka_say} halkada; taban sacı {t_taban:g} mm, "
                  f"basınç {p_dis * 10:.2f} bar"))
    r_demet = rc_dis + GERGI_CAP / 2.0 + 5.0
    yakin = min((rg * math.sin(math.radians(min(abs((a - b + 180.0) % 360.0 - 180.0) for b in isi_aci)))
                 for rg, a in gergiler if rg >= Rjo + cikinti - rz["boy"] - GERGI_CAP), default=999.0)
    den.append(_d("gergi_isitici", "Gergi pimi – rezistans ekseni arası (mm)", round(yakin, 1), f"≥ {r_demet:.0f}",
                  yakin >= r_demet, "Pimler rezistansların arasındaki bölmelere dizilir"))

    # --- Kotlar (z = 0 zemin)
    fl = K.FLANS_PN16[dn]
    vana = K.KELEBEK_VANA[dn]
    tvj = tj / math.cos(math.radians(EGIM))
    z_kf = bos + STUB                              # karşı flanşın alt yüzü
    z_v0 = z_kf + fl["b"]                          # vananın altı
    z_v1 = z_v0 + vana["F"]                        # çıkış flanşının alt yüzü
    z_cek_alt = z_v1 + fl["b"] + BOYUN             # ceket konisinin çıkış borusundaki alt kenarı
    z_a = z_cek_alt + tvj + oda                    # iç koninin çıkış borusundaki iç yüzeyi
    z_kenar = z_a + hk                             # iç koni – silindir birleşimi
    z_jkenar = z_a - oda + (Rj - r0) * tg          # ceket konisi – ceket silindiri birleşimi
    z_just = z_kenar + h_ceket                     # ceketin üst kenarı (kapama halkasının altı)
    z_ust = z_kenar + Hs                           # iç gövdenin üst kenarı
    z_iz0 = z_kenar + 20.0                         # izolasyonun altı; altında rezistans kuşağı açıktır
    z_isi = z_jkenar + 25.0 + rc_dis               # rezistans ekseni
    r_uc = Rjo + cikinti - rz["boy"]
    bosluk_ust = (z_a + (r_uc - r0) * tg) - (z_isi + rc_dis)
    den.append(_d("isitici_taban", "Rezistans – iç taban boşluğu (mm)", round(bosluk_ust, 1), "≥ 15", bosluk_ust >= 15,
                  f"Rezistans ucu eksenden {r_uc:.0f} mm'de; ceket alt odası {oda:g} mm"))
    den.append(_d("isitici_kusak", "Rezistans kuşağı yüksekliği (mm)", round(z_iz0 - z_jkenar), f"≥ {ms['D'] + 40:g}",
                  z_iz0 - z_jkenar >= ms["D"] + 40.0, "Manşon ve ayak bindirme sacı izolasyonun altındaki açık kuşağa kaynaklanır"))

    # --- Köprü, fener, mil
    u = K.UPN[s["kopru"]]
    kopru_boy = 2 * (R + AGIZ_LAMA[0]) - 10.0
    mil = int(s["mil"])
    yatak = K.YATAK[mil]
    ara = max(80.0, mil + 50.0)                                     # iki UPN sırtı arası
    plaka_en = ara + 2 * u["b"]
    kr = S.kovan_r(red["D"], red["a"])
    cv_red = "M8" if red["a"] <= 75 else "M10"
    e_red = (kr + 14.0) / math.sqrt(2.0)                            # redüktör cıvatalarının eksenden x ve y uzaklığı
    yc = max(yatak["en"] / 2.0 + 10.0, e_red + K.CIVATA[cv_red]["s"] / 2.0 + 5.0)   # fener yanaklarının iç yüzü
    AC = motor[2]
    fener = 10.0 * math.ceil(max(yatak["der"] + 55.0, AC / 2.0 - red["L"] / 2.0 + 12.0 - FENER_KAL, 100.0) / 10.0)
    den.append(_d("kopru_en", "Fener, köprü plakasına sığıyor (mm)", round(plaka_en / 2.0 - (yc + FENER_KAL), 1), "≥ 0",
                  plaka_en / 2.0 >= yc + FENER_KAL, f"Köprü {s['kopru']} × 2, plaka eni {plaka_en:g} mm"))
    den.append(_d("mil_kademe", "Mil çapı – redüktör delik mili farkı (mm)", mil - red["D"], "≥ 2", mil - red["D"] >= 2,
                  f"Mil Ø{mil}, redüktöre Ø{red['D']} kademeyle girer; omuz eksenel yükü taşır"))
    z_k0 = z_ust + AGIZ_LAMA[1]                    # köprü profilinin altı
    z_p = z_k0 + u["h"] + KOPRU_PLAKA              # köprü plakasının üstü (yatak buraya oturur)
    z_ft = z_p + fener + FENER_KAL                 # fener tablasının üstü (redüktör buraya oturur)
    z_c = z_ft + red["L"] / 2.0                    # redüktör ekseni (motor ekseni de bu kotta)
    z_kanat = z_kenar + D / 3.0 - hk               # kanat orta düzlemi: tabandan çapın üçte biri
    _ka, _ks, gobek_boy, kanat_yuk, m_kanat = S.karistirici_kanat(d_kanat, mil)
    z_mil_alt = z_kanat - gobek_boy / 2.0 - 10.0
    z_omuz = z_c - red["G1"] / 2.0
    z_mil_ust = z_c + red["G1"] / 2.0
    konsol = z_p - z_kanat                         # alt yataktan kanada
    m_mil = (math.pi * mil**2 / 4.0 * (z_omuz - z_mil_alt) + math.pi * red["D"] ** 2 / 4.0 * red["G1"]) * K.RHO_PASLANMAZ
    f_yan = 0.3 * tork / (0.375 * d_kanat / 1000.0)                # N; kanada gelen hidrolik yan kuvvet
    egilme = 32.0 * f_yan * konsol / (math.pi * mil**3)
    kayma = 16.0 * tork * 1000.0 / (math.pi * mil**3)
    esdeger = math.hypot(egilme, math.sqrt(3.0) * kayma)
    den.append(_d("mil_gerilme", f"Mil Ø{mil} eşdeğer gerilmesi (MPa)", round(esdeger, 1), f"≤ {MIL_GERILME:g}",
                  esdeger <= MIL_GERILME, f"Tork {tork:.0f} Nm, yan kuvvet {f_yan:.0f} N, konsol boyu {konsol:.0f} mm"))
    den.append(_d("mil_narinlik", "Mil konsol boyu / çapı", round(konsol / mil, 1), f"≤ {MIL_NARINLIK:g}",
                  konsol / mil <= MIL_NARINLIK, "Uygulama kuralı: uzun konsol milde salgı ve titreşime karşı"))
    atalet = math.pi * mil**4 / 64.0
    rijit = 3.0 * K.E_PASLANMAZ * atalet / konsol**3 * 1000.0      # N/m
    kritik = 30.0 / math.pi * math.sqrt(rijit / (m_kanat + 0.24 * m_mil))
    den.append(_d("mil_kritik", "Çalışma devri / birinci kritik devir", round(devir / kritik, 2), f"≤ {KRITIK_ORAN:g}",
                  devir / kritik <= KRITIK_ORAN, f"Kritik devir {kritik:.0f} d/dk, çalışma {devir:.0f} d/dk"))
    m_tahrik = motor[4] + red["kg"] + yatak["kg"] + m_mil + m_kanat
    sehim = m_tahrik * K.G * kopru_boy**3 / (48.0 * K.E_CELIK * 2 * u["Ix"])
    den.append(_d("kopru_oran", f"Köprü profili yüksekliği {s['kopru']} (mm)", u["h"], f"≥ {kopru_boy / 15.0:.0f}",
                  u["h"] >= kopru_boy / 15.0, "Uygulama kuralı: açıklığın on beşte biri; tahrik titreşimine karşı rijitlik"))
    den.append(_d("kopru_sehim", f"Köprü sehimi {s['kopru']} × 2 (mm)", round(sehim, 3), f"≤ {kopru_boy / 1000.0:.2f}",
                  sehim <= kopru_boy / 1000.0, f"Tahrik grubu {m_tahrik:.0f} kg, açıklık {kopru_boy:.0f} mm"))

    # --- Ayaklar
    ak = K.KUTU[s["ayak"]]
    ayak_ust = z_iz0 - 12.0
    serbest = z_jkenar + 8.0 - TABAN_KAL          # taban plakasından bindirme sacının altına
    m_toplam = m_urun + m_ceket_su + 1.35 * m_sac + m_tahrik + 60.0     # sac payı: koni, halka, kapak, izolasyon
    p_ayak = m_toplam * K.G / n_ayak * 1.5
    i_ayak, a_ayak = K.kutu_atalet(ak["a"], ak["t"])
    p_kr_ayak = math.pi**2 * K.E_CELIK * i_ayak / (2.0 * serbest) ** 2
    narin = 2.0 * serbest / math.sqrt(i_ayak / a_ayak)
    den.append(_d("ayak_burkulma", f"Ayak burkulma emniyeti {s['ayak']}", round(p_kr_ayak / p_ayak, 1), "≥ 3",
                  p_kr_ayak / p_ayak >= 3, f"Dolu ağırlık {m_toplam:.0f} kg, {n_ayak} ayak, ayak yükü {p_ayak:.0f} N, K=2"))
    den.append(_d("ayak_narinlik", "Ayak narinliği", round(narin), "≤ 120", narin <= 120,
                  f"Serbest boy {serbest:.0f} mm"))
    m_yatay = YATAY_YUK * m_toplam * K.G * serbest / n_ayak                      # Nmm; ayak konsol çalışır
    s_yatay = m_yatay / (i_ayak / (ak["a"] / 2.0))
    den.append(_d("ayak_yatay", "Yatay yükte ayak eğilme gerilmesi (MPa)", round(s_yatay, 1), f"≤ {K.AKMA / 1.5:.0f}",
                  s_yatay <= K.AKMA / 1.5, f"Dolu ağırlığın {YATAY_YUK:g} katı yatay kuvvet (çarpma, deprem), ayaklar konsol"))
    asgari_a = 60 if D <= 900 else 80 if D <= 1400 else 100
    den.append(_d("ayak_kural", "Ayak profili kenarı (mm)", ak["a"], f"≥ {asgari_a}", ak["a"] >= asgari_a,
                  "Uygulama kuralı: tank çapına göre asgari ayak kesiti"))

    return dict(
        V=V, T=T, sure=t_dk, rho=rho, bos=bos, D=D, R=R, ti=ti, tj=tj, dn=dn, r0=r0, hk=hk, h_sivi=h_sivi, Hs=Hs,
        oran=oran_hd, v_brut=v_brut, Rj=Rj, Rjo=Rjo, h_ceket=h_ceket, oda=oda, d_kanat=d_kanat, devir=devir,
        devir_hedef=n_hedef, oran_red=oran, uc_hizi=uc, guc_mil=p_mil, guc_gerek=p_gerek, motor_kw=motor[0], motor=motor,
        reduktor=red, tork=tork, verim=verim, n_ayak=n_ayak, n_isi=n_isi, rezistans=rz, guc_isi=p_isi,
        guc_kurulu=n_isi * rz["kw"], kayip=kayip, m_urun=m_urun, m_ceket_su=m_ceket_su, m_dolu=m_toplam,
        ayak_aci=ayak_aci, isi_aci=isi_aci, cikinti=cikinti, gergiler=gergiler, z_kf=z_kf, z_v0=z_v0, z_v1=z_v1, z_cek_alt=z_cek_alt,
        z_a=z_a, z_kenar=z_kenar, z_jkenar=z_jkenar, z_just=z_just, z_ust=z_ust, z_iz0=z_iz0, z_isi=z_isi,
        kopru_boy=kopru_boy, mil=mil, yatak=yatak, ara=ara, plaka_en=plaka_en, cv_red=cv_red, e_red=e_red, yc=yc,
        fener=fener, z_k0=z_k0, z_p=z_p, z_ft=z_ft, z_c=z_c, z_kanat=z_kanat, z_mil_alt=z_mil_alt, z_omuz=z_omuz,
        z_mil_ust=z_mil_ust, m_mil=m_mil, m_kanat=m_kanat, ayak_ust=ayak_ust, serbest=serbest,
        denetimler=den,
    )


# ---------------------------------------------------------------- 3B model
def _kaydir(h):
    """Çizim kökeni: kaplama sacının sol kenarı x = 0'da (genel görünüşte çap ölçüsü 0'dan başlar)."""
    return h["Rjo"] + IZOLASYON + KAPLAMA_KAL


def modelle(istek, s, h):
    R, ti, tj, Rj, Rjo, r0, dn = h["R"], h["ti"], h["tj"], h["Rj"], h["Rjo"], h["r0"], h["dn"]
    D = h["D"]
    fl, vana, boru = K.FLANS_PN16[dn], K.KELEBEK_VANA[dn], K.BORU[dn]
    rz, red, motor, yatak = h["rezistans"], h["reduktor"], h["motor"], h["yatak"]
    u = K.UPN[s["kopru"]]
    ak = K.KUTU[s["ayak"]]
    mil = h["mil"]
    PZ, CL = "paslanmaz", Y.RENK
    m = Y.Makine(istek["ad"])

    def dikey_delik(r, aci, cap, z0, z1):
        a = math.radians(aci)
        return Pos(r * math.cos(a), r * math.sin(a), (z0 + z1) / 2.0) * Cylinder(cap / 2.0, z1 - z0)

    # ---- İç gövde: silindir, konik taban, ağız çemberi, dalgakıranlar, çıkış
    with m.grup("İç gövde"):
        m.ekle("IC_GOVDE", S.halka_z(R + ti, R, h["z_kenar"], h["z_ust"]),
               f"İç gövde sacı AISI 304, {ti:g} mm, Ø{D:g} × {h['Hs']:g} (açınım {math.pi * (D + ti):.0f} × {h['Hs']:g})",
               renk=CL["paslanmaz"], yuzey=PZ, lazer=False)
        koni, _zk = S.koni_sac(r0, R, h["z_a"], EGIM, ti, R + ti)
        m.ekle("IC_TABAN", koni, f"Konik taban AISI 304, {ti:g} mm, Ø{D:g}, eğim {EGIM:g}°", renk=CL["paslanmaz"],
               yuzey=PZ, lazer=False)
        m.ekle("AGIZ_CEMBERI", S.halka_z(R + AGIZ_LAMA[0], R, h["z_ust"], h["z_ust"] + AGIZ_LAMA[1]),
               f"Ağız çemberi AISI 304, lama {AGIZ_LAMA[0]:g}x{AGIZ_LAMA[1]:g}, iç Ø{D:g}", renk=CL["paslanmaz"], yuzey=PZ)
        wb, tb = 10.0 * round(D / 120.0), 4.0
        hb = 10.0 * math.floor((h["h_sivi"] - 20.0) / 10.0)
        # Düz lamanın köşeleri silindirin içine girmesin diye 0,05 mm içeride durur (kaynak ağzı)
        dalga = Pos(R - wb / 2.0 - 0.05, 0, h["z_kenar"] + 30.0 + hb / 2.0) * Box(wb, tb, hb)
        for i in range(4):
            m.ekle(f"DALGAKIRAN_{i + 1}", Rot(0, 0, 45.0 + 90.0 * i) * dalga,
                   f"Dalgakıran AISI 304, lama {wb:g}x{tb:g}x{hb:g}", renk=CL["paslanmaz"], yuzey=PZ)
        z_boru_alt = h["z_v1"] + 3.0
        m.ekle("CIKIS_BORUSU", Pos(0, 0, z_boru_alt) * S.boru_z(boru["d"], boru["et"], h["z_a"] - z_boru_alt),
               f"Çıkış borusu AISI 304, DN{dn} Ø{boru['d']:g}x{boru['et']:g}", "profil", renk=CL["paslanmaz"], yuzey=PZ,
               boy=h["z_a"] - z_boru_alt)

    # ---- Ceket: dış gövde, konik taban, kapama halkası, dolum/havalık, boşaltma tapası
    isi_d = K.MANSON[rz["dis"]]["D"]
    r_hava, hava = (R + ti + Rj) / 2.0, K.BORU[20]
    r_tapa, tapa = r0 + 70.0, K.MANSON['G 1/2"']
    with m.grup("Ceket"):
        ceket = S.halka_z(Rjo, Rj, h["z_jkenar"], h["z_just"])
        ceket -= [Rot(0, 0, a) * Pos(Rj + tj / 2.0, 0, h["z_isi"]) * Cylinder(isi_d / 2.0, tj + 30.0, rotation=(0, 90, 0))
                  for a in h["isi_aci"]]
        m.ekle("CEKET_GOVDE", ceket,
               f"Ceket sacı AISI 304, {tj:g} mm, Ø{2 * Rj:g} × {h['z_just'] - h['z_jkenar']:.0f}, {h['n_isi']} manşon delikli",
               renk=CL["paslanmaz"], yuzey=PZ, lazer=False)
        koni_j, _zj = S.koni_sac(r0, Rj, h["z_a"] - h["oda"], EGIM, tj, Rjo)
        z_tapa = h["z_a"] - h["oda"] + (r_tapa - r0) * math.tan(math.radians(EGIM))
        aci_tapa = h["isi_aci"][0]                 # rezistans hattının altında: gergi pimleri bölme ortalarındadır
        koni_j -= dikey_delik(r_tapa, aci_tapa, tapa["D"], z_tapa - 40.0, z_tapa + 40.0)
        m.ekle("CEKET_TABAN", koni_j, f"Ceket konik tabanı AISI 304, {tj:g} mm, Ø{2 * Rj:g}", renk=CL["paslanmaz"],
               yuzey=PZ, lazer=False)
        halka = S.halka_z(Rjo, R + ti, h["z_just"], h["z_just"] + tj) - dikey_delik(
            r_hava, 135.0, hava["d"], h["z_just"] - 5.0, h["z_just"] + tj + 5.0)
        m.ekle("CEKET_HALKA", halka, f"Ceket kapama halkası AISI 304, {tj:g} mm, Ø{2 * Rjo:g}/Ø{2 * (R + ti):g}",
               renk=CL["paslanmaz"], yuzey=PZ)
        hava_boy = min(140.0, h["z_ust"] - h["z_just"] - tj - 25.0)
        a_h = math.radians(135.0)
        yer_h = Pos(r_hava * math.cos(a_h), r_hava * math.sin(a_h), h["z_just"] - 15.0)
        govde_h = S.boru_z(hava["d"], hava["et"], hava_boy + 15.0 + tj)
        baslik = Pos(0, 0, hava_boy + 15.0 + tj) * (Cylinder(hava["d"] / 2.0 + 4.0, 12.0) - Pos(0, 0, -4.0) * Cylinder(
            hava["d"] / 2.0, 12.0))
        m.ekle("CEKET_HAVALIK", S._bilesik(govde_h, baslik), "Ceket dolum ve havalık borusu DN20, başlıklı",
               "profil", yer=yer_h, kutle=0.25, renk=CL["paslanmaz"], yuzey=PZ, boy=hava_boy + 15.0 + tj,
               sade=Pos(0, 0, (hava_boy + 15.0 + tj) / 2.0) * Cylinder(hava["d"] / 2.0, hava_boy + 15.0 + tj))
        a_t = math.radians(aci_tapa)
        tapa_k = S._bilesik(
            Pos(0, 0, -tapa["boy"] / 2.0) * (Cylinder(tapa["D"] / 2.0, tapa["boy"]) - Cylinder(tapa["D"] / 2.0 - 3.5, tapa["boy"] + 2)),
            Pos(0, 0, -tapa["boy"] - 5.0) * Cylinder(12.0, 10.0))
        m.ekle("CEKET_TAPA", tapa_k, 'Ceket boşaltma manşonu G 1/2", kör tapalı', "satinalma",
               yer=Pos(r_tapa * math.cos(a_t), r_tapa * math.sin(a_t), z_tapa + 8.0), kutle=0.15, renk=CL["paslanmaz"],
               yuzey=PZ, sade=Pos(0, 0, -(tapa["boy"] + 10.0) / 2.0) * Cylinder(tapa["D"] / 2.0, tapa["boy"] + 10.0))

        # Gergi pimleri: iç tabanın altından dış tabanın üstüne; uçları eğimli saca tek kenarından değer (kaynak dolar)
        tgk, tvi = math.tan(math.radians(EGIM)), ti / math.cos(math.radians(EGIM))
        for i, (rg, ag) in enumerate(h["gergiler"], start=1):
            z_alt = h["z_a"] - h["oda"] + (rg + GERGI_CAP / 2.0 - r0) * tgk
            z_ustg = h["z_a"] + (rg - GERGI_CAP / 2.0 - r0) * tgk - tvi
            ar = math.radians(ag)
            m.ekle(f"GERGI_{i}", Cylinder(GERGI_CAP / 2.0, z_ustg - z_alt),
                   f"Taban gergi pimi AISI 304, Ø{GERGI_CAP:g}x{z_ustg - z_alt:.0f}", "profil",
                   yer=Pos(rg * math.cos(ar), rg * math.sin(ar), (z_alt + z_ustg) / 2.0), renk=CL["paslanmaz"], yuzey=PZ,
                   boy=round(z_ustg - z_alt, 1))

    # ---- İzolasyon ve kaplama
    with m.grup("İzolasyon"):
        z_it = h["z_just"] + tj
        yun = S.halka_z(Rjo + IZOLASYON, Rjo, h["z_iz0"], z_it)
        m.ekle("IZOLASYON", yun, f"Taş yünü levha {IZOLASYON:g} mm, 100 kg/m³", "satinalma",
               kutle=yun.volume * K.RHO_TASYUNU, renk=CL["izolasyon"], yuzey="plastik")
        Ro, k = Rjo + IZOLASYON + KAPLAMA_KAL, KAPLAMA_KAL
        kap = S.donel([(R + ti, z_it + k), (Ro, z_it + k), (Ro, h["z_iz0"] - k), (Rjo, h["z_iz0"] - k), (Rjo, h["z_iz0"]),
                       (Ro - k, h["z_iz0"]), (Ro - k, z_it), (R + ti, z_it)])
        kap -= dikey_delik(r_hava, 135.0, hava["d"] + 1.0, z_it - 2.0, z_it + k + 2.0)
        m.ekle("KAPLAMA", kap, f"İzolasyon kaplama sacı AISI 304, {k:g} mm, Ø{2 * Ro:g}", renk=CL["kaplama"], yuzey=PZ,
               lazer=False)

    # ---- Isıtıcılar: manşon cekete kaynaklı, rezistans manşona vidalı
    ra, rs = S.rezistans(rz["kw"])
    mn = S.manson(rz["dis"], Rjo)
    ms = K.MANSON[rz["dis"]]
    with m.grup("Isıtıcılar"):
        for i, a in enumerate(h["isi_aci"], start=1):
            yer = Rot(0, 0, a) * Pos(Rjo + h["cikinti"], 0, h["z_isi"])
            m.ekle(f"MANSON_{i}", mn, f"Kaynaklı manşon {rz['dis']}, Ø{ms['D']:g}x{ms['boy']:g}", "satinalma", yer=yer,
                   kutle=0.35, renk=CL["paslanmaz"], yuzey=PZ)
            m.ekle(f"REZISTANS_{i}", ra, f"Daldırma rezistans {rz['kw']:g} kW, {rz['dis']}, boy {rz['boy']} mm, 400 V",
                   "satinalma", yer=yer, kutle=rz["kg"], renk=CL["isitici"], yuzey="pirinc", sade=rs)

    # ---- Çıkış: flanş, kelebek vana, karşı flanş ve ağız
    with m.grup("Boşaltma"):
        m.ekle("CIKIS_FLANSI", S.flans(dn), f"Düz flanş EN 1092-1 PN16 DN{dn}, AISI 304", "satinalma",
               yer=Pos(0, 0, h["z_v1"]), kutle=fl["kg"], renk=CL["paslanmaz"], yuzey=PZ)
        va, vs = S.kelebek_vana(dn)
        m.ekle("VANA", va, f"Kelebek vana DN{dn} PN16, flanş arası, kollu", "satinalma", yer=Pos(0, 0, h["z_v0"]),
               kutle=vana["kg"], renk=CL["vana"], sade=vs)
        m.ekle("KARSI_FLANS", S.flans(dn), f"Düz flanş EN 1092-1 PN16 DN{dn}, AISI 304", "satinalma",
               yer=Pos(0, 0, h["z_kf"]), kutle=fl["kg"], renk=CL["paslanmaz"], yuzey=PZ)
        agiz_boy = STUB + fl["b"] - 3.0
        m.ekle("CIKIS_AGZI", S.boru_z(boru["d"], boru["et"], agiz_boy),
               f"Çıkış ağzı AISI 304, DN{dn} Ø{boru['d']:g}x{boru['et']:g}", "profil", yer=Pos(0, 0, h["bos"]),
               renk=CL["paslanmaz"], yuzey=PZ, boy=agiz_boy)
        kavrama = 2 * fl["b"] + vana["F"]
        cb = S.civata_boyu(fl["civata"], kavrama)
        m.civata_cemberi("FLANS_CIVATA", fl["civata"], cb, (0, 0, h["z_v1"] + fl["b"]), fl["K"] / 2.0,
                         acilar=S.flans_acilari(dn), somunlu=True, kavrama=kavrama, ne_icin="çıkış flanşı – vana")

    # ---- Karıştırıcı: köprü, yatak, fener, redüktör, motor, mil, kanat
    Lb, ara, pe = h["kopru_boy"], h["ara"], h["plaka_en"]
    ycv, rcv = K.CIVATA[yatak["civata"]], K.CIVATA[h["cv_red"]]
    kr = S.kovan_r(red["D"], red["a"])
    with m.grup("Karıştırıcı"):
        upn = Pos(-Lb / 2.0, ara / 2.0, h["z_k0"]) * S.upn_yatay(s["kopru"], Lb)
        m.ekle("KOPRU_PROFIL_1", upn, f"{s['kopru']} köprü profili", "profil", kutle=u["kgm"] * Lb / 1000.0,
               renk=CL["sase"], boy=Lb)
        m.ekle("KOPRU_PROFIL_2", mirror(upn, Plane.XZ), f"{s['kopru']} köprü profili", "profil",
               kutle=u["kgm"] * Lb / 1000.0, renk=CL["sase"], boy=Lb)
        z_pm = h["z_p"] - KOPRU_PLAKA / 2.0
        plaka = Y.plaka(Lb, pe, KOPRU_PLAKA, [(0, 0, mil + 12.0)] + [(sx * yatak["J"] / 2.0, 0, ycv["d"] + 1.0)
                                                                      for sx in (1, -1)])
        m.ekle("KOPRU_PLAKASI", plaka, f"Köprü plakası {Lb:g}x{pe:g}x{KOPRU_PLAKA:g}, yatak delikli", yer=Pos(0, 0, z_pm),
               renk=CL["sase"])
        ya, ys = S.yatak_ucfl(mil)
        yer_y = Pos(0, 0, h["z_p"]) * Rot(90, 0, 0)
        m.ekle("YATAK", ya, f"Flanşlı yatak {yatak['ad']}", "satinalma", yer=yer_y, kutle=yatak["kg"], renk=CL["yatak"],
               sade=ys, fiyat=f"yatak:{yatak['ad']}")
        kav_y = yatak["kal"] + KOPRU_PLAKA
        for sx, ek in ((1, "A"), (-1, "B")):
            m.civata(f"YATAK_CIVATA_{ek}", yatak["civata"], S.civata_boyu(yatak["civata"], kav_y),
                     Pos(sx * yatak["J"] / 2.0, 0, h["z_p"] + yatak["kal"]), somunlu=True, kavrama=kav_y, ne_icin="yatak")
        # Fener: iki yanak ve tabla; yatağa ve redüktör cıvatalarına iki açık yandan ulaşılır
        x0, x1 = -red["H1"], red["G"] - 12.0
        fx, fb = (x0 + x1) / 2.0, x1 - x0
        yanak = Box(fb, FENER_KAL, h["fener"])
        for sy, ek in ((1, "1"), (-1, "2")):
            m.ekle(f"FENER_YANAK_{ek}", yanak, f"Fener yanağı, sac {fb:g}x{h['fener']:g}x{FENER_KAL:g}",
                   yer=Pos(fx, sy * (h["yc"] + FENER_KAL / 2.0), h["z_p"] + h["fener"] / 2.0), renk=CL["sase"])
        ty0, ty1 = -max(red["R"], h["yc"] + FENER_KAL), max(red["H"], h["yc"] + FENER_KAL)
        tabla = Pos(fx, (ty0 + ty1) / 2.0) * Rectangle(fb, ty1 - ty0) - Circle(kr + 1.5)
        tabla -= [Pos(sx * h["e_red"], sy * h["e_red"]) * Circle(rcv["d"] / 2.0 + 0.5) for sx in (1, -1) for sy in (1, -1)]
        m.ekle("FENER_TABLASI", Pos(0, 0, h["z_ft"] - FENER_KAL) * extrude(tabla, FENER_KAL),
               f"Fener tablası, sac {fb:g}x{ty1 - ty0:g}x{FENER_KAL:g}, redüktör delikli", renk=CL["sase"])
        govde = motor[1]
        rda, rds = S.reduktor(red["ad"], govde)
        yer_r = Pos(0, 0, h["z_c"]) * Rot(90, 0, 0)
        m.ekle("REDUKTOR", rda, f"Sonsuz vidalı redüktör {red['ad']}, i={h['oran_red']:g}, delik mil Ø{red['D']}, "
               f"çıkış {h['tork']:.0f} Nm, montaj konumu V5 (çıkış mili düşey)", "satinalma", yer=yer_r, kutle=red["kg"], renk=CL["reduktor"],
               yuzey="aluminyum", sade=rds, fiyat=f"reduktor:{red['ad']}")
        for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)), start=1):
            m.civata(f"REDUKTOR_CIVATA_{j}", h["cv_red"], S.civata_boyu(h["cv_red"], FENER_KAL + 10.0, False),
                     Pos(sx * h["e_red"], sy * h["e_red"], h["z_ft"] - FENER_KAL) * Rot(180, 0, 0), ne_icin="redüktör – fener")
        ma, msd, _mboy = S.motor(govde, motor[2], motor[3])
        m.ekle("MOTOR", ma, f"Elektrik motoru {motor[0]} kW, 4 kutup, IEC {govde} B14", "satinalma",
               yer=Pos(red["G"], -red["a"], h["z_c"]), kutle=motor[4], renk=CL["motor"], sade=msd,
               fiyat=f"motor:{motor[0]}")
        # Mil: redüktör deliğinde Ø D, omuzdan aşağı Ø mil
        govde_mil = Pos(0, 0, (h["z_omuz"] + h["z_mil_alt"]) / 2.0) * Cylinder(mil / 2.0, h["z_omuz"] - h["z_mil_alt"])
        uc_mil = Pos(0, 0, (h["z_mil_ust"] + h["z_omuz"]) / 2.0) * Cylinder(red["D"] / 2.0, red["G1"])
        m.ekle("KARISTIRICI_MILI", govde_mil + uc_mil,
               f"Karıştırıcı mili AISI 304, Ø{mil}x{h['z_omuz'] - h['z_mil_alt']:.0f} + Ø{red['D']}x{red['G1']:g}",
               "profil", kutle=h["m_mil"], renk=CL["paslanmaz"], yuzey=PZ, boy=h["z_mil_ust"] - h["z_mil_alt"])
        pul = S._bilesik(Pos(0, 0, 2.0) * Cylinder(red["D"] / 2.0 + 7.0, 4.0), Pos(0, 0, 4.0) * S.civata("M8", 20.0))
        m.ekle("MIL_UC_PULU", pul, f"Mil ucu pulu Ø{red['D'] + 14:g}x4 ve cıvata M8x20", "satinalma",
               yer=Pos(0, 0, h["z_mil_ust"]), kutle=0.05, renk=CL["civata"], yuzey="galvaniz", donanim=True)
        disk = Y.disk(mil + 70.0, 3.0, delik=mil)
        m.ekle("SICRAMA_DISKI", disk, f"Sıçrama diski AISI 304, Ø{mil + 70:g}x3", yer=Pos(0, 0, h["z_k0"] - 25.0),
               renk=CL["paslanmaz"], yuzey=PZ)
        ka, ks, _gb, _hz, _mk = S.karistirici_kanat(h["d_kanat"], mil)
        m.ekle("KANAT", ka, f"Eğik kanatlı türbin AISI 304, Ø{h['d_kanat']:g}, 4 kanat 45°, göbek Ø{mil}", "sac",
               yer=Pos(0, 0, h["z_kanat"]), kutle=h["m_kanat"], renk=CL["paslanmaz"], yuzey=PZ, sade=ks, lazer=False)

    # ---- Kapaklar: köprünün iki yanında yarım ay, tutamaklı
    with m.grup("Kapaklar"):
        rk, yk = R + AGIZ_LAMA[0] - 5.0, pe / 2.0 + 3.0
        kesit = Circle(rk) & (Pos(0, yk + rk) * Rectangle(2 * rk + 10.0, 2 * rk))
        sac = Pos(0, 0, h["z_k0"]) * extrude(kesit, 2.0)
        ym = yk + (rk - yk) * 0.6
        tutamak = [Pos(sx * 70.0, ym, h["z_k0"] + 2.0 + 20.0) * Cylinder(5.0, 40.0) for sx in (1, -1)]
        tutamak.append(Pos(0, ym, h["z_k0"] + 2.0 + 40.0) * Cylinder(5.0, 150.0, rotation=(0, 90, 0)))
        kapak = S._bilesik(sac, *tutamak)
        for ad, yan in (("KAPAK_1", None), ("KAPAK_2", Plane.XZ)):
            m.ekle(ad, mirror(kapak, yan) if yan else kapak, f"Yarım kapak AISI 304, 2 mm, Ø{2 * rk:g}, tutamaklı",
                   kutle=sac.volume * K.RHO_PASLANMAZ + 0.3, renk=CL["paslanmaz"], yuzey=PZ,
                   sade=mirror(sac, yan) if yan else sac)

    # ---- Ayaklar: bindirme sacı, kutu profil, kapak sacı, taban plakası, dübeller
    a = ak["a"]
    r_ayak = Rjo + BINDIRME_KAL + a / 2.0
    ayak_boy = h["ayak_ust"] - TABAN_KAL
    yay = math.degrees((a + 50.0) / Rjo)
    bind = Rot(0, 0, -yay / 2.0) * S.donel([(Rjo, h["z_jkenar"] + 8.0), (Rjo + BINDIRME_KAL, h["z_jkenar"] + 8.0),
                                           (Rjo + BINDIRME_KAL, h["z_iz0"] - 6.0), (Rjo, h["z_iz0"] - 6.0)], yay)
    govde_a = Pos(r_ayak, 0, TABAN_KAL) * S.kutu_dik(s["ayak"], ayak_boy)
    kapak_a = Pos(r_ayak, 0, h["ayak_ust"] + 2.0) * Box(a, a, 4.0)
    kenar = a + 80.0
    bof = a / 2.0 + 22.0
    taban = Pos(r_ayak, 0, TABAN_KAL / 2.0) * Y.plaka(kenar, kenar, TABAN_KAL, [(0, bof, 14.0), (0, -bof, 14.0)])
    dubel = S.civata("M12", TABAN_KAL)
    with m.grup("Ayaklar"):
        for i, aci in enumerate(h["ayak_aci"], start=1):
            don = Rot(0, 0, aci)
            m.ekle(f"AYAK_BINDIRME_{i}", don * bind, f"Ayak bindirme sacı AISI 304, {BINDIRME_KAL:g} mm, "
                   f"{a + 50:g}x{h['z_iz0'] - h['z_jkenar'] - 14:.0f}, Ø{2 * Rjo:g} kıvrık", renk=CL["paslanmaz"], yuzey=PZ,
                   lazer=False)
            m.ekle(f"AYAK_{i}", don * govde_a, f"Kutu profil {s['ayak']} ayak", "profil",
                   kutle=ak["kgm"] * ayak_boy / 1000.0, renk=CL["ayak"], boy=ayak_boy)
            m.ekle(f"AYAK_KAPAK_{i}", don * kapak_a, f"Ayak kapak sacı {a:g}x{a:g}x4", renk=CL["ayak"])
            m.ekle(f"AYAK_TABAN_{i}", don * taban, f"Taban plakası {kenar:g}x{kenar:g}x{TABAN_KAL:g}, 2xØ14", renk=CL["sac"])
            for sy, ek in ((1, "A"), (-1, "B")):
                m.ekle(f"DUBEL_{i}_{ek}", don * (Pos(r_ayak, sy * bof, TABAN_KAL) * dubel), "Dübel M12x100", "satinalma",
                       kutle=0.08, renk=CL["civata"], yuzey="galvaniz", donanim=True, fiyat="dubel")

    m.tasi(Pos(_kaydir(h), 0, 0))
    return m.parcalar


def olcu_denetimi(istek, h, parcalar):
    """Üretilen geometri istenen ölçüleri veriyor mu? (modelden ölçülür)"""
    P = {p.ad: p for p in parcalar}
    govde = P["IC_GOVDE"].sekil.bounding_box()
    agiz = P["CIKIS_AGZI"].sekil.bounding_box()
    ic_cap = (govde.max.Y - govde.min.Y) - 2 * h["ti"]
    # Modelden hacim: iç gövdenin içindeki boşluk, sıvı seviyesine kadar
    R, r0 = h["R"], h["r0"]
    sivi = (math.pi * h["hk"] * (R**2 + R * r0 + r0**2) / 3.0 + math.pi * (ic_cap / 2.0) ** 2 * h["h_sivi"]) / 1e6
    return [
        _d("olcu_cap", "Modelden ölçülen iç çap (mm)", round(ic_cap, 2), f"= {h['D']:g}", abs(ic_cap - h["D"]) < 0.05),
        _d("olcu_bosaltma", "Modelden ölçülen boşaltma ağzı yüksekliği (mm)", round(agiz.min.Z, 2), f"= {h['bos']:g}",
           abs(agiz.min.Z - h["bos"]) < 0.05),
        _d("olcu_govde", "Modelden ölçülen düz gövde boyu (mm)", round(govde.max.Z - govde.min.Z, 2), f"= {h['Hs']:g}",
           abs(govde.max.Z - govde.min.Z - h["Hs"]) < 0.05),
        _d("olcu_hacim", "Ölçülen çapla sıvı seviyesindeki hacim (L)", round(sivi, 1), f"= {h['V']:g} ± 1",
           abs(sivi - h["V"]) <= 1.0),
    ]


# ---------------------------------------------------------------- rapor ve resim bilgisi
def rapor_ozeti(istek, s, h):
    rz, red = h["rezistans"], h["reduktor"]
    return [
        ["Faydalı / brüt hacim", f"{h['V']:g} L / {h['v_brut']:.0f} L"],
        ["İç gövde", f"Ø{h['D']:g} × {h['Hs']:g} mm düz gövde, konik taban {EGIM:g}°, sac {h['ti']:g} mm AISI 304"],
        ["Ceket (su kanalı)", f"{CEKET_ARALIK:g} mm aralık, sac {h['tj']:g} mm, {h['m_ceket_su']:.0f} L su, atmosfere açık; "
                              f"tabanlar arasında {len(h['gergiler'])} gergi pimi"],
        ["Isıtma", f"{h['n_isi']} × {rz['kw']:g} kW rezistans = {h['guc_kurulu']:g} kW (gereken {h['guc_isi']:.1f} kW)"],
        ["Isınma", f"{T_ORTAM:g} °C → {h['T']:g} °C, {h['sure']:g} dakikada"],
        ["Karıştırıcı", f"Ø{h['d_kanat']:g} eğik kanatlı türbin, {h['devir']:.0f} d/dk, uç hızı {h['uc_hizi']:.1f} m/s"],
        ["Tahrik", f"{h['motor_kw']:g} kW IEC {h['motor'][1]}, {red['ad']} i={h['oran_red']:g}, çıkış {h['tork']:.0f} Nm"],
        ["Mil / yatak", f"Ø{h['mil']} (redüktörde Ø{red['D']}) / {h['yatak']['ad']}"],
        ["Boşaltma", f"DN{h['dn']} kelebek vana, ağız yerden {h['bos']:g} mm"],
        ["Ayak", f"{h['n_ayak']} × kutu profil {s['ayak']}"],
        ["Dolu ağırlık (yaklaşık)", f"{h['m_dolu']:.0f} kg"],
    ]


def resim_bilgisi(istek, s, h):
    """Teknik resim için ürüne özgü bilgiler. Konveyörle aynı anahtarlar: 'boy' kaplama dış çapı, 'kot' ağız kotu,
    'faydali_genislik' iç çap, 'istasyonlar' eksenin yeri; 'detay' taban ve boşaltma bölgesi."""
    kay = _kaydir(h)
    fl = K.FLANS_PN16[h["dn"]]
    return dict(
        urun=AD, istasyonlar=[kay], kot=h["z_ust"] + AGIZ_LAMA[1], boy=2 * kay, faydali_genislik=h["D"],
        detay=dict(x=(kay - 330.0, kay + 330.0), z=(h["bos"] - 30.0, h["bos"] + 390.0),
                   olcu=(kay - fl["D"] / 2.0, kay + fl["D"] / 2.0, h["z_v1"] + fl["b"], f"Ø{fl['D']} (DN{h['dn']} PN16)")),
        ust_not="",
        ozellikler=[tuple(x) for x in rapor_ozeti(istek, s, h)[:8]],
    )


def kesim_notlari(istek, s, h):
    rz = h["rezistans"]
    ms = K.MANSON[rz["dis"]]
    return [
        f"İç gövde: Ø{h['D']:g} iç çap, {h['ti']:g} mm sac, açınım {math.pi * (h['D'] + h['ti']):.0f} × {h['Hs']:g} mm.",
        f"Ceket gövdesi: Ø{2 * h['Rj']:g} iç çap, {h['tj']:g} mm sac; alt kenardan {h['z_isi'] - h['z_jkenar']:.0f} mm "
        f"yukarıda {h['n_isi']} adet Ø{ms['D']:g} manşon deliği, açılar: " + ", ".join(f"{a:g}°" for a in h["isi_aci"]) + ".",
        f"Ayak bindirme sacları {h['n_ayak']} adet, açılar: " + ", ".join(f"{a:g}°" for a in h["ayak_aci"]) + ".",
        f"Köprü plakası: ortada Ø{h['mil'] + 12:g} mil deliği, iki yanında {h['yatak']['J'] / 2:g} mm'de yatak cıvata delikleri.",
        f"Fener tablası: ortada Ø{2 * (S.kovan_r(h['reduktor']['D'], h['reduktor']['a']) + 1.5):.0f} delik, "
        f"±{h['e_red']:.1f} mm'de 4 redüktör cıvata deliği ({h['cv_red']}).",
    ]
