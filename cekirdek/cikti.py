"""Çıktılar: STEP, GLB, malzeme listesi, maliyet, rapor."""
import csv
import json
from collections import OrderedDict

from build123d import Color, Compound, export_gltf, export_step


def montaj(parcalar, ad):
    cocuklar = []
    for p in parcalar:
        p.sekil.label = p.ad
        p.sekil.color = Color(*p.renk)
        cocuklar.append(p.sekil)
    return Compound(children=cocuklar, label=ad)


def malzeme_listesi(parcalar, ekler):
    satir = OrderedDict()
    for p in parcalar:
        anahtar = (p.tur, p.tanim, round(p.boy or 0, 1))
        e = satir.setdefault(anahtar, dict(tur=p.tur, tanim=p.tanim, boy_mm=round(p.boy, 1) if p.boy else "",
                                           adet=0, birim_kg=round(p.agirlik(), 2), fiyat=p.fiyat))
        e["adet"] += 1
    liste = list(satir.values()) + [dict(boy_mm="", **e) for e in ekler]
    for i, e in enumerate(liste, start=1):
        e["no"] = i
        e["toplam_kg"] = round(e["adet"] * e["birim_kg"], 2)
    return liste


def _kalem_fiyati(anahtar, fiyat):
    if not anahtar:
        return None
    if anahtar.startswith("muhafaza_m:"):
        return fiyat["kalem"]["muhafaza_m"] * float(anahtar.split(":")[1])
    return fiyat["kalem"].get(anahtar)


def maliyet(liste, islem, fiyat):
    """Malzeme + satın alma + işçilik + boya, üstüne genel gider ve kâr."""
    celik_kg = sum(e["toplam_kg"] for e in liste if e["tur"] in ("profil", "sac"))
    malzeme = sum(e["toplam_kg"] * (fiyat["celik_tl_kg"] if e["tur"] == "profil" else fiyat["sac_tl_kg"])
                  for e in liste if e["tur"] in ("profil", "sac"))
    satinalma, eksik = 0.0, []
    for e in liste:
        if e["tur"] != "satinalma":
            continue
        bf = _kalem_fiyati(e.get("fiyat"), fiyat)
        if bf is None:
            eksik.append(e["tanim"])
            continue
        # muhafaza anahtarı zaten toplam metreyi içerir
        e["birim_tl"] = round(bf, 2)
        e["toplam_tl"] = round(bf * e["adet"], 2)
        satinalma += e["toplam_tl"]
    dakika = sum(islem[k] * fiyat["sure_dk"].get(k, 0) for k in islem)
    iscilik = dakika / 60.0 * fiyat["saat_ucreti_tl"]
    boya = celik_kg * fiyat["boya_tl_kg"]
    ara = malzeme + satinalma + iscilik + boya
    genel = ara * fiyat["genel_gider"]
    kar = (ara + genel) * fiyat["kar"]
    return dict(celik_kg=round(celik_kg, 1), malzeme_tl=round(malzeme), satinalma_tl=round(satinalma),
                iscilik_saat=round(dakika / 60.0, 1), iscilik_tl=round(iscilik), boya_tl=round(boya),
                genel_gider_tl=round(genel), kar_tl=round(kar), teklif_tl=round(ara + genel + kar),
                fiyati_olmayan=eksik, islem=islem, ornek_fiyat=True)


def kesim_listesi(parcalar, notlar, yol):
    """Profil kesim listesi: aynı kesit ve boydaki parçalar tek satır."""
    satir = OrderedDict()
    for p in parcalar:
        if p.tur != "profil":
            continue
        e = satir.setdefault((p.tanim, round(p.boy or 0, 1)), dict(tanim=p.tanim, boy=round(p.boy or 0, 1), adet=0))
        e["adet"] += 1
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Profil", "Kesim boyu (mm)", "Adet", "Toplam (m)"])
        for e in satir.values():
            w.writerow([e["tanim"], e["boy"], e["adet"], round(e["boy"] * e["adet"] / 1000.0, 2)])
        w.writerow([])
        w.writerow(["Delik ve işleme notları"])
        for n in notlar:
            w.writerow([n])
    return list(satir.values())


def yaz(sonuc, paket, klasor, fiyat):
    from . import teklif, teknik_resim

    klasor.mkdir(parents=True, exist_ok=True)
    istek, h, parcalar = sonuc["istek"], sonuc["hesap"], sonuc["parcalar"]
    m = montaj(parcalar, istek["ad"])
    export_step(m, str(klasor / "model.step"))
    export_gltf(m, str(klasor / "model.glb"), binary=True, linear_deflection=0.2, angular_deflection=0.3)

    liste = malzeme_listesi(parcalar, paket.ek_kalemler(istek, sonuc["secim"], h))
    islem = paket.iscilik(istek, sonuc["secim"], h, parcalar)
    mal = maliyet(liste, islem, fiyat)

    with open(klasor / "malzeme_listesi.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["No", "Tür", "Tanım", "Boy (mm)", "Adet", "Birim kg", "Toplam kg", "Birim TL (örnek)",
                    "Toplam TL (örnek)"])
        for e in liste:
            w.writerow([e["no"], e["tur"], e["tanim"], e["boy_mm"], e["adet"], e["birim_kg"], e["toplam_kg"],
                        e.get("birim_tl", ""), e.get("toplam_tl", "")])

    zarf = sonuc["zarf"]
    bilgi = paket.resim_bilgisi(istek, sonuc["secim"], h)
    varsayimlar = list(getattr(paket, "VARSAYIMLAR", []))
    rapor = dict(
        ad=istek["ad"], paket=paket.AD, istek=istek, secim=paket.secim_ozeti(sonuc["secim"]),
        basarili=sonuc["basarili"], turlar=sonuc["turlar"], denetimler=sonuc["denetimler"],
        hesap={k: (round(v, 3) if isinstance(v, float) else v) for k, v in h.items()
               if k not in ("denetimler", "motor", "istasyon")},
        istasyonlar=[round(x, 1) for x in h["istasyon"]],
        zarf_mm=dict(boy=round(zarf[3] - zarf[0]), en=round(zarf[4] - zarf[1]), yukseklik=round(zarf[5] - zarf[2])),
        toplam_kg=round(sum(e["toplam_kg"] for e in liste), 1), parca_sayisi=len(parcalar),
        ozellikler=bilgi["ozellikler"], varsayimlar=varsayimlar,
        malzeme_listesi=[{k: v for k, v in e.items() if k != "fiyat"} for e in liste], maliyet=mal,
    )

    # Görünüşler bir kez üretilir; önizleme, teknik resim ve DXF aynı çizgileri kullanır
    gor = {a: teknik_resim.goruntule(m, a) for a in ("on", "ust", "yan", "izo")}
    teknik_resim.png(gor["izo"], klasor / "onizleme.png")
    sayfa = teknik_resim.genel_gorunus(sonuc, paket, gor, rapor)
    (klasor / "teknik_resim.svg").write_text(sayfa.svg(), encoding="utf-8")
    sayfa.pdf(klasor / "teknik_resim.pdf")
    teknik_resim.gorunus_dxf(gor, zarf, klasor / "gorunusler.dxf")
    lazer = teknik_resim.lazer_dxf(parcalar, klasor / "lazer")
    kesim_listesi(parcalar, paket.kesim_notlari(istek, sonuc["secim"], h), klasor / "kesim_listesi.csv")
    teklif.yaz(rapor, bilgi["ozellikler"], varsayimlar, klasor / "onizleme.png", klasor / "teklif.pdf")

    rapor["dosyalar"] = [
        dict(ad="3B model (STEP)", dosya="model.step"),
        dict(ad="Teknik resim (PDF, A3)", dosya="teknik_resim.pdf"),
        dict(ad="Görünüşler (DXF, 1:1)", dosya="gorunusler.dxf"),
        dict(ad="Teklif (PDF)", dosya="teklif.pdf"),
        dict(ad="Malzeme listesi (CSV)", dosya="malzeme_listesi.csv"),
        dict(ad="Profil kesim listesi (CSV)", dosya="kesim_listesi.csv"),
    ] + [dict(ad=f"Lazer kesim: {x['tanim']} × {x['adet']}", dosya=x["dosya"]) for x in lazer]
    (klasor / "rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    return rapor
