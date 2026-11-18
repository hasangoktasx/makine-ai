"""Tasarım döngüsü: seç -> hesapla -> modelle -> bağımsız denetle -> düzelt -> tekrar.

Paket (ürün ailesi) ne üretirse üretsin, sonucu bu döngü dışarıdan sınar.
Bir denetim kalırsa paket seçimini değiştirir ve her şey baştan kurulur.
Hesap denetimi kaldıysa model kurulmadan düzeltilir; model ancak hesap geçince kurulur.
"""
import time

from .denetim import geometri_denetimi


def _metin(kalan):
    return [f"{d['ad']}: {d['deger']} (sınır {d['sinir']})" for d in kalan]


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
        girisim, askida, ist = geometri_denetimi(parcalar)
        den.append(dict(kod="girisim", ad="Parça çakışması (ortak hacim)", deger=len(girisim), sinir="= 0",
                        sonuc="GEÇTİ" if not girisim else "KALDI",
                        aciklama="; ".join(f"{g['a']} × {g['b']}" for g in girisim[:4])
                        + (f" … (+{len(girisim) - 4})" if len(girisim) > 4 else "")))
        den.append(dict(kod="askida", ad="Zemine bağlanmayan parça", deger=len(askida), sinir="= 0",
                        sonuc="GEÇTİ" if not askida else "KALDI", aciklama=", ".join(askida[:6])))
        den.append(dict(kod="zemin", ad="En alt kot (mm)", deger=round(ist["zarf"][2], 2), sinir="= 0",
                        sonuc="GEÇTİ" if abs(ist["zarf"][2]) < 0.01 else "KALDI", aciklama=""))
        if hasattr(paket, "olcu_denetimi"):
            den.extend(paket.olcu_denetimi(istek, h, parcalar))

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
