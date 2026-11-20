"""Kural tabanlı cümle çözümleyicinin testi. Sunucu ve dil modeli gerekmez.

  .venv/bin/python testler/anla_test.py

Her satır: cümle, beklenen alanlar (yalnız yazılanlar denetlenir; None = boş kalmalı), mevcut değerler.
"""
import pathlib
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

import anla  # noqa: E402

MEVCUT = dict(boy_mm=6000, genislik_mm=600, yukseklik_mm=800, yuk_kutle_kg=50, yuk_boy_mm=400, yuk_en_mm=600,
              kapasite_adet_saat=600, hiz_m_dk=None)
TAM = [
    ("6 metre boyunda, 60 cm genişlikte, 80 cm yüksekte motorlu rulolu konveyör. 50 kiloluk 40x60 koliler "
     "taşınacak, saatte 600 koli.",
     dict(boy_mm=6000, genislik_mm=600, yukseklik_mm=800, yuk_kutle_kg=50, yuk_boy_mm=400, yuk_en_mm=600,
          kapasite_adet_saat=600, hiz_m_dk=None)),
    ("4 metrelik, 50 cm genişliğinde, 70 cm yükseklikte motorlu rulolu konveyör. 25 kiloluk 30x40 santim kasalar, "
     "saatte 900 kasa.",
     dict(boy_mm=4000, genislik_mm=500, yukseklik_mm=700, yuk_kutle_kg=25, yuk_boy_mm=300, yuk_en_mm=400,
          kapasite_adet_saat=900)),
    ("12 metre boyunda, 1000 mm genişliğinde, 600 mm yüksekliğinde tahrikli rulolu konveyör. 800 kiloluk 1200x1000 "
     "paletler taşınacak, saatte 120 palet.",
     dict(boy_mm=12000, genislik_mm=1000, yukseklik_mm=600, yuk_kutle_kg=800, yuk_boy_mm=1200, yuk_en_mm=1000,
          kapasite_adet_saat=120)),
    ("8 metrelik, 80 cm genişlikte, 75 cm yüksekte motorlu rulolu konveyör istiyorum. 120 kiloluk 80x60 santim "
     "kasalar gidecek, saatte 300 kasa.",
     dict(boy_mm=8000, genislik_mm=800, yukseklik_mm=750, yuk_kutle_kg=120, yuk_boy_mm=600, yuk_en_mm=800,
          kapasite_adet_saat=300)),
    ("Boyu 6,5 metre, genişliği 600 mm, yüksekliği 90 cm olan konveyör; 1,5 tonluk paletler 1.200x800 mm, "
     "hat hızı 12 m/dk",
     dict(boy_mm=6500, genislik_mm=600, yukseklik_mm=900, yuk_kutle_kg=1500, yuk_boy_mm=1200, yuk_en_mm=800,
          hiz_m_dk=12, kapasite_adet_saat=None)),
    ("5 metre rulolu konveyör lazım, 30 kiloluk koliler taşınacak",
     dict(boy_mm=5000, genislik_mm=None, yukseklik_mm=None, yuk_kutle_kg=30, yuk_boy_mm=None, yuk_en_mm=None)),
    ("ALTI METRE UZUNLUĞUNDA 70 SANTİM GENİŞLİĞİNDE 1 METRE YÜKSEKLİĞİNDE HAT, 20 KG KOLİ 50X40, DAKİKADA 15 KOLİ",
     dict(boy_mm=6000, genislik_mm=700, yukseklik_mm=1000, yuk_kutle_kg=20, yuk_boy_mm=500, yuk_en_mm=400,
          kapasite_adet_saat=900)),
    ("3 buçuk metre boyunda 45 cm genişlikte 60 cm yüksekte, koli boyu 35 cm, koli eni 40 cm, 12 kilo, 500 adet/saat",
     dict(boy_mm=3500, genislik_mm=450, yukseklik_mm=600, yuk_kutle_kg=12, yuk_boy_mm=350, yuk_en_mm=400,
          kapasite_adet_saat=500)),
]
DEGISIKLIK = [
    ("yüksekliği 100 cm yap, boyu 4 metre olsun", dict(yukseklik_mm=1000, boy_mm=4000)),
    ("yüksekliği 90 santim yap, boyu da 5 metreye çıkar", dict(yukseklik_mm=900, boy_mm=5000)),
    ("kapasite saatte 900 olsun", dict(kapasite_adet_saat=900)),
    ("genişliği 80 santim yap", dict(genislik_mm=800)),
    ("yükü 75 kilo yap", dict(yuk_kutle_kg=75)),
    ("koliler 50x70 olsun", dict(yuk_boy_mm=700, yuk_en_mm=500)),      # 700, 600 genişliğe ende sığmaz
    ("yüksekliği 90 yap", dict(yukseklik_mm=900)),
    ("hızı 15 m/dk yap", dict(hiz_m_dk=15)),
]
hata = 0
for cumle, beklenen in TAM:
    v, notlar, artan = anla.kural_coz(cumle)
    kotu = {a: (v[a], x) for a, x in beklenen.items() if v[a] != x}
    hata += bool(kotu or artan)
    print("✓" if not (kotu or artan) else "✗", cumle[:78])
    if kotu or artan:
        print("    bulunan/beklenen:", kotu, "| artan:", artan)
    for n in notlar:
        print("    not:", n)
for cumle, beklenen in DEGISIKLIK:
    s = anla.coz(cumle, MEVCUT)
    v = s["degerler"]
    kotu = {a: (v[a], x) for a, x in beklenen.items() if v[a] != x}
    dokunulan = {a: (MEVCUT[a], v[a]) for a in MEVCUT if a not in beklenen and v[a] != MEVCUT[a]}
    hata += bool(kotu or dokunulan or s["kaynak"] != "kural")
    print("✓" if not (kotu or dokunulan) else "✗", f"[değişiklik, {s['kaynak']}]", cumle)
    if kotu or dokunulan:
        print("    bulunan/beklenen:", kotu, "| istenmeden değişen:", dokunulan)
print("\nTAMAM" if not hata else f"\nHATA: {hata}")
sys.exit(1 if hata else 0)
