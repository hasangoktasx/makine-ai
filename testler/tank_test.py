"""Isıtmalı karıştırıcılı tank ailesinin testi. Sunucu gerekmez.

  .venv/bin/python testler/tank_test.py            hesap: sekiz istek, seçim kuralları bütün denetimleri kapatıyor mu
  .venv/bin/python testler/tank_test.py --model    ayrıca üç isteği kurar, geometri denetiminden geçirir (1 dakika)

Cümle yönlendirmesi ve alan çıkarma da burada denenir.
"""
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

import anla  # noqa: E402
from cekirdek import motor  # noqa: E402
from paketler import karistirici_tank as T  # noqa: E402

hata = []


def bekle(kosul, mesaj):
    if not kosul:
        hata.append(mesaj)
        print("   ✗", mesaj)


def istek(ad, V, Tc, dk, bos, rho=1000, devir=None):
    i = dict(ad=ad, cumle=ad, paket="karistirici_tank", hacim=V, sicaklik=Tc, isinma=dk, yogunluk=rho, bosaltma=bos)
    if devir:
        i["devir"] = devir
    return i


ISTEKLER = [istek("100L", 100, 60, 60, 400), istek("200L", 200, 80, 90, 500), istek("500L", 500, 80, 120, 400),
            istek("500L-hizli", 500, 80, 60, 400), istek("750L", 750, 90, 120, 800), istek("1000L", 1000, 80, 180, 400),
            istek("2000L", 2000, 70, 240, 500, rho=1200), istek("5000L", 5000, 60, 480, 500, devir=60)]
for ist in ISTEKLER:
    s = T.sec(ist)
    h = T.hesapla(ist, s)
    kalan = [d for d in h["denetimler"] if d["sonuc"] == "KALDI"]
    print(f"{ist['ad']:11s} {T.secim_ozeti(s)} | {h['n_isi']}×{h['rezistans']['kw']:g} kW | {h['motor_kw']} kW "
          f"{h['reduktor']['ad']} {h['devir']:.0f} d/dk | {h['n_ayak']} ayak | dolu {h['m_dolu']:.0f} kg")
    bekle(not kalan, f"{ist['ad']}: kalan denetim " + "; ".join(f"{d['ad']} {d['deger']} ({d['sinir']})" for d in kalan))
    bekle(abs((h["v_brut"] - h["V"]) / h["V"]) < 0.5, f"{ist['ad']}: brüt hacim orantısız")

# Kapanmayan istek dürüstçe kalmalı: 5000 L'yi 30 dakikada ısıtmak bu katalogla olmaz
ist = istek("olmaz", 5000, 90, 30, 400)
h = T.hesapla(ist, T.sec(ist))
bekle(any(d["kod"] == "isitici_guc" and d["sonuc"] == "KALDI" for d in h["denetimler"]), "olmaz: ısıtma gücü kalmalıydı")

CUMLELER = [
    ("500 litre ısıtmalı karıştırıcılı tank, 80 dereceye 2 saatte ısıtacak, boşaltma yüksekliği 40 cm.",
     dict(hacim_l=500, sicaklik_c=80, isinma_dk=120, bosaltma_mm=400)),
    ("2 tonluk ceketli kazan lazım, 70 °C, 3 saatte ısınsın, yoğunluk 1200 kg/m3", dict(hacim_l=2000, sicaklik_c=70,
                                                                                    isinma_dk=180, yogunluk_kg_m3=1200)),
    ("1,5 m3 karıştırıcılı reaktör, karıştırıcı devri 90 d/dk, 60 derece", dict(hacim_l=1500, devir_d_dk=90, sicaklik_c=60)),
    ("750 lt benmari kazan 90 dakikada 85 dereceye çıkacak", dict(hacim_l=750, isinma_dk=90, sicaklik_c=85)),
]
for cumle, beklenen in CUMLELER:
    c = anla.coz(cumle)
    kotu = {a: (c["degerler"].get(a), x) for a, x in beklenen.items() if c["degerler"].get(a) != x}
    print("✓" if c["paket"] == "karistirici_tank" and not kotu else "✗", cumle[:80], "|", c["notlar"][:1])
    bekle(c["paket"] == "karistirici_tank", f"yönlendirme: {c['paket']}")
    bekle(not kotu, f"alanlar: {kotu}")
c = anla.coz("6 metre boyunda 60 cm genişlikte 80 cm yüksekte rulolu konveyör, 50 kiloluk 40x60 koliler")
bekle(c["paket"] == "rulolu_konveyor", f"konveyör cümlesi {c['paket']} ailesine gitti")

if "--model" in sys.argv:
    for ist in (ISTEKLER[0], ISTEKLER[2], ISTEKLER[6]):
        t = time.time()
        sonuc = motor.tasarla_dogrudan(T, ist, yaz=lambda *_: None)
        kalan = [d for d in sonuc["denetimler"] if d["sonuc"] == "KALDI"]
        print(f"   model {ist['ad']:6s} {'✓' if sonuc['basarili'] else '✗'} {time.time() - t:5.1f} sn  "
              f"{len(sonuc['parcalar'])} parça, {sum(p.agirlik() for p in sonuc['parcalar']):.0f} kg, "
              f"{len(sonuc['denetimler'])} denetim")
        bekle(sonuc["basarili"], f"{ist['ad']}: " + "; ".join(f"{d['ad']}: {d['deger']} {d['aciklama'][:120]}" for d in kalan))
        bekle(all(p.grup for p in sonuc["parcalar"]), f"{ist['ad']}: grubu olmayan parça var")

print("\nTAMAM" if not hata else f"\nHATA: {len(hata)}")
sys.exit(1 if hata else 0)
