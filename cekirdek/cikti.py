"""Çıktılar: STEP, GLB, malzeme listesi, maliyet, rapor."""
import csv
import json
from collections import OrderedDict

from build123d import Color, Compound, export_gltf, export_step


def montaj(parcalar, ad, sade=False):
    """Parçalardan montaj ağacı. sade=True: teknik resim görünüşleri için sade şekiller, bağlantı elemanları hariç."""
    cocuklar = []
    for p in parcalar:
        if sade and p.donanim:
            continue
        sekil = p.kaba() if sade else p.sekil
        sekil.label = p.ad
        sekil.color = Color(*p.renk)
        cocuklar.append(sekil)
    return Compound(children=cocuklar, label=ad)


def malzeme_listesi(parcalar, ekler):
    satir = OrderedDict()
    for p in parcalar:
        anahtar = (p.tur, p.tanim, round(p.boy or 0, 1))
        e = satir.setdefault(anahtar, dict(tur=p.tur, tanim=p.tanim, boy_mm=round(p.boy, 1) if p.boy else "",
                                           adet=0, birim_kg=round(p.agirlik(), 2), fiyat=p.fiyat))
        e["adet"] += 1
    return _numarala(list(satir.values()) + [dict(boy_mm="", **e) for e in ekler])


def _numarala(liste):
    for i, e in enumerate(liste, start=1):
        e["no"] = i
        e["toplam_kg"] = round(e["adet"] * e["birim_kg"], 2)
    return liste


def ongoru_listesi(kalemler, ekler):
    """Paketin modelsiz kalemlerinden malzeme listesi (malzeme_listesi ile aynı biçim)."""
    liste = [dict(tur=k["tur"], tanim=k["tanim"], boy_mm=round(k["boy"], 1) if k.get("boy") else "",
                  adet=k["adet"], birim_kg=round(k["kg"], 2), fiyat=k.get("fiyat"))
             for k in kalemler if k["adet"] > 0]
    return _numarala(liste + [dict(boy_mm="", **e) for e in ekler])


def toplam_kg(liste):
    return round(sum(e["toplam_kg"] for e in liste), 1)


def dokum(sonuc, paket, fiyat):
    """Kurulan modelden malzeme listesi ve maliyet."""
    istek, h, parcalar = sonuc["istek"], sonuc["hesap"], sonuc["parcalar"]
    ekler = paket.ek_kalemler(istek, sonuc["secim"], h) if hasattr(paket, "ek_kalemler") else []
    liste = malzeme_listesi(parcalar, ekler)
    if not hasattr(paket, "iscilik"):          # maliyet modeli olmayan aile: yalnız malzeme listesi
        return liste, None
    return liste, maliyet(liste, paket.iscilik(istek, sonuc["secim"], h, parcalar), fiyat)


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
    export_gltf(m, str(klasor / "model.glb"), binary=True, linear_deflection=0.4, angular_deflection=0.4)

    liste, mal = sonuc.get("dokum") or dokum(sonuc, paket, fiyat)

    # Parça dökümü: 3B inceleme görünümü her parçanın ne olduğunu ve neye bağlı olduğunu buradan okur
    komsu = sonuc.get("komsu", {})
    adet = {}
    for p in parcalar:
        adet[p.tanim] = adet.get(p.tanim, 0) + 1
    (klasor / "parcalar.json").write_text(json.dumps(
        [dict(ad=p.ad, tanim=p.tanim, tur=p.tur, kg=round(p.agirlik(), 3), boy=round(p.boy, 1) if p.boy else None,
              donanim=p.donanim, adet=adet[p.tanim], komsu=komsu.get(p.ad, []), grup=p.grup or "Diğer",
              yuzey=p.yuzey) for p in parcalar],
        ensure_ascii=False), encoding="utf-8")

    with open(klasor / "malzeme_listesi.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["No", "Tür", "Tanım", "Boy (mm)", "Adet", "Birim kg", "Toplam kg", "Birim TL (örnek)",
                    "Toplam TL (örnek)"])
        for e in liste:
            w.writerow([e["no"], e["tur"], e["tanim"], e["boy_mm"], e["adet"], e["birim_kg"], e["toplam_kg"],
                        e.get("birim_tl", ""), e.get("toplam_tl", "")])

    zarf = sonuc["zarf"]
    bilgi = paket.resim_bilgisi(istek, sonuc["secim"], h)
    aday, kart = sonuc.get("aday"), sonuc.get("kart")
    if aday:
        bilgi["ozellikler"].append(("Yük yedeği", paket.yedek_aciklamasi(istek, aday["yedek"], aday["sinirlayan"])))
    varsayimlar = list(getattr(paket, "VARSAYIMLAR", []))
    rapor = dict(
        ad=istek["ad"], paket=istek.get("paket") or paket.__name__.rsplit(".", 1)[-1], paket_adi=paket.AD,
        istek=istek, secim=paket.secim_ozeti(sonuc["secim"]),
        basarili=sonuc["basarili"], turlar=sonuc["turlar"], denetimler=sonuc["denetimler"],
        # Özet satırları paket verir ([etiket, değer]); arayüz aileye özgü kod yazmadan bunları gösterir
        ozet=[list(x) for x in (paket.rapor_ozeti(istek, sonuc["secim"], h) if hasattr(paket, "rapor_ozeti")
                                else bilgi["ozellikler"])],
        hesap={k: (round(v, 3) if isinstance(v, float) else v) for k, v in h.items()
               if isinstance(v, (int, float, str, bool)) or v is None},
        istasyonlar=[round(x, 1) for x in h.get("istasyon", [])],
        zarf_mm=dict(boy=round(zarf[3] - zarf[0]), en=round(zarf[4] - zarf[1]), yukseklik=round(zarf[5] - zarf[2])),
        toplam_kg=round(sum(e["toplam_kg"] for e in liste), 1), parca_sayisi=len(parcalar),
        ozellikler=bilgi["ozellikler"], varsayimlar=varsayimlar,
        malzeme_listesi=[{k: v for k, v in e.items() if k != "fiyat"} for e in liste], maliyet=mal,
    )
    if aday:
        # Taramayla gelen tasarım: hangi seçenek olduğu, yük yedeği ve taramanın özeti rapora girer
        rapor.update(tarama=sonuc["tarama"], aday_no=aday["no"], yedek=aday["yedek"], sinirlayan=aday["sinirlayan"],
                     secenek=dict(kod=kart["kod"], ad=kart["ad"], aciklama=kart["aciklama"]) if kart
                     else dict(kod="ozel", ad="Elle seçilen aday", aciklama="tarama haritasından seçildi"))

    # Teknik resim seti modelin kendisinden üretilir (cekirdek/teknik_resim.py): çok sayfalı A3 PDF (genel montaj,
    # parça listeli izometrik, kesit ve detay, imal parça resimleri), her sayfanın SVG'si, katmanlı ve ölçülü
    # görünüş DXF'i, lazer DXF'leri ve önizleme.png.
    cizim = teknik_resim.yaz(sonuc, paket, klasor, rapor, liste)
    lazer = cizim["lazer"]
    rapor["resim_sayfalari"] = cizim["sayfalar"]       # [{ad, dosya}]: sayfa 1 teknik_resim.svg, sonrakiler _2, _3...
    rapor["resim_suresi"] = cizim["sure"]
    kesim_listesi(parcalar, paket.kesim_notlari(istek, sonuc["secim"], h), klasor / "kesim_listesi.csv")
    if mal is not None:                       # maliyet modeli olmayan ailede teklif belgesi üretilmez
        teklif.yaz(rapor, bilgi["ozellikler"], varsayimlar, klasor / "onizleme.png", klasor / "teklif.pdf")

    rapor["dosyalar"] = [
        dict(ad="3B model (STEP)", dosya="model.step"),
        dict(ad=f"Teknik resim seti (PDF, A3, {len(cizim['sayfalar'])} sayfa)", dosya="teknik_resim.pdf"),
        dict(ad="Görünüşler (DXF, 1:1, katmanlı ve ölçülü)", dosya="gorunusler.dxf"),
        dict(ad="Teklif (PDF)", dosya="teklif.pdf"),
        dict(ad="Malzeme listesi (CSV)", dosya="malzeme_listesi.csv"),
        dict(ad="Profil kesim listesi (CSV)", dosya="kesim_listesi.csv"),
    ] + [dict(ad=f"Lazer kesim: {x['tanim']} × {x['adet']}", dosya=x["dosya"]) for x in lazer]
    if mal is None:
        rapor["dosyalar"] = [d for d in rapor["dosyalar"] if d["dosya"] != "teklif.pdf"]
    (klasor / "rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    return rapor
