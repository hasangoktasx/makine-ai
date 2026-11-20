"""Birleşim ve mesnet hesapları: köşe kaynağı, cıvata grubu, kolon taban plakası, tekil temel, eşdeğer deprem yükü.

Her denetim küçük, saf bir işlevdir ve sözlük döndürür: gecti, kullanim (≥1 ise yetmiyor), aciklama ve hesabın ara
değerleri. Hesap tutmazsa `secenekler` listesi gelir; her şık dict(etiket, aciklama, oneri, karar) ve şıkların sonucu
işlevin kendisinde yeniden hesaplanmıştır (yapi.py `_ekle_secenek` ile aynı düzen). Şık varsa tam bir tanesi oneri=True.

Birimler: kuvvet N, uzunluk mm, moment Nmm, gerilme MPa (N/mm²). Zemin gerilmesi kPa, deprem ağırlığı N.

Yük ve güvenlik yaklaşımı [yaklaşık, mühendis kontrolü gerekir]:
- Çelik birleşimlerde (kaynak, cıvata, taban plakası) girilen yükler KULLANMA (karakteristik) yükleridir. Tasarım yükü
  yuk_katsayisi × yük (varsayılan 1.4 ≈ 1.35 G ile 1.5 Q arası tek katsayı) alınır. Dayanımlar TS EN 1993-1-8 ile:
  γM0 = 1.0 (plaka eğilmesi), γM2 = 1.25 (kaynak, cıvata, ezilme). Yükler zaten çarpanlıysa yuk_katsayisi=1.0 verin.
- Temelde zemin emniyet gerilmesi yaklaşımı: kullanma yükleri katsayısız, zemin emniyet gerilmesi (varsayılan 150 kPa),
  devrilme ve kayma için güvenlik katsayısı 1.5.
- Deprem: TBDY 2018 Eşdeğer Deprem Yükü Yöntemi (4.7), taban kesme kuvveti; katlara dağıtım burada yapılmaz.

Kaynaklar:
- TS EN 1993-1-8:2005 (Eurocode 3, birleşimler): 3.6.1 Tablo 3.4 (cıvata kesme, çekme, ezilme, zımbalama),
  Tablo 3.3 (kenar ve aralık mesafeleri), 4.5 (köşe kaynağı kuralları), 4.5.3.2 (yönlü yöntem), 4.5.3.3 (basit yöntem),
  Tablo 4.1 (βw), 4.11 (uzun bindirme kaynağı), 6.2.2 (taban sürtünmesi 0.2, ankraj kesmesi), 6.2.5 (fjd = βj·kj·fcd).
- TS EN 1993-1-1 Tablo 3.1: fy/fu (S235 235/360, S275 275/430, S355 355/510; t > 40 mm'de fy 215/255/335).
- ISO 898-1: cıvata sınıfları (fub, fyb). ISO 724 / EN 1993-1-8: gerilme alanı As. EN 1090-2: delik boşluğu d0.
- TBDY 2018 (Resmî Gazete 18.03.2018, 30364 mükerrer; metin resmigazete.gov.tr/eskiler/2018/03/20180318M1-2-1.pdf
  adresinden okunarak doğrulandı): Denk. 2.1 (SDS = SS·FS, SD1 = S1·F1), Tablo 2.1/2.2 (FS, F1), Denk. 2.2–2.3
  (spektrum, TA, TB; TL = 6 s), Tablo 3.1 (I), Tablo 3.2 (DTS), Denk. 4.1 (Ra), Tablo 4.1 (R, D; çelik C11–C33),
  Denk. 4.19 (VtE = mt·SaR(Tp) ≥ 0.04·mt·I·SDS·g), 4.7.3.4 Denk. 4.27 (TpA = Ct·HN^(3/4)).
- İl tablosu (DEPREM_IL) DOĞRULANAMADI: AFAD Türkiye Deprem Tehlike Haritası (tdth.afad.gov.tr) etkileşimli ve
  buradan sorgulanamadı. Değerler bir ikincil sitenin il tablosundan [yaklaşık]; gerçek proje için koordinattan
  AFAD değeri girilmelidir.
"""
import math

# ================================================================ malzemeler [standart]
CELIK = {   # TS EN 1993-1-1 Tablo 3.1: (fy t≤40, fy 40<t≤80, fu t≤40), βw: TS EN 1993-1-8 Tablo 4.1
    "S235": dict(fy=235.0, fy40=215.0, fu=360.0, bw=0.80),
    "S275": dict(fy=275.0, fy40=255.0, fu=430.0, bw=0.85),
    "S355": dict(fy=355.0, fy40=335.0, fu=510.0, bw=0.90),
}
CIVATA_SINIF = {   # ISO 898-1: fub, fyb (MPa); αv: TS EN 1993-1-8 Tablo 3.4 (diş kesme düzleminde)
    "4.6": dict(fub=400.0, fyb=240.0, av=0.6),
    "5.6": dict(fub=500.0, fyb=300.0, av=0.6),
    "8.8": dict(fub=800.0, fyb=640.0, av=0.6),
    "10.9": dict(fub=1000.0, fyb=900.0, av=0.5),
}
# d: anma çapı, As: gerilme alanı mm², d0: normal delik (EN 1090-2: M12–M14 +1, M16–M24 +2, M27 ve üstü +3),
# s: anahtar ağzı (ISO 4017), zımbalama ortalama çapı dm ≈ 1.077·s için
CIVATA = {
    "M10": dict(d=10, As=58.0, d0=11, s=16), "M12": dict(d=12, As=84.3, d0=13, s=18),
    "M14": dict(d=14, As=115.0, d0=15, s=21), "M16": dict(d=16, As=157.0, d0=18, s=24),
    "M20": dict(d=20, As=245.0, d0=22, s=30), "M22": dict(d=22, As=303.0, d0=24, s=34),
    "M24": dict(d=24, As=353.0, d0=26, s=36), "M27": dict(d=27, As=459.0, d0=30, s=41),
    "M30": dict(d=30, As=561.0, d0=33, s=46), "M36": dict(d=36, As=817.0, d0=39, s=55),
}
BETON = {"C20/25": 20.0, "C25/30": 25.0, "C30/37": 30.0, "C35/45": 35.0}   # fck MPa (TS EN 206 / TS 500)
SAC_KALINLIK = [8, 10, 12, 15, 20, 25, 30, 35, 40, 45, 50]                   # piyasada bulunan levha kalınlıkları
KAYNAK_A = [3, 4, 5, 6, 7, 8, 10, 12]                                       # kaynak boğaz kalınlıkları
GM0, GM2 = 1.0, 1.25
YUK_KATSAYISI = 1.4


def _fy(malzeme, t):
    m = CELIK[malzeme]
    return m["fy"] if t <= 40 else m["fy40"]


def _tek_oneri(sec):
    """Şık listesinde tam bir oneri=True kalsın: işaretli ilk şık, yoksa ilk şık."""
    if not sec:
        return sec
    i = next((k for k, s in enumerate(sec) if s.get("oneri")), 0)
    for k, s in enumerate(sec):
        s["oneri"] = k == i
    return sec


def _e(olcu):
    """Ölçüye yönelme eki: 'M20' → "M20'ye", 'M24' → "M24'e", 'M30' → "M30'a" (sayının okunuşuna göre)."""
    n = int("".join(ch for ch in olcu if ch.isdigit()) or 0)
    birler = {1: "e", 2: "ye", 3: "e", 4: "e", 5: "e", 6: "ya", 7: "ye", 8: "e", 9: "a"}
    onlar = {1: "a", 2: "ye", 3: "a", 4: "a", 5: "ye", 6: "a", 7: "e", 8: "e", 9: "a"}
    ek = birler[n % 10] if n % 10 else onlar.get(n // 10 % 10, "e")
    return f"{olcu}'{ek}"


def _yuvarla_yukari(x, adim):
    return int(math.ceil(x / adim - 1e-9) * adim)


# ================================================================ 1. köşe kaynağı
def kose_kaynagi(a, boy, F_boyuna=0.0, F_enine=0.0, adet=1, malzeme="S235", t_min=None, t_max=None,
                 yontem="yonlu", uc_dusumu=True, bindirme=False, yuk_katsayisi=YUK_KATSAYISI, _secenekli=True):
    """Köşe kaynağı denetimi (TS EN 1993-1-8, 4.5).

    a: boğaz kalınlığı mm (bacak boyu z ise a = 0.707·z; `bacaktan_bogaz`). boy: tek dikişin boyu mm. adet: aynı yükü
    paylaşan dikiş sayısı (iki yandan kaynakta 2). F_boyuna: dikiş eksenine paralel kuvvet (τ∥), F_enine: dikiş eksenine
    dik, birleşim düzlemindeki kuvvet (45° boğazda σ⊥ = τ⊥ = F/(√2·a·l)). Kuvvetler kullanma yükü, N.
    yontem 'yonlu' (4.5.3.2): √(σ⊥² + 3(τ⊥² + τ∥²)) ≤ fu/(βw·γM2) ve σ⊥ ≤ 0.9·fu/γM2.
    yontem 'basit' (4.5.3.3): Fw,Ed / (a·l) ≤ fu/(√3·βw·γM2) (yöne bakmaz, güvenli yanda).
    Etkin boy: uc_dusumu ise l − 2a (dikişin uçlarındaki krater; EN tam kesitli dikişte düşüm istemez, atölye
    alışkanlığıyla güvenli yanda [yaklaşık]). bindirme ise uzun dikiş azaltması βLw (4.11, l > 150a).
    Geometri kuralları: a ≥ 3 mm, l ≥ max(30 mm, 6a) (4.5.2, 4.5.1); t_min/t_max verilirse yaygın atölye kuralı
    √t_max − 0.5 ≤ a ≤ 0.7·t_min (DIN 18800-1 kökenli [yaklaşık]).
    """
    m = CELIK[malzeme]
    fu, bw = m["fu"], m["bw"]
    Fp, Fe = yuk_katsayisi * F_boyuna, yuk_katsayisi * F_enine
    l_et = boy - 2 * a if uc_dusumu else boy
    sorunlar = []
    if l_et <= 0:
        return dict(gecti=False, kullanim=None, aciklama="Kaynak boyu boğaz kalınlığına göre çok kısa.", secenekler=[])
    bLw = 1.0
    if bindirme and boy > 150 * a:
        bLw = max(0.6, min(1.0, 1.2 - 0.2 * boy / (150 * a)))
    alan = a * l_et * adet * bLw
    sig = Fe / math.sqrt(2) / alan                       # σ⊥
    tau_d = Fe / math.sqrt(2) / alan                     # τ⊥
    tau_p = Fp / alan                                    # τ∥
    if yontem == "basit":
        fvw = fu / (math.sqrt(3) * bw * GM2)
        gerilme = math.hypot(Fp, Fe) / alan
        kullanim = gerilme / fvw
        sinir = fvw
    else:
        gerilme = math.sqrt(sig**2 + 3 * (tau_d**2 + tau_p**2))
        sinir = fu / (bw * GM2)
        kullanim = max(gerilme / sinir, sig / (0.9 * fu / GM2))
    a_min = 3.0
    if t_max:
        a_min = max(a_min, math.sqrt(t_max) - 0.5)
    a_maks = 0.7 * t_min if t_min else None
    if a < a_min - 1e-9:
        sorunlar.append(f"boğaz a={a:g} mm, en az {a_min:.1f} mm olmalı")
    if a_maks and a > a_maks + 1e-9:
        sorunlar.append(f"boğaz a={a:g} mm, ince saca göre en çok {a_maks:.1f} mm olabilir")
    if boy < max(30.0, 6 * a):
        sorunlar.append(f"dikiş boyu {boy:g} mm, en az {max(30.0, 6 * a):g} mm olmalı")
    gecti = kullanim <= 1.0 and not sorunlar
    ac = (f"Köşe kaynağı a={a:g} mm × {boy:g} mm × {adet} dikiş ({malzeme}, {yontem} yöntem): "
          f"eşdeğer gerilme {gerilme:.0f} MPa, sınır {sinir:.0f} MPa, kullanım {kullanim:.2f}.")
    if sorunlar:
        ac += " Kural dışı: " + "; ".join(sorunlar) + "."
    s = dict(gecti=gecti, kullanim=round(kullanim, 3), aciklama=ac, gerilme=round(gerilme, 1), sinir=round(sinir, 1),
             etkin_boy=l_et, a_min=round(a_min, 1), a_maks=None if a_maks is None else round(a_maks, 1),
             tasarim_kuvveti=round(math.hypot(Fp, Fe)), yontem=yontem)
    if gecti or not _secenekli:
        return s
    kw = dict(F_boyuna=F_boyuna, F_enine=F_enine, malzeme=malzeme, t_min=t_min, t_max=t_max, yontem=yontem,
              uc_dusumu=uc_dusumu, bindirme=bindirme, yuk_katsayisi=yuk_katsayisi, _secenekli=False)
    sec = []
    for a2 in KAYNAK_A:                                  # aynı boyda daha kalın dikiş
        if a2 >= a_min - 1e-9 and (a_maks is None or a2 <= a_maks + 1e-9) and a2 != a:
            r = kose_kaynagi(a2, boy, adet=adet, **kw)
            if r["gecti"]:
                sec.append(dict(etiket=f"Kaynak dikişini a={a2:g} mm yap", oneri=True,
                                aciklama=f"Boy aynı kalır ({boy:g} mm); kullanım {r['kullanim']:.2f} olur. "
                                         f"Kalın dikiş birkaç pasoda çekilir, biraz daha uzun sürer.",
                                karar=f"köşe kaynağı a={a2:g} mm, boy {boy:g} mm"))
                break
    a3 = min(max(a, a_min), a_maks) if a_maks else max(a, a_min)
    a3 = next((k for k in KAYNAK_A if k >= a3 - 1e-9 and (a_maks is None or k <= a_maks + 1e-9)), a3)
    for b2 in range(_yuvarla_yukari(max(boy, 30.0, 6 * a3), 10), 3001, 10):   # dikişi uzat
        r = kose_kaynagi(a3, b2, adet=adet, **kw)
        if r["gecti"]:
            if b2 != boy or a3 != a:
                sec.append(dict(etiket=f"Dikişi {b2} mm'ye uzat (a={a3:g} mm)", oneri=False,
                                aciklama=f"Kalınlık aynı kalır, kaynak boyu uzar; kullanım {r['kullanim']:.2f}. "
                                         f"Parçada bu kadar kaynatılacak kenar olmalı.",
                                karar=f"köşe kaynağı a={a3:g} mm, boy {b2} mm"))
            break
    if adet == 1:
        r = kose_kaynagi(a3, boy, adet=2, **kw)
        if r["gecti"]:
            sec.append(dict(etiket="Parçayı iki yandan kaynat", oneri=False,
                            aciklama=f"Aynı boyda karşılıklı iki dikiş (a={a3:g} mm); kullanım {r['kullanim']:.2f}.",
                            karar=f"köşe kaynağı iki yandan, a={a3:g} mm, boy {boy:g} mm"))
    if not sorunlar and kullanim > 1.0:
        F_izin = math.hypot(F_boyuna, F_enine) / kullanim
        sec.append(dict(etiket=f"Yükü {F_izin / 1000:.1f} kN ile sınırla", oneri=False,
                        aciklama="Kaynak değişmez; kullanımda bu yük aşılmamalı.",
                        karar=f"kaynak yükü en çok {F_izin / 1000:.1f} kN"))
    s["secenekler"] = _tek_oneri(sec)
    return s


def bacaktan_bogaz(z):
    """Eşit bacaklı köşe kaynağında bacak boyu z → boğaz a = z/√2."""
    return z / math.sqrt(2)


# ================================================================ 2. cıvata
def _civata_tek(olcu, sinif, Fv, Ft, kesme_duzlemi=1, levha_t=None, levha_malzeme="S235",
                e1=None, e2=None, p1=None, p2=None, dis_kesmede=True):
    """Tek cıvatanın tasarım kuvvetleri (Fv kesme, Ft çekme; N, çarpanlı) altında TS EN 1993-1-8 Tablo 3.4 denetimi.
    Kenar/aralık verilmezse e1 = 2·d0, e2 = 1.5·d0, p1 = p2 = 3·d0 alınır. Ezilmede kuvvet yönü bilinmediği için
    kenar ve iç cıvata katsayılarının küçüğü kullanılır (güvenli yanda). Kaldıraç (prying) etkisi yok [yaklaşık]."""
    c, k = CIVATA[olcu], CIVATA_SINIF[sinif]
    d, d0, As = c["d"], c["d0"], c["As"]
    e1, e2 = e1 or 2.0 * d0, e2 or 1.5 * d0
    p1, p2 = p1 or 3.0 * d0, p2 or 3.0 * d0
    av = k["av"] if dis_kesmede else 0.6
    A = As if dis_kesmede else math.pi * d * d / 4
    FvRd = kesme_duzlemi * av * k["fub"] * A / GM2
    FtRd = 0.9 * k["fub"] * As / GM2
    oran = dict(kesme=Fv / FvRd, cekme=Ft / FtRd, birlesik=Fv / FvRd + Ft / (1.4 * FtRd))
    deger = dict(FvRd=round(FvRd), FtRd=round(FtRd))
    sorun = []
    if levha_t:
        lm = CELIK[levha_malzeme]
        ab = min(e1 / (3 * d0), p1 / (3 * d0) - 0.25, k["fub"] / lm["fu"], 1.0)
        k1 = min(2.8 * e2 / d0 - 1.7, 1.4 * p2 / d0 - 1.7, 2.5)
        FbRd = k1 * ab * lm["fu"] * d * levha_t / GM2
        oran["ezilme"] = Fv / FbRd if FbRd > 0 else 99.0
        deger["FbRd"] = round(FbRd)
        if Ft > 0:
            dm = 1.077 * c["s"]
            BpRd = 0.6 * math.pi * dm * levha_t * lm["fu"] / GM2
            oran["zimbalama"] = Ft / BpRd
            deger["BpRd"] = round(BpRd)
        if e1 < 1.2 * d0 or e2 < 1.2 * d0:
            sorun.append(f"kenar mesafesi en az {1.2 * d0:.0f} mm olmalı")
        if p1 < 2.2 * d0 or p2 < 2.4 * d0:
            sorun.append(f"cıvata aralığı en az {2.2 * d0:.0f} / {2.4 * d0:.0f} mm olmalı")
    kullanim = max(oran.values())
    return dict(gecti=kullanim <= 1.0 and not sorun, kullanim=round(kullanim, 3),
                oranlar={a: round(v, 3) for a, v in oran.items()}, sorun=sorun,
                yonetim=max(oran, key=oran.get), **deger)


_YONETIM = dict(kesme="cıvatanın kesilmesi", cekme="cıvatanın kopması (çekme)", birlesik="kesme + çekme birlikte",
                ezilme="sacın delik kenarında ezilmesi", zimbalama="başın sacı zımbalaması")


def _civata_secenekleri(hesap, olcu, sinif, adet, levha_t, adet_degisir=True):
    """Ortak cıvata şıkları. hesap(olcu, sinif, adet, levha_t) → tek cıvata sonucu."""
    sec = []
    sirali = list(CIVATA)
    for o2 in sirali[sirali.index(olcu) + 1:]:
        if o2 in ("M14", "M22", "M27"):                          # piyasada az bulunan ölçüler önerilmez
            continue
        r = hesap(o2, sinif, adet, levha_t)
        if r["gecti"]:
            sec.append(dict(etiket=f"Cıvatayı {_e(o2)} büyüt", oneri=True,
                            aciklama=f"Aynı sayıda ({adet}) {o2} {sinif}; en çok zorlanan cıvatada kullanım "
                                     f"{r['kullanim']:.2f}. Delikler {CIVATA[o2]['d0']} mm delinir.",
                            karar=f"cıvata {adet}×{o2} {sinif}"))
            break
    if sinif != "10.9":
        r = hesap(olcu, "10.9", adet, levha_t)
        if r["gecti"]:
            sec.append(dict(etiket=f"Cıvata sınıfını 10.9 yap ({olcu})", oneri=False,
                            aciklama=f"Ölçü ve delikler aynı; daha sert ve pahalı cıvata. Kullanım {r['kullanim']:.2f}.",
                            karar=f"cıvata {adet}×{olcu} 10.9"))
    if adet_degisir:
        for n2 in range(adet + 1, 4 * adet + 3):
            r = hesap(olcu, sinif, n2, levha_t)
            if r["gecti"]:
                sec.append(dict(etiket=f"Cıvata sayısını {n2} yap ({olcu} {sinif})", oneri=False,
                                aciklama=f"Bağlantı plakası büyüyebilir; kullanım {r['kullanim']:.2f}.",
                                karar=f"cıvata {n2}×{olcu} {sinif}"))
                break
    if levha_t:
        for t2 in SAC_KALINLIK:
            if t2 <= levha_t:
                continue
            r = hesap(olcu, sinif, adet, t2)
            if r["gecti"]:
                sec.append(dict(etiket=f"Bağlantı sacını {t2} mm yap", oneri=False,
                                aciklama=f"Cıvatalar aynı; delik kenarı ezilmez. Kullanım {r['kullanim']:.2f}. "
                                         f"(Profil gövdesi inceyse oraya ek sac kaynatılır.)",
                                karar=f"bağlantı sacı {t2} mm"))
                break
    return _tek_oneri(sec)


def civata_grubu(olcu="M16", sinif="8.8", adet=4, kesme=0.0, cekme=0.0, kesme_duzlemi=1, levha_t=None,
                 levha_malzeme="S235", e1=None, e2=None, p1=None, p2=None, dis_kesmede=True,
                 yuk_katsayisi=YUK_KATSAYISI, _secenekli=True):
    """Merkezi yüklü cıvata grubu (TS EN 1993-1-8, 3.6.1 Tablo 3.4). Kesme ve çekme cıvatalara eşit dağılır.
    kesme, cekme: gruba gelen toplam kullanma yükü, N. kesme_duzlemi: tek tesirli 1, çift tesirli 2.
    levha_t: ezilme ve zımbalamada en ince sac (çift tesirlide ortadaki sac ya da iki dış sacın toplamının küçüğü).
    Kesme: Fv,Rd = αv·fub·As/γM2 (αv 0.6; 10.9'da 0.5). Çekme: Ft,Rd = 0.9·fub·As/γM2.
    Birlikte: Fv,Ed/Fv,Rd + Ft,Ed/(1.4·Ft,Rd) ≤ 1. Ezilme: Fb,Rd = k1·αb·fu·d·t/γM2. Zımbalama: Bp,Rd = 0.6·π·dm·t·fu/γM2.
    Grup etkisi (uzun bağlantı, 3.8) ve kaldıraç etkisi alınmaz [yaklaşık]."""
    kw = dict(kesme_duzlemi=kesme_duzlemi, levha_malzeme=levha_malzeme, e1=e1, e2=e2, p1=p1, p2=p2,
              dis_kesmede=dis_kesmede)
    Fv, Ft = yuk_katsayisi * kesme, yuk_katsayisi * cekme

    def hesap(o, s_, n, t):
        return _civata_tek(o, s_, Fv / n, Ft / n, levha_t=t, **kw)

    r = hesap(olcu, sinif, adet, levha_t)
    ac = (f"{adet}×{olcu} {sinif}: cıvata başına kesme {Fv / adet / 1000:.1f} kN, çekme {Ft / adet / 1000:.1f} kN "
          f"(tasarım); kesme taşıma {r['FvRd'] / 1000:.1f} kN, çekme taşıma {r['FtRd'] / 1000:.1f} kN"
          + (f", ezilme {r['FbRd'] / 1000:.1f} kN" if "FbRd" in r else "")
          + f". Kullanım {r['kullanim']:.2f} ({_YONETIM[r['yonetim']]}).")
    if r["sorun"]:
        ac += " Kural dışı: " + "; ".join(r["sorun"]) + "."
    s = dict(r, aciklama=ac, civata_basi_kesme=round(Fv / adet), civata_basi_cekme=round(Ft / adet))
    if not s["gecti"] and _secenekli:
        s["secenekler"] = _civata_secenekleri(hesap, olcu, sinif, adet, levha_t)
    return s


def civata_dagilimi(noktalar, Vx=0.0, Vy=0.0, yuk_noktasi=None, M=0.0):
    """Dışmerkez kesmede elastik yöntem: her cıvatanın kuvveti (N), yükler olduğu gibi (çarpansız) dağıtılır.
    noktalar: [(x, y)] mm. Vx, Vy: kesme bileşenleri; yuk_noktasi: yükün etkidiği nokta (verilmezse ağırlık merkezi);
    M: ayrıca düzlem içi burulma momenti Nmm (saat yönü tersine artı). F_i = V/n + M_o·r_i⊥/Σr²."""
    n = len(noktalar)
    xc = sum(p[0] for p in noktalar) / n
    yc = sum(p[1] for p in noktalar) / n
    yx, yy = yuk_noktasi if yuk_noktasi else (xc, yc)
    Mo = M + Vy * (yx - xc) - Vx * (yy - yc)
    J = sum((p[0] - xc) ** 2 + (p[1] - yc) ** 2 for p in noktalar)
    kuv = []
    for x, y in noktalar:
        fx = Vx / n - (Mo * (y - yc) / J if J else 0.0)
        fy = Vy / n + (Mo * (x - xc) / J if J else 0.0)
        kuv.append(math.hypot(fx, fy))
    return dict(merkez=(round(xc, 1), round(yc, 1)), moment=Mo, kuvvetler=kuv, en_buyuk=max(kuv),
                en_cok_zorlanan=kuv.index(max(kuv)))


def civata_dismerkez(noktalar, olcu="M16", sinif="8.8", Vx=0.0, Vy=0.0, yuk_noktasi=None, M=0.0, cekme=0.0,
                     kesme_duzlemi=1, levha_t=None, levha_malzeme="S235", dis_kesmede=True,
                     yuk_katsayisi=YUK_KATSAYISI, _secenekli=True):
    """Dışmerkez kesmeli cıvata grubu (elastik yöntem, `civata_dagilimi`); en çok zorlanan cıvata Tablo 3.4 ile
    denetlenir. Kenar mesafeleri bilinmediğinden ezilmede e1 = 2·d0, p1 = 3·d0 varsayılır [yaklaşık].
    Şıklar: büyük cıvata, 10.9, cıvataları dağıtmak (aynı düzen 1.25 / 1.5 / 2 kat açılır), kalın sac."""
    kw = dict(kesme_duzlemi=kesme_duzlemi, levha_malzeme=levha_malzeme, dis_kesmede=dis_kesmede)
    g = yuk_katsayisi

    def hesap_duzen(nok, o, s_, t):
        dg = civata_dagilimi(nok, g * Vx, g * Vy, yuk_noktasi, g * M)
        return _civata_tek(o, s_, dg["en_buyuk"], g * cekme / len(nok), levha_t=t, **kw), dg

    r, dg = hesap_duzen(noktalar, olcu, sinif, levha_t)
    ac = (f"{len(noktalar)}×{olcu} {sinif} dışmerkez kesme: burulma momenti {dg['moment'] / 1e6:.2f} kNm (tasarım), "
          f"en çok zorlanan cıvata (#{dg['en_cok_zorlanan'] + 1}) {dg['en_buyuk'] / 1000:.1f} kN; kesme taşıma "
          f"{r['FvRd'] / 1000:.1f} kN. Kullanım {r['kullanim']:.2f} ({_YONETIM[r['yonetim']]}).")
    s = dict(r, aciklama=ac, en_buyuk_kuvvet=round(dg["en_buyuk"]), kuvvetler=[round(k) for k in dg["kuvvetler"]],
             moment=round(dg["moment"]))
    if s["gecti"] or not _secenekli:
        return s
    sec = _civata_secenekleri(lambda o, s_, n, t: hesap_duzen(noktalar, o, s_, t)[0], olcu, sinif,
                              len(noktalar), levha_t, adet_degisir=False)
    xc, yc = dg["merkez"]
    for k in (1.25, 1.5, 2.0):
        nok2 = [(xc + (x - xc) * k, yc + (y - yc) * k) for x, y in noktalar]
        r2, _ = hesap_duzen(nok2, olcu, sinif, levha_t)
        if r2["gecti"]:
            sec.append(dict(etiket=f"Cıvataları {k:g} kat aralıklı diz", oneri=False,
                            aciklama=f"Aynı cıvatalar, daha geniş yerleşim; bağlantı plakası büyür. "
                                     f"Kullanım {r2['kullanim']:.2f}.",
                            karar=f"cıvata düzeni {k:g} kat açılır"))
            break
    s["secenekler"] = _tek_oneri(sec)
    return s


# ================================================================ 3. kolon taban plakası ve ankraj
def _taban(P, M, V, h, b, B, L, t, ankraj, ankraj_sinif, ankraj_adet, kenar, fck, malzeme, kj):
    """Taban plakası çekirdek hesabı; P, M, V tasarım değerleri (P basınç artı). Bkz. kolon_tabani."""
    c, k = CIVATA[ankraj], CIVATA_SINIF[ankraj_sinif]
    d = c["d"]
    fjd = (2.0 / 3.0) * kj * fck / 1.5                          # TS EN 1993-1-8 6.2.5, βj = 2/3, fcd = fck/1.5
    q = fjd * B
    f = L / 2.0 - kenar                                          # ankraj ekseninin plaka ortasına uzaklığı
    taraf = max(1, ankraj_adet // 2)
    T = 0.0
    beton_oran = 0.0
    sorun = []
    M = abs(M)
    if P > 0:
        e = M / P
        e_kr = L / 2.0 - P / (2.0 * q)
        if e <= e_kr:                                            # ankraj çekmesiz: dikdörtgen basınç bloğu
            Y = L - 2 * e
            fp = P / (B * Y) if Y > 0 else 99.0
            beton_oran = fp / fjd
        else:                                                    # büyük dışmerkezlik: ankraj çeker
            a_ = f + L / 2.0
            disk = a_ * a_ - 2 * P * (e + f) / q
            beton_oran = 2 * P * (e + f) / (q * a_ * a_)        # basınç bölgesinin ankraj hattına kadar dolma oranı
            if disk < 0:
                Y, fp, T = L, 99.0 * fjd, 0.0
                sorun.append("plaka bu momente küçük (beton ezilir)")
            else:
                Y = a_ - math.sqrt(disk)
                fp = fjd
                T = q * Y - P
    else:                                                        # kolon çeker (kalkma)
        Y, fp = 0.0, 0.0
        T = -P / 2.0 + M / (2.0 * f) if f > 0 else -P
    T_ank = T / taraf
    # plaka eğilmesi (konsol), birim genişlik başına moment
    m_ = (L - 0.95 * h) / 2.0
    n_ = (B - 0.8 * b) / 2.0
    Mp = 0.0
    if fp > 0:
        Mp_m = fp * m_ * m_ / 2.0 if Y >= m_ else fp * Y * (m_ - Y / 2.0)
        Mp = max(Mp_m, fp * n_ * n_ / 2.0)
    x = f - h / 2.0                                              # ankraj ile başlık yüzü arası kol
    Mt = 0.0
    if T > 0 and x > 0:
        beff = min(B, taraf * 2.0 * x)                           # 45° yayılma [yaklaşık]
        Mt = T * x / beff
    Mpl = max(Mp, Mt, 1e-9)
    t_ger = math.sqrt(4.0 * Mpl * GM0 / _fy(malzeme, 30))
    if t_ger > 40:
        t_ger = math.sqrt(4.0 * Mpl * GM0 / _fy(malzeme, 50))
    t_kul = t if t else next((s for s in SAC_KALINLIK if s >= t_ger - 1e-9), None)
    # ankraj: çekme (kesilmiş diş, EN 1993-1-8 3.6.1(3) 0.85 azaltma) ve kesme (6.2.2(7))
    FtRd = 0.85 * 0.9 * k["fub"] * c["As"] / GM2
    ab = 0.44 - 0.0003 * k["fyb"]
    FvbRd = ab * k["fub"] * c["As"] / GM2
    Ff = 0.2 * max(P, 0.0)
    V_ank = max(0.0, abs(V) - Ff) / ankraj_adet
    oran = dict(beton=beton_oran, ankraj_cekme=T_ank / FtRd, ankraj_kesme=V_ank / FvbRd,
                ankraj_birlesik=V_ank / FvbRd + T_ank / (1.4 * FtRd),
                plaka=(t_ger / t_kul) ** 2 if t_kul else 99.0)
    if kenar < 1.2 * c["d0"]:
        sorun.append(f"ankraj kenar mesafesi en az {1.2 * c['d0']:.0f} mm olmalı")
    if x < 1.5 * d:
        sorun.append(f"ankraj kolon başlığına çok yakın (kol {x:.0f} mm, somun için en az {1.5 * d:.0f} mm)")
    kul = max(oran.values())
    return dict(gecti=kul <= 1.0 and not sorun, kullanim=round(kul, 3), oranlar={a: round(v, 3) for a, v in oran.items()},
                sorun=sorun, fjd=round(fjd, 2), basinc=round(min(fp, 99.0), 2), basinc_boyu=round(Y, 1),
                ankraj_cekme=round(T_ank), ankraj_FtRd=round(FtRd), ankraj_kesme=round(V_ank), ankraj_FvbRd=round(FvbRd),
                surtunme=round(Ff), t_gerekli=round(t_ger, 1), t=t_kul, B=B, L=L, f=f, yonetim=max(oran, key=oran.get))


def kolon_tabani(N, M=0.0, V=0.0, kolon="HEA 200", B=None, L=None, t=None, ankraj="M20", ankraj_sinif="4.6",
                 ankraj_adet=4, kenar=None, beton="C25/30", malzeme="S235", kj=1.0, yuk_katsayisi=YUK_KATSAYISI,
                 h=None, b=None, _secenekli=True):
    """Moment aktaran kolon tabanı: dikdörtgen plaka, kolonun iki yanında eşit sayıda ankraj (moment L yönünde).
    N: kolon eksenel kuvveti (basınç artı, çekme eksi), M: taban momenti Nmm, V: taban kesmesi N; kullanma yükleri.
    Yöntem [yaklaşık]: rijit plaka, betonda dikdörtgen basınç bloğu (fjd = βj·kj·fck/γc; βj = 2/3, kj = 1 yani taban
    harcı ve temel genişliğinden ek dayanım alınmaz; güvenli yanda). Dışmerkezlik e = M/N kritik değeri aşarsa basınç
    bloğu boyu Y ve ankraj çekmesi T denge denklemlerinden (AISC Design Guide 1 'büyük moment' yaklaşımı) bulunur.
    Plaka kalınlığı: başlık dışındaki konsol (m = (L − 0.95h)/2, n = (B − 0.8b)/2) plastik eğilme t = √(4·Mpl/fy);
    çekme tarafında ankraj kuvveti kol x ile, 45° yayılan genişliğe dağıtılır. Ankraj: çekme 0.85·0.9·fub·As/γM2
    (kesilmiş diş), kesme TS EN 1993-1-8 6.2.2(7) αb = 0.44 − 0.0003·fyb; önce taban sürtünmesi 0.2·N.
    Hesaplanmayan: beton koni kırılması, ankraj gömme boyu (pratikte ≥ 20d kancalı/pullu), kesme takozu, kaynak.
    Deprem durumunda ankrajlar TBDY 2018 gereği D katsayısıyla büyütülmüş kuvvetle boyutlandırılmalıdır."""
    if h is None or b is None:
        from . import yapisal as YS
        o = YS.ozellik(kolon)
        h, b = h or o["h"], b or o["b"]
    d = CIVATA[ankraj]["d"]
    kenar = kenar or max(50.0, 2.5 * d)
    L = L or _yuvarla_yukari(h + 2 * (kenar + 1.5 * d), 10)
    B = B or _yuvarla_yukari(b + 100, 10)
    fck = BETON[beton]
    g = yuk_katsayisi
    args = (g * N, g * M, g * V, h, b)

    def hesap(B_, L_, t_, ank, sinif, n):
        k_ = kenar if ank == ankraj else max(kenar, 2.5 * CIVATA[ank]["d"])
        return _taban(*args, B_, L_, t_, ank, sinif, n, k_, fck, malzeme, kj)

    r = hesap(B, L, t, ankraj, ankraj_sinif, ankraj_adet)
    ac = (f"Taban plakası {B:g}×{L:g}×{r['t'] or '?'} mm ({malzeme}), {ankraj_adet}×{ankraj} {ankraj_sinif} ankraj, "
          f"beton {beton}: beton basıncı {r['basinc']:.1f} / {r['fjd']:.1f} MPa (beton kullanımı {r['oranlar']['beton']:.2f}), ankraj çekmesi "
          f"{r['ankraj_cekme'] / 1000:.1f} / {r['ankraj_FtRd'] / 1000:.1f} kN, gereken plaka {r['t_gerekli']:.1f} mm. "
          f"Kullanım {r['kullanim']:.2f}.")
    if r["sorun"]:
        ac += " Kural dışı: " + "; ".join(r["sorun"]) + "."
    s = dict(r, aciklama=ac)
    if s["gecti"] or not _secenekli:
        return s
    sec = []
    if t and r["t_gerekli"] > t:                                     # yalnız plaka yetmiyor
        t2 = next((x for x in SAC_KALINLIK if x >= r["t_gerekli"] - 1e-9), None)
        if t2:
            r2 = hesap(B, L, t2, ankraj, ankraj_sinif, ankraj_adet)
            if r2["gecti"]:
                sec.append(dict(etiket=f"Taban plakasını {t2} mm yap", oneri=True,
                                aciklama=f"Ölçüler ({B:g}×{L:g} mm) ve ankrajlar aynı; plaka eğilmez. "
                                         f"Kullanım {r2['kullanim']:.2f}.",
                                karar=f"taban plakası {B:g}×{L:g}×{t2} mm"))
    sirali = list(CIVATA)
    for a2 in sirali[sirali.index(ankraj) + 1:]:                     # büyük ankraj
        if a2 in ("M22", "M27") or CIVATA[a2]["d"] > 36:
            continue
        r2 = hesap(B, L, None, a2, ankraj_sinif, ankraj_adet)
        if r2["gecti"]:
            sec.append(dict(etiket=f"Ankrajları {_e(a2)} büyüt (plaka {r2['t']} mm)", oneri=False,
                            aciklama=f"{ankraj_adet} adet {a2} {ankraj_sinif}; kullanım {r2['kullanim']:.2f}.",
                            karar=f"ankraj {ankraj_adet}×{a2} {ankraj_sinif}, taban plakası {B:g}×{L:g}×{r2['t']} mm"))
            break
    if ankraj_adet < 8:
        r2 = hesap(B, L, None, ankraj, ankraj_sinif, ankraj_adet + 2)
        if r2["gecti"]:
            sec.append(dict(etiket=f"Ankraj sayısını {ankraj_adet + 2} yap (plaka {r2['t']} mm)", oneri=False,
                            aciklama=f"Her yanda {(ankraj_adet + 2) // 2} ankraj; kullanım {r2['kullanim']:.2f}.",
                            karar=f"ankraj {ankraj_adet + 2}×{ankraj} {ankraj_sinif}, taban plakası {r2['t']} mm"))
    for ek in range(50, 501, 50):                                    # büyük plaka (moment yönünde uzar)
        L2, B2 = L + ek, B + (ek // 2 // 10) * 10
        r2 = hesap(B2, L2, None, ankraj, ankraj_sinif, ankraj_adet)
        if r2["gecti"]:
            sec.append(dict(etiket=f"Taban plakasını {B2:g}×{L2:g}×{r2['t']} mm yap", oneri=False,
                            aciklama=f"Ankrajlar kolondan uzaklaşır, beton daha geniş yüzeyde taşır. "
                                     f"Kullanım {r2['kullanim']:.2f}. Temel bloğu buna göre geniş olmalı.",
                            karar=f"taban plakası {B2:g}×{L2:g}×{r2['t']} mm"))
            break
    s["secenekler"] = _tek_oneri(sec)
    return s


# ================================================================ 4. tekil temel
def temel(N, M=0.0, H=0.0, B=None, L=None, D=None, zemin=150.0, mu=0.4, devrilme_gk=1.5, kayma_gk=1.5,
          beton_birim=24.0, en_az_derinlik=800, _secenekli=True):
    """Tekil (blok) temel, kullanma yükleri (katsayısız). N: kolondan inen düşey kuvvet N (aşağı artı), M: kolon
    tabanı momenti Nmm, H: yatay kuvvet N (taban kotunda M + H·D devirir). B×L plan (moment L yönünde), D yükseklik mm.
    Blok üstü zemin kotunda kabul edilir; üstündeki dolgu ve pasif zemin direnci alınmaz (güvenli yanda) [yaklaşık].
    Zemin gerilmesi: e = Mt/Nt; e ≤ L/6 ise σ = Nt/A·(1 + 6e/L); L/6 < e ise üçgen dağılım σ = 2Nt/(3B(L/2 − e)).
    Kalkan alan sınırı e ≤ L/3 (tabanın en az yarısı basınçta; yaygın uygulama kuralı). Devrilme Nt·L/2 ≥ gk·Mt,
    kayma μ·Nt ≥ gk·H (μ = 0.4 beton–kum/çakıl [yaklaşık]). zemin: emniyet gerilmesi kPa (zemin etüdünden alınmalı).
    Blok betonarmesi (zımbalama, donatı) hesaplanmaz. Ölçü verilmezse en küçük kare blok seçilir."""
    if B is None or L is None or D is None:
        b_ = temel_sec(N, M, H, zemin=zemin, mu=mu, devrilme_gk=devrilme_gk, kayma_gk=kayma_gk,
                       beton_birim=beton_birim, D=D or en_az_derinlik)
        if b_:
            B, L, D = b_
        else:
            B, L, D = 4000, 4000, D or en_az_derinlik
    G = B * L * D * 1e-9 * beton_birim * 1000.0                 # N
    Nt = N + G
    Mt = abs(M) + abs(H) * D
    A = B * L
    sorun = []
    if Nt <= 0:
        return dict(gecti=False, kullanim=None, aciklama="Temel kalkıyor: çekme kuvveti blok ağırlığından büyük.",
                    secenekler=[])
    e = Mt / Nt
    if e <= L / 6.0:
        smax = Nt / A * (1 + 6 * e / L)
    elif e < L / 2.0:
        smax = 2 * Nt / (3 * B * (L / 2.0 - e))
    else:
        smax = float("inf")
    smax_kpa = smax * 1000.0
    devrilme = (Nt * L / 2.0) / Mt if Mt > 0 else float("inf")
    kayma = mu * Nt / abs(H) if H else float("inf")
    if e > L / 3.0:
        sorun.append(f"dışmerkezlik {e:.0f} mm, L/3 = {L / 3:.0f} mm sınırını aşıyor (taban yarıdan çok kalkar)")
    oran = dict(zemin=smax_kpa / zemin, devrilme=devrilme_gk / devrilme, kayma=kayma_gk / kayma,
                kalkma=e / (L / 3.0))
    kul = min(max(oran.values()), 99.0)
    gecti = kul <= 1.0
    ac = (f"Temel {B / 10:g}×{L / 10:g}×{D / 10:g} cm (ağırlık {G / 1000:.1f} kN): en büyük zemin gerilmesi "
          f"{'∞' if smax_kpa == float('inf') else f'{smax_kpa:.0f}'} / {zemin:g} kPa, devrilme güvenliği {devrilme:.2f}, kayma güvenliği "
          f"{'∞' if kayma == float('inf') else f'{kayma:.2f}'}. Kullanım {kul:.2f}.")
    if sorun:
        ac += " " + "; ".join(sorun) + "."
    s = dict(gecti=gecti, kullanim=round(kul, 3), aciklama=ac, oranlar={a: round(min(v, 99.0), 3) for a, v in oran.items()},
             zemin_gerilmesi=None if smax_kpa == float("inf") else round(smax_kpa, 1), devrilme=round(devrilme, 2), kayma=round(min(kayma, 999), 2),
             dismerkezlik=round(e, 1), agirlik=round(G), B=B, L=L, D=D)
    if gecti or not _secenekli:
        return s
    kw = dict(zemin=zemin, mu=mu, devrilme_gk=devrilme_gk, kayma_gk=kayma_gk, beton_birim=beton_birim)
    sec = []
    kare = temel_sec(N, M, H, D=D, **kw)
    if kare:
        B2, L2, D2 = kare
        r = temel(N, M, H, B2, L2, D2, _secenekli=False, **kw)
        sec.append(dict(etiket=f"Temel bloğunu {B2 / 10:g}x{L2 / 10:g}x{D2 / 10:g} cm yap", oneri=True,
                        aciklama=f"Yaklaşık {B2 * L2 * D2 * 1e-9:.2f} m³ beton; zemin gerilmesi {r['zemin_gerilmesi']:.0f} kPa, "
                                 f"devrilme güvenliği {r['devrilme']:.1f}.",
                        karar=f"temel {B2 / 10:g}x{L2 / 10:g}x{D2 / 10:g} cm"))
    derin = temel_sec(N, M, H, D=D + 400, **kw)
    if derin and (not kare or derin[0] < kare[0]):
        B2, L2, D2 = derin
        sec.append(dict(etiket=f"Daha derin blok: {B2 / 10:g}x{L2 / 10:g}x{D2 / 10:g} cm", oneri=False,
                        aciklama="Planda daha küçük, daha derin kazı; ağırlık devrilmeye karşı çalışır.",
                        karar=f"temel {B2 / 10:g}x{L2 / 10:g}x{D2 / 10:g} cm"))
    for L2 in range(_yuvarla_yukari(L, 100), 6001, 100):          # moment yönünde uzun blok
        r = temel(N, M, H, B, L2, D, _secenekli=False, **kw)
        if r["gecti"]:
            if not kare or B * L2 < kare[0] * kare[1]:
                sec.append(dict(etiket=f"Bloğu moment yönünde uzat: {B / 10:g}x{L2 / 10:g}x{D / 10:g} cm", oneri=False,
                                aciklama=f"Genişlik aynı, boy uzar; zemin gerilmesi {r['zemin_gerilmesi']:.0f} kPa.",
                                karar=f"temel {B / 10:g}x{L2 / 10:g}x{D / 10:g} cm (uzun kenar moment yönünde)"))
            break
    s["secenekler"] = _tek_oneri(sec)
    return s


def temel_sec(N, M=0.0, H=0.0, D=800, zemin=150.0, en_kucuk=600, en_buyuk=6000, **kw):
    """Verilen derinlikte denetimden geçen en küçük kare blok (10 cm adımla): (B, L, D) ya da None."""
    for a in range(en_kucuk, en_buyuk + 1, 100):
        if temel(N, M, H, a, a, D, zemin=zemin, _secenekli=False, **kw)["gecti"]:
            return a, a, D
    return None


# ================================================================ 5. deprem: eşdeğer deprem yükü (TBDY 2018)
# Tablo 2.1 / 2.2 [standart, TBDY 2018 metninden]: sütunlar SS = 0.25, 0.50, 0.75, 1.00, 1.25, 1.50; S1 = 0.1 … 0.6
_SS = [0.25, 0.50, 0.75, 1.00, 1.25, 1.50]
_S1 = [0.10, 0.20, 0.30, 0.40, 0.50, 0.60]
FS = {"ZA": [0.8] * 6, "ZB": [0.9] * 6, "ZC": [1.3, 1.3, 1.2, 1.2, 1.2, 1.2],
      "ZD": [1.6, 1.4, 1.2, 1.1, 1.0, 1.0], "ZE": [2.4, 1.7, 1.3, 1.1, 0.9, 0.8]}
F1 = {"ZA": [0.8] * 6, "ZB": [0.8] * 6, "ZC": [1.5, 1.5, 1.5, 1.5, 1.5, 1.4],
      "ZD": [2.4, 2.2, 2.0, 1.9, 1.8, 1.7], "ZE": [4.2, 3.3, 2.8, 2.4, 2.2, 2.0]}
BKS_I = {1: 1.5, 2: 1.2, 3: 1.0}                                 # Tablo 3.1 [standart]
# Tablo 4.1 çelik sistemler [standart, TBDY 2018 metninden]: (R, D, açıklama)
CELIK_SISTEM = {
    "C11": (8, 3.0, "süneklik düzeyi yüksek moment aktaran çelik çerçeve"),
    "C12": (8, 2.5, "süneklik düzeyi yüksek dışmerkez / burkulması önlenmiş çaprazlı çerçeve"),
    "C13": (5, 2.0, "süneklik düzeyi yüksek merkezi çaprazlı çerçeve"),
    "C14": (8, 3.0, "SDY moment çerçevesi + SDY dışmerkez çaprazlı çerçeve"),
    "C15": (6, 2.5, "SDY moment çerçevesi + SDY merkezi çaprazlı çerçeve"),
    "C16": (4, 2.0, "tek katlı, çatı bağlantıları mafsallı, ≤ 12 m, SDY konsol çelik kolonlar"),
    "C21": (6, 2.5, "SDS moment çerçevesi + SDY dışmerkez çaprazlı çerçeve"),
    "C22": (5, 2.0, "SDS moment çerçevesi + SDY merkezi çaprazlı çerçeve"),
    "C31": (4, 2.5, "süneklik düzeyi sınırlı moment aktaran çelik çerçeve"),
    "C32": (3, 2.0, "süneklik düzeyi sınırlı merkezi çaprazlı çerçeve"),
    "C33": (4, 2.0, "SDS moment çerçevesi + SDS merkezi çaprazlı çerçeve"),
}
# İl merkezi harita değerleri DD-2 (475 yıl), referans zemin: (SS, S1). [yaklaşık — DOĞRULANAMADI]
# Kaynak: AFAD verisine dayandığını söyleyen ikincil bir sitenin il tablosu (yapidan.com/deprem-haritasi, arama
# özetinden; sayfa sonradan açılamadı, sütun anlamı kesin değil). Gerçek proje için tdth.afad.gov.tr'den koordinatla
# SS ve S1 alınmalıdır. Çerkezköy için ayrı değer bulunamadı; Tekirdağ il değeri kullanılır (Çerkezköy faya il
# merkezinden uzak olduğundan bu değerin güvenli yanda kalması beklenir, doğrulanmadı).
DEPREM_IL = {
    "istanbul": (1.08, 0.28), "tekirdag": (1.08, 0.30), "cerkezkoy": (1.08, 0.30),
    "ankara": (0.40, 0.12), "izmir": (1.10, 0.30),
}


def _ara(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])


def _sade(ad):
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return ad.translate(tr).lower().replace(" ", "").replace("/", "")


def _il_bul(il):
    """'Tekirdağ/Çerkezköy' gibi adlarda önce tamamı, sonra en özel parçadan genele aranır."""
    adaylar = [il] + list(reversed(str(il).split("/")))
    return next((_sade(a) for a in adaylar if _sade(a) in DEPREM_IL), None)


def tasarim_spektral(SS, S1, zemin="ZC"):
    """TBDY 2018 Denk. 2.1: SDS = SS·FS, SD1 = S1·F1 (Tablo 2.1/2.2, doğrusal ara değer)."""
    if zemin not in FS:
        raise ValueError(f"zemin sınıfı {zemin}: ZF için sahaya özel analiz gerekir (TBDY 16.5)")
    return SS * _ara(SS, _SS, FS[zemin]), S1 * _ara(S1, _S1, F1[zemin])


def spektrum(T, SDS, SD1):
    """Yatay elastik tasarım spektrumu Sae(T) [g], TBDY 2018 Denk. 2.2–2.3, TL = 6 s."""
    TA, TB, TL = 0.2 * SD1 / SDS, SD1 / SDS, 6.0
    if T <= TA:
        return (0.4 + 0.6 * T / TA) * SDS
    if T <= TB:
        return SDS
    if T <= TL:
        return SD1 / T
    return SD1 * TL / (T * T)


def _dts(SDS, BKS):
    s = "1" if SDS >= 0.75 else "2" if SDS >= 0.50 else "3" if SDS >= 0.33 else "4"
    return s + ("a" if BKS == 1 else "")


def deprem_yuku(agirlik, yukseklik, sistem="C16", SDS=None, SD1=None, SS=None, S1=None, zemin="ZC", il=None,
                BKS=3, T=None, R=None, D=None, _secenekli=True):
    """Eşdeğer deprem yükü (TBDY 2018, 4.7): taban kesme kuvveti VtE = W·SaR(Tp) ≥ 0.04·W·I·SDS (Denk. 4.19).
    agirlik: deprem ağırlığı W = Σ(G + n·Q) N (n hareketli yük katılım katsayısı Tablo 4.3: depo/endüstri ~0.8,
    konut/büro 0.3 — çağıran hesaplar). yukseklik: HN mm. sistem: Tablo 4.1 kodu (C11…C33) ya da R, D doğrudan.
    Deprem parametresi önceliği: SDS/SD1 > SS/S1 + zemin sınıfı (Denk. 2.1) > il tablosu [yaklaşık, doğrulanmadı].
    Periyot verilmezse ampirik TpA = Ct·HN^(3/4) (Denk. 4.27; çelik çerçeve Ct = 0.08, C16 konsol kolonlu sistem
    'diğer' sayılıp Ct = 0.07 — kısa periyot güvenli yandadır). Ra(T) = R/I (T > TB), D + (R/I − D)·T/TB (T ≤ TB)
    (Denk. 4.1), SaR = Sae/Ra. Eşdeğer yük yönteminin uygulanma sınırları (Tablo 4.4), burulma ve düzensizlik
    denetimleri yapılmaz; tek katlı ya da az katlı düzenli yapılar içindir [yaklaşık].
    Dönen yatay_kuvvet tasarım (azaltılmış) deprem kuvvetidir: G + Q + E birleşiminde katsayısız kullanılır."""
    kaynak = "çağıran"
    uyari = ""
    if SDS is None or SD1 is None:
        if SS is not None and S1 is not None:
            SDS, SD1 = tasarim_spektral(SS, S1, zemin)
            kaynak = f"SS={SS:g}, S1={S1:g}, zemin {zemin}"
        elif il and _il_bul(il):
            SS, S1 = DEPREM_IL[_il_bul(il)]
            SDS, SD1 = tasarim_spektral(SS, S1, zemin)
            kaynak = f"il tablosu ({il}: SS={SS:g}, S1={S1:g}, zemin {zemin}) [yaklaşık]"
            uyari = (" UYARI: il değeri doğrulanmamış yaklaşık değerdir; proje yerinin SS ve S1 değerleri AFAD "
                     "Türkiye Deprem Tehlike Haritası'ndan (tdth.afad.gov.tr) alınmalıdır.")
        else:
            s = dict(gecti=False, kullanim=None, yatay_kuvvet=None,
                     aciklama=("Deprem hesabı için yerin deprem değeri gerekiyor: SDS ve SD1 (ya da SS, S1 ve zemin "
                               "sınıfı). AFAD Türkiye Deprem Tehlike Haritası'ndan (tdth.afad.gov.tr) koordinatla alınır."
                               + (f" '{il}' için tabloda değer yok." if il else "")))
            if _secenekli:
                r = deprem_yuku(agirlik, yukseklik, sistem, SDS=1.5 * 1.2, SD1=0.6 * 1.4, BKS=BKS, T=T, R=R, D=D,
                                _secenekli=False)
                s["secenekler"] = _tek_oneri([
                    dict(etiket="Yerin AFAD deprem değerlerini gir", oneri=True,
                         aciklama="Koordinattan SS ve S1 okunur; en doğru ve çoğu zaman en hafif yapı.",
                         karar="deprem: AFAD SS/S1 girilecek"),
                    dict(etiket="Yüksek deprem bölgesi kabulüyle hesapla", oneri=False,
                         aciklama=f"SS=1.5, S1=0.6, zemin ZC (SDS={r['SDS']:.2f}) kabulüyle yatay kuvvet "
                                  f"{r['yatay_kuvvet'] / 1000:.1f} kN (ağırlık × {r['katsayi']:.2f}); yer daha az "
                                  f"tehlikeliyse yapı gereğinden ağır olur, en ağır yerlerde (SS > 1.5) yetmeyebilir.",
                         karar=f"deprem: SDS={r['SDS']:.2f}, SD1={r['SD1']:.2f} kabul")])
            return s
    if R is None or D is None:
        R0, D0, _ = CELIK_SISTEM[sistem]
        R, D = R or R0, D or D0
    I = BKS_I[BKS]
    H_m = yukseklik / 1000.0
    Ct = 0.07 if sistem == "C16" else 0.08
    TpA = Ct * H_m ** 0.75
    Tp = min(T, 1.4 * TpA) if T else TpA                          # 4.7.3.2: hesaplanan periyot ≤ 1.4·TpA
    TB = SD1 / SDS
    Ra = R / I if Tp > TB else D + (R / I - D) * Tp / TB
    Sae = spektrum(Tp, SDS, SD1)
    SaR = Sae / Ra
    kat = max(SaR, 0.04 * I * SDS)
    V = kat * agirlik
    ac = (f"TBDY 2018 eşdeğer deprem yükü: SDS={SDS:.3f}, SD1={SD1:.3f} ({kaynak}), DTS={_dts(SDS, BKS)}, "
          f"sistem {sistem} (R={R:g}, D={D:g}), I={I:g}, T={Tp:.3f} s, Sae={Sae:.3f} g, Ra={Ra:.2f} → "
          f"taban kesmesi = ağırlık × {kat:.3f} = {V / 1000:.1f} kN.{uyari}")
    return dict(gecti=True, kullanim=None, aciklama=ac, yatay_kuvvet=round(V), katsayi=round(kat, 4),
                SDS=round(SDS, 3), SD1=round(SD1, 3), T=round(Tp, 3), TA=round(0.2 * TB, 3), TB=round(TB, 3),
                Sae=round(Sae, 4), Ra=round(Ra, 3), R=R, D=D, I=I, DTS=_dts(SDS, BKS), kaynak=kaynak,
                yaklasik=bool(uyari))
