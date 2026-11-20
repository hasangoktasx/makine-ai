"""Komut satırı.

  calistir.py ornekler/konveyor-koli.json                 tarar, seçenekleri yazar, ilkini (ekonomik) kurar
  calistir.py ornekler/konveyor-koli.json --secenek saglam   adı verilen seçeneği kurar
  calistir.py ornekler/konveyor-koli.json --secenek hepsi    bütün seçenekleri kurar
  calistir.py ornekler/konveyor-koli.json --aday 17          taramadaki 17 numaralı adayı kurar
  calistir.py ornekler/konveyor-koli.json --yalniz-tara      model kurmaz
  calistir.py ornekler/konveyor-koli.json --merdiven         eski yol: tek seçimden adım adım düzeltme

Çıktı: cikti/<ad>/<seçenek>/  (merdiven yolunda cikti/<ad>/)
"""
import argparse
import importlib
import json
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

from cekirdek import cikti, motor, tarama  # noqa: E402


def tl(n):
    return f"{n:,.0f}".replace(",", ".")


def tarama_yaz(tr):
    print(f"Tarama: {tr['denenen']} birleşim hesapla denendi, {tr['gecerli']} tanesi bütün denetimleri geçti "
          f"({tr['sure_ms']} ms)")
    if tr["elenme"]:
        print("  Elenme nedenleri: " + ", ".join(f"{e['ad']} ({e['adet']})" for e in tr["elenme"][:6]))
    if not tr["adaylar"]:
        print("  Bu istek mevcut katalogla kapanmıyor. Hedefe en yakın adayın kaldığı denetimler:")
        for k in tr["en_yakin"]:
            print("    ✗", k)
        return
    print("  Seçenekler:")
    for k in tr["secenekler"]:
        a = tr["adaylar"][k["no"]]
        ek = " + en hafif" if "hafif" in k["kodlar"][1:] else ""
        print(f"    {k['ad'] + ek:22s} {tl(a['fiyat']):>9} TL  {a['kg']:>7} kg  yük yedeği ×{a['yedek']:g}"
              + (f" ({a['sinirlayan']})" if a["sinirlayan"] else "") + f"  [{k['kod']}, aday {a['no']}]")
        print(f"        {a['ozet']}")


def rapor_yaz(rapor, t_tasarim, t_cikti):
    print(f"\nSonuç: {'TÜM DENETİMLER GEÇTİ' if rapor['basarili'] else 'DENETİMDEN KALDI'}"
          f"  (tasarım {t_tasarim:.0f} sn, çıktı {t_cikti:.0f} sn)")
    if rapor.get("secenek"):
        print(f"Seçenek: {rapor['secenek']['ad']} ({rapor['secenek']['aciklama']}), yük yedeği ×{rapor['yedek']:g}")
    print(f"Seçim: {rapor['secim']}")
    for etiket, deger in rapor.get("ozet", []):
        print(f"  {etiket}: {deger}")
    print(f"Zarf: {rapor['zarf_mm']}, {rapor['parca_sayisi']} parça, {rapor['toplam_kg']} kg")
    print("\nDenetimler:")
    for d in rapor["denetimler"]:
        print(f"  [{d['sonuc']}] {d['ad']}: {d['deger']} (sınır {d['sinir']}) {d['aciklama']}")
    m = rapor["maliyet"]
    if m:
        print(f"\nMaliyet (ÖRNEK FİYATLARLA): malzeme {m['malzeme_tl']} + satın alma {m['satinalma_tl']} + "
              f"işçilik {m['iscilik_tl']} ({m['iscilik_saat']} saat) + boya {m['boya_tl']} "
              f"-> teklif {m['teklif_tl']} TL")
        if m["fiyati_olmayan"]:
            print("  Fiyatı olmayan kalemler:", m["fiyati_olmayan"])


def main(yol, secenek=None, aday=None, merdiven=False, yalniz_tara=False):
    istek = json.loads(pathlib.Path(yol).read_text(encoding="utf-8"))
    paket = importlib.import_module(f"paketler.{istek['paket']}")
    fiyat = json.loads((KOK / "fiyatlar.json").read_text(encoding="utf-8"))
    print(f"İstek: {istek.get('cumle', istek['ad'])}")
    kok = KOK / "cikti" / istek["ad"]

    if merdiven and not hasattr(paket, "ilk_secim"):
        print("Bu pakette merdiven yolu yok.")
        return 2
    if merdiven or not hasattr(paket, "secenek_uzayi"):
        t0 = time.time()
        sonuc = motor.tasarla_dogrudan(paket, istek) if hasattr(paket, "sec") else motor.tasarla(paket, istek)
        t1 = time.time()
        rapor = cikti.yaz(sonuc, paket, kok, fiyat)
        rapor_yaz(rapor, t1 - t0, time.time() - t1)
        return 0 if rapor["basarili"] else 1

    tr = tarama.tara(paket, istek, fiyat)
    tarama_yaz(tr)
    if not tr["adaylar"]:
        return 1
    if yalniz_tara:
        return 0
    if aday is not None:
        isler = [(None, aday, f"aday-{aday}")]
    elif secenek == "hepsi":
        isler = [(k["kod"], None, k["kod"]) for k in tr["secenekler"]]
    else:
        kart = next((k for k in tr["secenekler"] if secenek in k["kodlar"]), None)
        if secenek and not kart:
            print(f"'{secenek}' adlı seçenek yok. Olanlar: " + ", ".join(k["kod"] for k in tr["secenekler"]))
            return 2
        kart = kart or tr["secenekler"][0]
        isler = [(kart["kod"], None, kart["kod"])]

    tamam = True
    for kod, no, klasor in isler:
        print(f"\n--- {klasor}")
        t0 = time.time()
        _, sonuc = motor.tasarla_taramali(paket, istek, fiyat, kod=kod, no=no, hazir=tr)
        t1 = time.time()
        rapor = cikti.yaz(sonuc, paket, kok / klasor, fiyat)
        rapor_yaz(rapor, t1 - t0, time.time() - t1)
        print(f"Klasör: cikti/{istek['ad']}/{klasor}/")
        tamam = tamam and rapor["basarili"]
    return 0 if tamam else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="İstek dosyasından tasarım.")
    p.add_argument("istek")
    p.add_argument("--secenek")
    p.add_argument("--aday", type=int)
    p.add_argument("--merdiven", action="store_true")
    p.add_argument("--yalniz-tara", action="store_true")
    a = p.parse_args()
    sys.exit(main(a.istek, a.secenek, a.aday, a.merdiven, a.yalniz_tara))
