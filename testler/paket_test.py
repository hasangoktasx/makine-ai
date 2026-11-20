"""Bütün ürün ailelerinin ortak testi: her ailenin örnek cümlesi yönlendirilir, alanlarına çevrilir, tasarlanır
ve kurulan model paketten bağımsız denetimden geçirilir. Sunucu gerekmez; çıktı dosyası yazmaz.

  .venv/bin/python testler/paket_test.py
"""
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

import anla  # noqa: E402
from cekirdek import motor, tarama  # noqa: E402
from cekirdek import paket as P  # noqa: E402

hata = 0
for kod, m in P.hepsi():
    t = time.time()
    c = anla.coz(m.ORNEK)
    sorun = []
    if c["paket"] != kod:
        sorun.append(f"örnek cümle {c['paket']} ailesine gitti")
    if c["eksik"] or c["hata"]:
        sorun.append(f"eksik {c['eksik']} hata {c['hata']}")
    tanit = P.tanit(kod, m)
    if not all({"ad", "birim", "alt", "ust", "zorunlu", "varsayilan"} <= set(a) for a in tanit["alanlar"].values()):
        sorun.append("alan tanıtımı eksik")
    sonuc = None
    if not sorun:
        istek = anla.istege_cevir(m.ORNEK, c["degerler"], ad="test-" + kod, paket=kod)
        if hasattr(m, "secenek_uzayi"):
            _tr, sonuc = motor.tasarla_taramali(m, istek, {} if not hasattr(m, "iscilik") else __import__("json").loads(
                (KOK / "fiyatlar.json").read_text(encoding="utf-8")), yaz=lambda *_: None)
        else:
            sonuc = motor.tasarla_dogrudan(m, istek, yaz=lambda *_: None)
        kalan = [d for d in sonuc["denetimler"] if d["sonuc"] == "KALDI"]
        if kalan:
            sorun.append("kalan: " + "; ".join(f"{d['ad']} {d['deger']}" for d in kalan))
        if not all(p.grup and p.yuzey for p in sonuc["parcalar"]):
            sorun.append("grubu ya da yüzeyi olmayan parça var")
        if not hasattr(m, "rapor_ozeti") or not m.rapor_ozeti(istek, sonuc["secim"], sonuc["hesap"]):
            sorun.append("rapor özeti yok")
    hata += bool(sorun)
    print("✓" if not sorun else "✗", f"{m.AD:30s} {time.time() - t:5.1f} sn",
          f"{len(sonuc['parcalar'])} parça, {len(sonuc['denetimler'])} denetim, "
          f"{len({p.grup for p in sonuc['parcalar']})} alt montaj" if sonuc else "", "| " + " | ".join(sorun) if sorun else "")
c = anla.coz("bana bir şey yap")
hata += c["paket"] is not None or not c["hata"]
print("✓" if c["paket"] is None and c["hata"] else "✗", "ailesi olmayan cümle: paket yok, açıklama var")
_ = tarama
print("\nTAMAM" if not hata else f"\nHATA: {hata}")
sys.exit(1 if hata else 0)
