"""Tasarım uzayı taraması: bütün birleşimler yalnız hesapla denenir, model kurulmaz.

Paket olası her seçimi verir (secenek_uzayi). Her seçim hesaptan geçirilir; bütün
denetimleri geçenler modelsiz malzeme listesiyle maliyetlendirilir ve her biri için
yük yedeği bulunur. Sonuçtan seçenekler çıkarılır: ekonomik, hafif ve yük yedeği
kademeleri. 3B model yalnız seçilen aday için kurulur (motor.tasarla_taramali).

Yük yedeği: aynı makine (aynı motor dahil) birim yük kaç katına çıkana kadar bütün
hesap denetimlerini geçmeye devam ediyor. Sayı, hesabın kendisiyle bulunur.

Bir paketin tarama için sağladıkları: secenek_uzayi(istek), aday_anahtari(s, h),
secimi_sabitle(s, h), aday_ozeti(s, h), aday_kisa(s, h), yuk_olcekle(istek, kat), kalemler(istek, s, h),
islem_ongoru(istek, s, h) ve isteğe bağlı SINIR_ADI.
"""
import math
import time
from collections import Counter

from . import cikti

YEDEK_UST = 5.0        # yük yedeği bu katın üstünde aranmaz
# Yük yedeği kademeleri: her biri, o kata ulaşan en ucuz adaydır
KADEMELER = [
    ("dengeli", "Dengeli", 1.5, "birim yük yüzde 50 artsa da bütün denetimler geçer"),
    ("saglam", "Sağlam", 2.0, "birim yük 2 katına çıksa da bütün denetimler geçer"),
    ("agir", "Ağır hizmet", 3.0, "birim yük 3 katına çıksa da bütün denetimler geçer"),
]
_ALAN = ("no", "ozet", "kisa", "fiyat", "kg", "yedek", "sinirlayan", "pareto")


def _kalan(paket, istek, s):
    h = paket.hesapla(istek, s)
    return h, [d for d in h["denetimler"] if d["sonuc"] == "KALDI"]


def _sinir_adi(paket, d):
    return getattr(paket, "SINIR_ADI", {}).get(d["kod"], d["ad"])


def yuk_yedegi(paket, istek, s, ust=YEDEK_UST):
    """(kat, sınırlayan denetimin adı). Kat 'ust' değerine ulaşırsa sınırlayan None olur."""
    def kalan(kat):
        return _kalan(paket, paket.yuk_olcekle(istek, kat), s)[1]

    if not kalan(ust):
        return ust, None
    alt = 1.0
    for _ in range(11):                       # (ust - 1) / 2^11: binde iki duyarlık
        orta = (alt + ust) / 2.0
        if kalan(orta):
            ust = orta
        else:
            alt = orta
    return math.floor(alt * 100 + 1e-6) / 100.0, _sinir_adi(paket, kalan(ust)[0])


def pareto(adaylar):
    """Fiyatı düşük, yük yedeği yüksek olanlar: hiçbir aday ikisinde birden daha iyi değil."""
    on, en_iyi = [], -1.0
    for a in sorted(adaylar, key=lambda a: (a["fiyat"], -a["yedek"], a["kg"])):
        if a["yedek"] > en_iyi:
            on.append(a)
            en_iyi = a["yedek"]
    return on


def secenekler(adaylar):
    """Adaylardan adlandırılmış seçenekler, fiyat sırasıyla. Aynı adaya düşenler tek kartta birleşir."""
    acik = [a for a in adaylar if not a.get("elendi")]
    if not acik:
        return []
    on = pareto(acik)
    sira = [("ekonomik", "Ekonomik", "en düşük fiyat", on[0]),
            ("hafif", "Hafif", "en düşük ağırlık", min(acik, key=lambda a: (a["kg"], a["fiyat"])))]
    for kod, ad, hedef, aciklama in KADEMELER:
        a = next((a for a in on if a["yedek"] >= hedef), None)
        if a:
            sira.append((kod, ad, aciklama, a))
    if on[-1]["yedek"] < KADEMELER[1][2]:
        sira.append(("saglam", "Sağlam", "bu katalogla ulaşılabilen en yüksek yük yedeği", on[-1]))
    kartlar = {}
    for kod, ad, aciklama, a in sira:
        if a["no"] in kartlar:
            kartlar[a["no"]]["kodlar"].append(kod)
        else:
            kartlar[a["no"]] = dict(kod=kod, ad=ad, aciklama=aciklama, kodlar=[kod], no=a["no"])
    return sorted(kartlar.values(), key=lambda k: k["no"])


def _isaretle(tr):
    on = {a["no"] for a in pareto([a for a in tr["adaylar"] if not a.get("elendi")])}
    for a in tr["adaylar"]:
        a["pareto"] = a["no"] in on
    tr["secenekler"] = secenekler(tr["adaylar"])


def ele(tr, no):
    """Model denetiminden kalan adayı taramadan düşürür; seçenekler kalanlardan yeniden çıkarılır."""
    tr["adaylar"][no]["elendi"] = True
    _isaretle(tr)


def tara(paket, istek, fiyat):
    """Bütün seçimleri hesapla dener. Geçerli adayları fiyat sırasıyla döndürür."""
    t0 = time.perf_counter()
    elenme, gorulen, adaylar = Counter(), set(), []
    denenen, en_yakin = 0, None
    for s in paket.secenek_uzayi(istek):
        denenen += 1
        h, kalan = _kalan(paket, istek, s)
        if kalan:
            for d in kalan:
                elenme[_sinir_adi(paket, d)] += 1
            if en_yakin is None or len(kalan) < len(en_yakin):
                en_yakin = kalan
            continue
        anahtar = paket.aday_anahtari(s, h)
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        sabit = paket.secimi_sabitle(s, h)
        liste = cikti.ongoru_listesi(paket.kalemler(istek, sabit, h), paket.ek_kalemler(istek, sabit, h))
        mal = cikti.maliyet(liste, paket.islem_ongoru(istek, sabit, h), fiyat)
        adaylar.append(dict(secim=sabit, ozet=paket.aday_ozeti(sabit, h), kisa=paket.aday_kisa(sabit, h),
                            fiyat=mal["teklif_tl"], kg=cikti.toplam_kg(liste)))
    for a in adaylar:
        a["yedek"], a["sinirlayan"] = yuk_yedegi(paket, istek, a["secim"])
    adaylar.sort(key=lambda a: (a["fiyat"], a["kg"], -a["yedek"]))
    for i, a in enumerate(adaylar):
        a["no"] = i
    tr = dict(
        denenen=denenen, gecerli=len(adaylar), sure_ms=round((time.perf_counter() - t0) * 1000),
        elenme=[dict(ad=ad, adet=n) for ad, n in elenme.most_common()],
        en_yakin=[f"{d['ad']}: {d['deger']} (sınır {d['sinir']})" for d in (en_yakin or [])],
        adaylar=adaylar,
    )
    _isaretle(tr)
    return tr


def ozet(tr, secilen=None, hepsi=False):
    """Rapora ve arayüze giden özet. 'hepsi' değilse aday listesi yerine yalnız Pareto önü yazılır."""
    def aday(a):
        return {k: a[k] for k in _ALAN}

    acik = [a for a in tr["adaylar"] if not a.get("elendi")]
    return dict(
        denenen=tr["denenen"], gecerli=tr["gecerli"], sure_ms=tr["sure_ms"], elenme=tr["elenme"],
        en_yakin=tr["en_yakin"], yedek_ust=YEDEK_UST, secilen=secilen,
        secenekler=[dict(k, **aday(tr["adaylar"][k["no"]])) for k in tr["secenekler"]],
        adaylar=[aday(a) for a in (acik if hepsi else pareto(acik))],
    )
