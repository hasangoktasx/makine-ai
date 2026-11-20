"""Paket kaydı: ürün aileleri (paketler/*.py) burada bulunur ve tanıtılır.

Bir paketin çekirdeğe söyledikleri:
  AD, ACIKLAMA, ORNEK   adı, tek cümlelik tanımı, bütün alanları dolduran örnek cümle
  ANAHTAR               cümleyi bu aileye yönlendiren sözcük kökleri (düzenli ifade)
  ALANLAR               {alan: dict(ad, birim, alt, ust, zorunlu, varsayilan, ...)}; formun ve sınır denetiminin kaynağı
  cumle_coz(cumle, mevcut)  -> (değerler, notlar, yerleştirilemeyenler); yoksa cekirdek.cumle.alan_cikar kullanılır
  tamamla(v)            -> notlar; verilmeyen isteğe bağlı alanları kabul edilen değerle doldurur (isteğe bağlı)
  istek_kur(v)          -> paketin hesapla/modelle işlevlerinin okuduğu istek sözlüğü
  hesapla, modelle, secim_ozeti, rapor_ozeti, resim_bilgisi
  Taramalı aile: secenek_uzayi ve tarama işlevleri (cekirdek/tarama.py). Taramasız aile: sec(istek).
"""
import importlib
import pathlib

_KLASOR = pathlib.Path(__file__).resolve().parent.parent / "paketler"
_SIRA = ["rulolu_konveyor", "karistirici_tank", "celik_masa"]


def kodlar():
    var = sorted(p.stem for p in _KLASOR.glob("*.py") if not p.stem.startswith("_"))
    return [k for k in _SIRA if k in var] + [k for k in var if k not in _SIRA]


def yukle(kod):
    if kod not in kodlar():
        raise KeyError(f"'{kod}' adlı ürün ailesi yok. Olanlar: " + ", ".join(kodlar()))
    return importlib.import_module(f"paketler.{kod}")


def hepsi():
    """[(kod, modül)] — yalnız kendini tanıtan (AD ve ALANLAR bildiren) paketler."""
    cikti = []
    for kod in kodlar():
        m = importlib.import_module(f"paketler.{kod}")
        if hasattr(m, "AD") and hasattr(m, "ALANLAR"):
            cikti.append((kod, m))
    return cikti


def alanlar(paket):
    """Paketin alanları, eksik anahtarlar doldurulmuş olarak."""
    return {a: dict(ad=t["ad"], birim=t.get("birim", ""), alt=t["alt"], ust=t["ust"],
                    zorunlu=bool(t.get("zorunlu", False)), varsayilan=t.get("varsayilan"))
            for a, t in paket.ALANLAR.items()}


def tanit(kod, paket):
    return dict(kod=kod, ad=paket.AD, aciklama=getattr(paket, "ACIKLAMA", ""), ornek=getattr(paket, "ORNEK", ""),
                secenekli=hasattr(paket, "secenek_uzayi"), alanlar=alanlar(paket))


def dogrula(paket, v):
    """(eksikler, hatalar). Sınır dışı değer kabul edilmez; zorunlu alan boşsa eksik sayılır."""
    eksik, hata = [], []
    for alan, t in paket.ALANLAR.items():
        x = v.get(alan)
        if x is None:
            if t.get("zorunlu"):
                eksik.append(t["ad"])
        elif not (t["alt"] <= x <= t["ust"]):
            hata.append(f"{t['ad']} = {x:g} {t.get('birim', '')} (beklenen aralık {t['alt']:g}–{t['ust']:g})".replace("  ", " "))
    if hasattr(paket, "ek_dogrula"):
        e2, h2 = paket.ek_dogrula(v)
        eksik += e2
        hata += h2
    return eksik, hata


def tamamla(paket, v):
    """Verilmeyen isteğe bağlı alanları paketin kabulüyle doldurur; yapılan kabulleri not olarak döndürür."""
    if hasattr(paket, "tamamla"):
        return paket.tamamla(v)
    notlar = []
    for alan, t in paket.ALANLAR.items():
        if v.get(alan) is None and t.get("varsayilan") is not None:
            v[alan] = t["varsayilan"]
            notlar.append(f"{t['ad']} verilmedi; {t['varsayilan']:g} {t.get('birim', '')} kabul edildi.".replace("  ", " "))
    return notlar
