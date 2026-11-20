"""Kaynaklı grup (atölye) resimlerindeki parça işaretlerinin testi: her ailenin örneği kurulur, kaynaklı grup sayfaları
çizilir ve görünüş üstündeki "P/1 HEA220" işaretleri denetlenir. Sunucu gerekmez; çıktı dosyası yazmaz.

  .venv/bin/python testler/montaj_resmi_test.py

Denetlenen: malzeme listesindeki her satırın görünüşte bir işareti var; kutular birbirine, görünüşlere değmiyor ve
çizim bandının içinde; kılavuzlar birbirini kesmiyor; çapa bir görünüşün içinde. Gözle bakmanın yerini tutmaz.
"""
import json
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

import anla  # noqa: E402
from cekirdek import montaj_resmi, motor  # noqa: E402
from cekirdek import paket as P  # noqa: E402
from cekirdek import teknik_resim as TR  # noqa: E402


def ortusur(a, b, pay=0.0):
    return a[0] < b[0] + b[2] + pay and b[0] < a[0] + a[2] + pay and a[1] < b[1] + b[3] + pay and b[1] < a[1] + a[3] + pay


def kesisir(p1, p2, p3, p4):
    def yon(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return yon(p3, p4, p1) * yon(p3, p4, p2) < 0 and yon(p1, p2, p3) * yon(p1, p2, p4) < 0


hata = 0
sayfa_sayisi = 0
for kod, m in P.hepsi():
    t = time.time()
    c = anla.coz(m.ORNEK)
    istek = anla.istege_cevir(m.ORNEK, c["degerler"], ad="test-" + kod, paket=kod)
    if hasattr(m, "secenek_uzayi"):
        fiyat = json.loads((KOK / "fiyatlar.json").read_text(encoding="utf-8"))
        _tr, sonuc = motor.tasarla_taramali(m, istek, fiyat, yaz=lambda *_: None)
    else:
        sonuc = motor.tasarla_dogrudan(m, istek, yaz=lambda *_: None)
    b = TR.Baglam(sonuc, m, None, None)
    sorun = []
    gruplar = montaj_resmi.gruplar(b)
    for no, e in enumerate(gruplar, start=1):
        sf = montaj_resmi._sayfa(b, e, no)
        sayfa_sayisi += 1
        bilgi = getattr(sf, "parca_isaretleri", None)
        if bilgi is None:
            sorun.append(f"{e['isaret']}: işaret konmadı (görünüş çizilemedi ya da hata)")
            continue
        konan = bilgi["konan"]
        if len(konan) != bilgi["istenen"]:
            sorun.append(f"{e['isaret']}: {bilgi['istenen']} satırdan {len(konan)} işaret")
        x0, y0, x1, y1 = bilgi["alan"]
        for i, k in enumerate(konan):
            bx, by, bw, bh = k["kutu"]
            if bx < x0 - 1e-6 or by < y0 - 1e-6 or bx + bw > x1 + 1e-6 or by + bh > y1 + 1e-6:
                sorun.append(f"{e['isaret']} {k['metin']}: kutu bandın dışında")
            if any(ortusur(k["kutu"], g, 0.5) for g in bilgi["gorunusler"]):
                sorun.append(f"{e['isaret']} {k['metin']}: kutu görünüşün üstünde")
            ax, ay = k["capa"]
            if not any(g[0] - 0.5 <= ax <= g[0] + g[2] + 0.5 and g[1] - 0.5 <= ay <= g[1] + g[3] + 0.5
                       for g in bilgi["gorunusler"]):
                sorun.append(f"{e['isaret']} {k['metin']}: çapa görünüşün dışında")
            for k2 in konan[i + 1:]:
                if ortusur(k["kutu"], k2["kutu"]):
                    sorun.append(f"{e['isaret']}: {k['metin']} ile {k2['metin']} üst üste")
                if kesisir(k["capa"], k["uc"], k2["capa"], k2["uc"]):
                    sorun.append(f"{e['isaret']}: {k['metin']} ile {k2['metin']} kılavuzları kesişiyor")
    hata += bool(sorun)
    print("✓" if not sorun else "✗", f"{m.AD:30s} {time.time() - t:5.1f} sn, {len(gruplar)} kaynaklı grup",
          "| " + " | ".join(sorun[:6]) if sorun else "")
if not sayfa_sayisi:
    hata += 1
    print("✗ hiçbir ailede kaynaklı grup çıkmadı; test bir şey denetlemedi")
print("\nTAMAM" if not hata else f"\nHATA: {hata}")
sys.exit(1 if hata else 0)
