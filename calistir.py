"""Kullanım: .venv/Scripts/python calistir.py ornekler/konveyor-koli.json"""
import importlib
import json
import pathlib
import sys
import time

KOK = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

from cekirdek import cikti, motor  # noqa: E402


def main(yol):
    istek = json.loads(pathlib.Path(yol).read_text(encoding="utf-8"))
    paket = importlib.import_module(f"paketler.{istek['paket']}")
    fiyat = json.loads((KOK / "fiyatlar.json").read_text(encoding="utf-8"))
    print(f"İstek: {istek.get('cumle', istek['ad'])}")
    t0 = time.time()
    sonuc = motor.tasarla(paket, istek)
    t1 = time.time()
    rapor = cikti.yaz(sonuc, paket, KOK / "cikti" / istek["ad"], fiyat)
    print(f"\nSonuç: {'TÜM DENETİMLER GEÇTİ' if rapor['basarili'] else 'DENETİMDEN KALDI'}"
          f"  (tasarım {t1 - t0:.0f} sn, çıktı {time.time() - t1:.0f} sn)")
    print(f"Seçim: {rapor['secim']}")
    h = rapor["hesap"]
    print(f"Hat: {h['rulo_say']} rulo, adım {h['adim']:g} mm, hız {h['hiz']:.1f} m/dk, "
          f"kapasite {h['kapasite']:.0f} adet/saat")
    print(f"Tahrik: {h['kuvvet']:.0f} N çekme, gerekli {h['guc_gerek']:.3f} kW -> motor {h['motor_kw']} kW, "
          f"oran {h['oran']:g}")
    print(f"Zarf: {rapor['zarf_mm']}, {rapor['parca_sayisi']} parça, {rapor['toplam_kg']} kg")
    print("\nDenetimler:")
    for d in rapor["denetimler"]:
        print(f"  [{d['sonuc']}] {d['ad']}: {d['deger']} (sınır {d['sinir']}) {d['aciklama']}")
    m = rapor["maliyet"]
    print(f"\nMaliyet (ÖRNEK FİYATLARLA): malzeme {m['malzeme_tl']} + satın alma {m['satinalma_tl']} + "
          f"işçilik {m['iscilik_tl']} ({m['iscilik_saat']} saat) + boya {m['boya_tl']} "
          f"-> teklif {m['teklif_tl']} TL")
    if m["fiyati_olmayan"]:
        print("  Fiyatı olmayan kalemler:", m["fiyati_olmayan"])
    return 0 if rapor["basarili"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
