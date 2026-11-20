"""Tasarım taramasının testi. Sunucu ve dil modeli gerekmez.

  .venv/bin/python testler/tarama_test.py            yalnız hesap (birkaç saniye)
  .venv/bin/python testler/tarama_test.py --model 8  ayrıca her istekten 8 adayı kurup denetler

Hesap bölümü: tarama sonuçlarının iç tutarlılığı (sıra, Pareto, seçenekler, yük yedeği).
Model bölümü: taramadan geçen adaylar model denetiminden de geçiyor mu ve taramanın modelsiz
ağırlık/fiyat öngörüsü kurulan modelle aynı mı. Adaylar uçlardan ve rastgele seçilir.
"""
import importlib
import json
import pathlib
import random
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

from cekirdek import motor, tarama  # noqa: E402

FIYAT = json.loads((KOK / "fiyatlar.json").read_text(encoding="utf-8"))


def istek(ad, boy, gen, yuk, m, lb, eb, kapasite=None, hiz=None):
    i = dict(ad=ad, cumle=ad, paket="rulolu_konveyor", boy=boy, genislik=gen, yukseklik=yuk,
             yuk=dict(kutle=m, boy=lb, en=eb))
    if kapasite:
        i["kapasite"] = kapasite
    if hiz:
        i["hiz"] = hiz
    return i


ISTEKLER = [
    istek("koli", 6000, 600, 800, 50, 400, 600, kapasite=600),
    istek("palet", 12000, 1000, 600, 800, 1200, 1000, kapasite=120),
    istek("kasa-kisa", 2000, 400, 500, 15, 300, 400, kapasite=1200),
    istek("alcak", 4000, 500, 300, 30, 400, 500, kapasite=400),
    istek("genis-yuksek", 8000, 1500, 1100, 300, 800, 1200, hiz=12),
    istek("uzun", 24000, 800, 750, 120, 600, 800, kapasite=900),
]
hata = []


def bekle(kosul, mesaj):
    if not kosul:
        hata.append(mesaj)
        print("   ✗", mesaj)


def hesap_testi(ist, paket):
    tr = tarama.tara(paket, ist, FIYAT)
    a = tr["adaylar"]
    print(f"{ist['ad']:13s} denenen {tr['denenen']}, geçerli {tr['gecerli']}, {tr['sure_ms']} ms | "
          + " | ".join(f"{k['ad']} {a[k['no']]['fiyat']} TL ×{a[k['no']]['yedek']:g}" for k in tr["secenekler"]))
    if not a:
        print("   aday yok; en yakın:", tr["en_yakin"])
        return tr
    bekle(all(a[i]["fiyat"] <= a[i + 1]["fiyat"] for i in range(len(a) - 1)), f"{ist['ad']}: adaylar fiyat sırasında değil")
    bekle(len({json.dumps(x["secim"], sort_keys=True) for x in a}) == len(a), f"{ist['ad']}: aynı seçim iki kez var")
    kartlar = tr["secenekler"]
    bekle(kartlar[0]["kod"] == "ekonomik" and kartlar[0]["no"] == 0, f"{ist['ad']}: ilk seçenek en ucuz aday değil")
    bekle(min(x["kg"] for x in a) == a[next(k["no"] for k in kartlar if "hafif" in k["kodlar"])]["kg"],
          f"{ist['ad']}: hafif seçenek en hafif aday değil")
    on = tarama.pareto(a)
    for x in a:   # Pareto önündeki hiçbir aday başka bir adayca geçilmemeli
        if x["pareto"]:
            bekle(not any(y["fiyat"] <= x["fiyat"] and y["yedek"] > x["yedek"] for y in a),
                  f"{ist['ad']}: aday {x['no']} Pareto önünde ama geçiliyor")
    for kod, _ad, hedef, _ac in tarama.KADEMELER:
        kart = next((k for k in kartlar if kod in k["kodlar"]), None)
        ulasan = [x for x in a if x["yedek"] >= hedef]
        if ulasan and not (kod == "saglam" and kart and a[kart["no"]]["yedek"] < hedef):
            bekle(kart is not None and a[kart["no"]]["fiyat"] == min(x["fiyat"] for x in ulasan),
                  f"{ist['ad']}: {kod} seçeneği ×{hedef} kademesinin en ucuzu değil")
    # Yük yedeği gerçekten hesabın söylediği yerde mi: az altında geçmeli, az üstünde kalmalı
    for x in random.Random(1).sample(on, min(4, len(on))) + [a[0], a[-1]]:
        def gecer(kat):
            h = paket.hesapla(paket.yuk_olcekle(ist, kat), x["secim"])
            return all(d["sonuc"] != "KALDI" for d in h["denetimler"])
        bekle(gecer(x["yedek"]), f"{ist['ad']}: aday {x['no']} kendi yük yedeğinde (×{x['yedek']}) kalıyor")
        if x["sinirlayan"]:
            bekle(not gecer(x["yedek"] + 0.02), f"{ist['ad']}: aday {x['no']} yük yedeğinin üstünde de geçiyor")
    return tr


def model_testi(ist, paket, tr, adet):
    a = tr["adaylar"]
    if not a:
        return
    rs = random.Random(7)
    uclar = [0, len(a) - 1, max(range(len(a)), key=lambda i: a[i]["kg"])] + [k["no"] for k in tr["secenekler"]]
    # büyük ayak ve büyük motor, hesabın kaçırabileceği çakışmaların en olası yeri
    buyuk = sorted(range(len(a)), key=lambda i: (-paket.K.KUTU[a[i]["secim"]["ayak"]]["a"], -a[i]["secim"]["motor_kw"]))
    secilen = list(dict.fromkeys(uclar + buyuk[:2] + rs.sample(range(len(a)), min(adet, len(a)))))[:adet]
    for no in secilen:
        t0 = time.time()
        _, s = motor.tasarla_taramali(paket, ist, FIYAT, no=no, hazir=tr, yaz=lambda *_: None)
        kotu = [d for d in s["denetimler"] if d["sonuc"] != "GEÇTİ"]
        print(f"   aday {no:4d} {'✓' if not kotu else '✗'} {time.time() - t0:4.1f} sn  {a[no]['ozet']}")
        for d in kotu:
            bekle(False, f"{ist['ad']} aday {no}: [{d['sonuc']}] {d['ad']}: {d['deger']} (sınır {d['sinir']}) {d['aciklama']}")


if __name__ == "__main__":
    adet = int(sys.argv[sys.argv.index("--model") + 1]) if "--model" in sys.argv else 0
    for ist in ISTEKLER:
        paket = importlib.import_module("paketler." + ist["paket"])
        tr = hesap_testi(ist, paket)
        if adet:
            model_testi(ist, paket, tr, adet)
    print(f"\n{'TAMAM' if not hata else 'HATA: ' + str(len(hata))}")
    for h in hata:
        print("  ✗", h)
    sys.exit(1 if hata else 0)
