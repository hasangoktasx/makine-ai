"""Tasarım akışı.

Asıl yol (tasarla_taramali): bütün seçimler hesapla taranır, seçenekler çıkarılır, yalnız
seçilen aday kurulur ve paketten bağımsız denetlenir. Kurulan model taramanın öngördüğü
ağırlık ve fiyatla karşılaştırılır. Geometri denetiminden kalan aday elenir, sıradaki denenir.

Eski yol (tasarla): tek seçimden başlayıp kalan denetime göre adım adım düzelten merdiven.
Taraması olmayan paketler için ve karşılaştırma amacıyla duruyor.
"""
import time

from . import cikti, tarama
from .denetim import geometri_denetimi


def _metin(kalan):
    return [f"{d['ad']}: {d['deger']} (sınır {d['sinir']})" for d in kalan]


def _model_denetimi(paket, istek, h, parcalar):
    """Kurulan modelin paketten bağımsız denetimi: (denetimler, çakışmalar, istatistik)."""
    girisim, askida, ist = geometri_denetimi(parcalar)
    den = [
        dict(kod="girisim", ad="Parça çakışması (ortak hacim)", deger=len(girisim), sinir="= 0",
             sonuc="GEÇTİ" if not girisim else "KALDI",
             aciklama="; ".join(f"{g['a']} × {g['b']}" for g in girisim[:4])
             + (f" … (+{len(girisim) - 4})" if len(girisim) > 4 else "")),
        dict(kod="askida", ad="Zemine bağlanmayan parça", deger=len(askida), sinir="= 0",
             sonuc="GEÇTİ" if not askida else "KALDI", aciklama=", ".join(askida[:6])),
        dict(kod="zemin", ad="En alt kot (mm)", deger=round(ist["zarf"][2], 2), sinir="= 0",
             sonuc="GEÇTİ" if abs(ist["zarf"][2]) < 0.5 else "KALDI", aciklama="± 0,5 mm (eğimli kesimlerde yuvarlama payı)"),
    ]
    if hasattr(paket, "olcu_denetimi"):
        den.extend(paket.olcu_denetimi(istek, h, parcalar))
    return den, girisim, ist


def kur(paket, istek, s, tur=1, yaz=print):
    """Verilen seçimi olduğu gibi kurar ve denetler; seçimi değiştirmez."""
    t0 = time.time()
    h = paket.hesapla(istek, s)
    den = list(h["denetimler"])
    parcalar = paket.modelle(istek, s, h)
    ek, girisim, ist = _model_denetimi(paket, istek, h, parcalar)
    den.extend(ek)
    kalan = [d for d in den if d["sonuc"] == "KALDI"]
    kayit = dict(tur=tur, asama="model", secim=paket.secim_ozeti(s), kalan=_metin(kalan),
                 sure_sn=round(time.time() - t0, 1), duzeltme=None, parca=ist["parca"],
                 hacim_testi=ist["hacim_testi"], mesafe_testi=ist["mesafe_testi"])
    yaz(f"  Model {tur}: {kayit['secim']} | {ist['parca']} parça, {ist['hacim_testi']} çakışma testi, "
        f"{kayit['sure_sn']} sn | kalan: {len(kalan)}")
    for k in kayit["kalan"]:
        yaz(f"      ✗ {k}")
    return dict(istek=istek, secim=dict(s), hesap=h, parcalar=parcalar, denetimler=den, turlar=[kayit],
                zarf=ist["zarf"], basarili=not kalan, komsu=ist["komsu"])


def _ongoru_denetimi(sonuc, aday, paket, fiyat):
    """Taramanın modelsiz öngörüsü, kurulan modelden çıkan dökümle aynı mı?

    Uyuşmazlık tasarımı geçersiz kılmaz (model denetimden geçti); taramanın maliyet modelinin
    paketin geometrisinden ayrıştığını gösterir, bu yüzden UYARI olarak yazılır."""
    liste, mal = cikti.dokum(sonuc, paket, fiyat)
    kg = cikti.toplam_kg(liste)
    sonuc["dokum"] = (liste, mal)
    kg_ok = abs(kg - aday["kg"]) <= 0.5
    tl_ok = abs(mal["teklif_tl"] - aday["fiyat"]) <= max(1.0, 0.001 * aday["fiyat"])
    sonuc["denetimler"] += [
        dict(kod="ongoru_agirlik", ad="Modelden çıkan ağırlık, tarama öngörüsüyle aynı (kg)", deger=kg,
             sinir=f"= {aday['kg']:g} ± 0.5", sonuc="GEÇTİ" if kg_ok else "UYARI",
             aciklama="Tarama adayları model kurmadan tartar; kurulan model bunu doğrular"),
        dict(kod="ongoru_fiyat", ad="Modelden çıkan fiyat, tarama öngörüsüyle aynı (TL)", deger=mal["teklif_tl"],
             sinir=f"= {aday['fiyat']:g} ± %0.1", sonuc="GEÇTİ" if tl_ok else "UYARI", aciklama=""),
    ]


def tasarla_taramali(paket, istek, fiyat, kod=None, no=None, yaz=print, azami_deneme=4, hazir=None):
    """Tarar ve bir adayı kurar: 'no' verilmişse o adayı, yoksa 'kod' seçeneğini (yoksa ilk seçeneği).

    (tarama, sonuç) döndürür; geçerli aday yoksa sonuç None olur. 'hazir' önceden yapılmış taramadır."""
    tr = hazir or tarama.tara(paket, istek, fiyat)
    if not hazir:
        yaz(f"  Tarama: {tr['denenen']} birleşim hesapla denendi, {tr['gecerli']} tanesi bütün denetimleri geçti "
            f"({tr['sure_ms']} ms)")
    if not tr["adaylar"]:
        return tr, None
    turlar, sonuc = [], None
    for deneme in range(1, azami_deneme + 1):
        kart = None
        if no is not None:
            aday = tr["adaylar"][no]
        else:
            kart = next((k for k in tr["secenekler"] if kod in k["kodlar"]), tr["secenekler"][0])
            aday = tr["adaylar"][kart["no"]]
        sonuc = kur(paket, istek, aday["secim"], tur=deneme, yaz=yaz)
        _ongoru_denetimi(sonuc, aday, paket, fiyat)
        turlar += sonuc["turlar"]
        sonuc.update(turlar=turlar, aday=aday, kart=kart)
        if sonuc["basarili"] or no is not None or deneme == azami_deneme:
            break
        # Hesabın görmediği bir çakışma: aday elenir, aynı seçenek için sıradaki aday kurulur
        tarama.ele(tr, aday["no"])
        turlar[-1]["duzeltme"] = "Aday model denetiminden kaldı ve elendi; aynı seçenek için sıradaki aday kuruluyor"
        yaz(f"      → {turlar[-1]['duzeltme']}")
        if not tr["secenekler"]:
            break
    sonuc["tarama"] = tarama.ozet(tr, secilen=sonuc["aday"]["no"])
    return tr, sonuc


def tasarla_dogrudan(paket, istek, yaz=print):
    """Taraması olmayan aile: paket seçimini kendi kurallarıyla yapar (sec), sonra hesap, model ve denetim.

    Seçim kuralları katalogda en küçük uygun boyu arar; hiçbir boy yetmiyorsa kalan denetimler rapora yazılır."""
    s = paket.sec(istek)
    return kur(paket, istek, s, yaz=yaz)


def tasarla(paket, istek, azami_tur=14, yaz=print):
    s = paket.ilk_secim(istek)
    turlar = []
    sonuc = None
    for tur in range(1, azami_tur + 1):
        t0 = time.time()
        h = paket.hesapla(istek, s)
        den = list(h["denetimler"])
        hesap_kalan = [d for d in den if d["sonuc"] == "KALDI"]

        if hesap_kalan and tur < azami_tur:
            onceki = paket.secim_ozeti(s)
            degisiklik = paket.duzelt(s, hesap_kalan, [])
            if degisiklik:
                turlar.append(dict(tur=tur, asama="hesap", secim=onceki, kalan=_metin(hesap_kalan),
                                   sure_sn=round(time.time() - t0, 1), duzeltme=degisiklik, parca=0,
                                   hacim_testi=0, mesafe_testi=0))
                yaz(f"  Tur {tur} (hesap): kalan {len(hesap_kalan)}")
                for k in turlar[-1]["kalan"]:
                    yaz(f"      ✗ {k}")
                yaz(f"      → {degisiklik}")
                continue

        parcalar = paket.modelle(istek, s, h)
        ek, girisim, ist = _model_denetimi(paket, istek, h, parcalar)
        den.extend(ek)

        kalan = [d for d in den if d["sonuc"] == "KALDI"]
        kayit = dict(tur=tur, asama="model", secim=paket.secim_ozeti(s), kalan=_metin(kalan),
                     sure_sn=round(time.time() - t0, 1), duzeltme=None, parca=ist["parca"],
                     hacim_testi=ist["hacim_testi"], mesafe_testi=ist["mesafe_testi"])
        turlar.append(kayit)
        sonuc = dict(istek=istek, secim=dict(s), hesap=h, parcalar=parcalar, denetimler=den, turlar=turlar,
                     zarf=ist["zarf"], basarili=not kalan)
        yaz(f"  Tur {tur} (model): {kayit['secim']} | {ist['parca']} parça, {ist['hacim_testi']} çakışma testi, "
            f"{kayit['sure_sn']} sn | kalan: {len(kalan)}")
        for k in kayit["kalan"]:
            yaz(f"      ✗ {k}")
        if not kalan:
            break
        degisiklik = paket.duzelt(s, kalan, girisim)
        kayit["duzeltme"] = degisiklik
        if not degisiklik:
            yaz("      Düzeltme kuralı bulunamadı; tasarım bu istekle kapanmıyor.")
            break
        yaz(f"      → {degisiklik}")
    return sonuc
