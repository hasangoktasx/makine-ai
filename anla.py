"""Cümleden tasarıma.

Kullanım: .venv/Scripts/python anla.py "6 metre boyunda, 60 cm genişlikte ... konveyör"

Dil modeli yalnızca cümleyi sayılara çevirir. Hesap, model ve denetim motorda
yapılır; modelin çıkardığı sayılar burada sınır kontrolünden geçer ve eksik
bilgi uydurulmaz, kullanıcıya sorulur.
"""
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

KOK = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.stdout.reconfigure(encoding="utf-8")

UZUNLUK = ["boy", "genislik", "yukseklik", "yuk_boy", "yuk_en"]
_SAYI = {"type": ["number", "null"]}
SEMA = {
    "type": "object",
    "properties": {
        **{k: _SAYI for k in UZUNLUK},
        **{k + "_birim": {"type": ["string", "null"], "enum": ["mm", "cm", "m", None]} for k in UZUNLUK},
        "yuk_kutle": _SAYI,
        "yuk_kutle_birim": {"type": ["string", "null"], "enum": ["g", "kg", "ton", None]},
        "kapasite_adet_saat": _SAYI,
        "hiz_m_dk": _SAYI,
    },
    "required": [*UZUNLUK, *[k + "_birim" for k in UZUNLUK], "yuk_kutle", "yuk_kutle_birim",
                 "kapasite_adet_saat", "hiz_m_dk"],
}

TALIMAT = """Sen bir makine mühendisinin asistanısın. Kullanıcının rulolu konveyör isteğinden sayıları çıkar.
Kurallar:
- BİRİM ÇEVİRME. Sayıyı cümlede yazdığı gibi ver, birimini ayrı alana yaz (mm, cm, m; kütle için g, kg, ton).
  Örnek: "80 cm" -> sayı 80, birim "cm".  "6 metre" -> sayı 6, birim "m".
  Cümlede birim hiç yazmıyorsa birim alanına null yaz.
- boy: konveyörün uzunluğu. genislik: konveyörün faydalı genişliği. yukseklik: taşıma yüksekliği.
- yuk_boy: yükün hareket yönündeki ölçüsü. yuk_en: yükün konveyör genişliği yönündeki ölçüsü.
  Yük "40x60" gibi verilmişse ve konveyör genişliği bunlardan birine eşitse, o ölçü yuk_en olur.
- yuk_kutle: tek bir yükün ağırlığı.
- kapasite_adet_saat: saatte taşınacak adet. hiz_m_dk: yalnızca kullanıcı hız verdiyse (m/dk).
- Cümlede AÇIKÇA yazmayan hiçbir değeri tahmin etme; onun yerine null yaz.
Yalnızca tek satırlık, boşluksuz JSON döndür."""

DEGISIKLIK = """Kullanıcının mevcut bir tasarımı var ve bir değişiklik istiyor.
MEVCUT DEĞERLER aşağıda verilecek. Yalnızca kullanıcının değiştirmek istediği alanları değiştir,
diğer bütün alanları ve birimlerini MEVCUT DEĞERLERDEKİ gibi AYNEN koru. Alanların tamamını döndür."""

_KATSAYI = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "g": 0.001, "kg": 1.0, "ton": 1000.0}


def _mm(sayi, birim):
    """Birim yazılmamışsa büyüklüğe göre karar verir: 10'dan küçük metre, 250'den küçük santim, gerisi mm."""
    if sayi is None:
        return None
    if birim not in ("mm", "cm", "m"):
        birim = "m" if sayi < 10 else "cm" if sayi < 250 else "mm"
    return round(sayi * _KATSAYI[birim], 3)


def duzlestir(ham):
    """Modelin (sayı, birim) çıktısını motorun beklediği mm/kg alanlarına çevirir."""
    v = {k + "_mm": _mm(ham.get(k), ham.get(k + "_birim")) for k in UZUNLUK}
    kutle = ham.get("yuk_kutle")
    v["yuk_kutle_kg"] = None if kutle is None else round(kutle * _KATSAYI.get(ham.get("yuk_kutle_birim") or "kg", 1.0), 3)
    v["kapasite_adet_saat"] = ham.get("kapasite_adet_saat")
    v["hiz_m_dk"] = ham.get("hiz_m_dk")
    return v


def hamlastir(v):
    """Mevcut mm/kg değerlerini modele gösterilecek (sayı, birim) biçimine çevirir."""
    ham = {}
    for k in UZUNLUK:
        ham[k] = v.get(k + "_mm")
        ham[k + "_birim"] = None if v.get(k + "_mm") is None else "mm"
    ham["yuk_kutle"] = v.get("yuk_kutle_kg")
    ham["yuk_kutle_birim"] = None if v.get("yuk_kutle_kg") is None else "kg"
    ham["kapasite_adet_saat"] = v.get("kapasite_adet_saat")
    ham["hiz_m_dk"] = v.get("hiz_m_dk")
    return ham


# alan: (soru, alt sınır, üst sınır, zorunlu)
ALANLAR = {
    "boy_mm": ("Konveyör boyu", 500, 30000, True),
    "genislik_mm": ("Faydalı genişlik", 200, 2000, True),
    "yukseklik_mm": ("Taşıma yüksekliği", 250, 2000, True),
    "yuk_kutle_kg": ("Bir yükün ağırlığı", 0.5, 3000, True),
    "yuk_boy_mm": ("Yükün hareket yönündeki boyu", 150, 3000, True),
    "yuk_en_mm": ("Yükün eni", 50, 2000, True),
    "kapasite_adet_saat": ("Saatlik kapasite", 1, 10000, False),
    "hiz_m_dk": ("Hat hızı", 1, 60, False),
}


def modele_sor(cumle, ayar, mevcut=None):
    sistem, kullanici = TALIMAT, cumle
    if mevcut:
        sistem = TALIMAT + "\n\n" + DEGISIKLIK
        kullanici = ("MEVCUT DEĞERLER: " + json.dumps(hamlastir(mevcut), ensure_ascii=False)
                     + "\nİSTENEN DEĞİŞİKLİK: " + cumle)
    govde = json.dumps({
        "model": ayar["model"], "stream": False, "think": False, "format": SEMA, "options": {"temperature": 0},
        "keep_alive": "10m",
        "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": kullanici}],
    }).encode("utf-8")
    if ayar["saglayici"] == "ollama-ssh":
        # Ollama sunucuda yalnızca yerel adresi dinler; istek ssh ile taşınır (parola sorulmaz, anahtar gerekir)
        komut = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", *ayar["ssh"],
                 f"curl -s -m 280 {ayar['adres']}/api/chat -d @-"]
        s = subprocess.run(komut, input=govde, capture_output=True, timeout=320)
        if s.returncode != 0 or not s.stdout:
            raise RuntimeError("Sunucudaki dil modeline ulaşılamadı: " + s.stderr.decode("utf-8", "replace")[-300:])
        yanit = json.loads(s.stdout)
    else:
        istek = urllib.request.Request(ayar["adres"] + "/api/chat", data=govde,
                                       headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(istek, timeout=300) as y:
            yanit = json.loads(y.read())
    if "message" not in yanit:
        raise RuntimeError(f"Dil modeli hata döndürdü: {yanit}")
    return duzlestir(json.loads(yanit["message"]["content"]))


def dogrula(v):
    """(eksikler, hatalar) döndürür. Sınır dışı değer kabul edilmez."""
    eksik, hata = [], []
    for alan, (ad, alt, ust, zorunlu) in ALANLAR.items():
        x = v.get(alan)
        if x is None:
            if zorunlu:
                eksik.append(ad)
        elif not (alt <= x <= ust):
            hata.append(f"{ad} = {x:g} (beklenen aralık {alt:g}–{ust:g})")
    if v.get("kapasite_adet_saat") is None and v.get("hiz_m_dk") is None:
        eksik.append("Saatlik kapasite ya da hat hızı")
    return eksik, hata


def anla(cumle, mevcut=None):
    """Cümleyi (ya da mevcut tasarıma yapılacak değişikliği) sayılara çevirir."""
    ayar = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))
    v = modele_sor(cumle, ayar, mevcut)
    v = {a: v.get(a) for a in ALANLAR}
    eksik, hata = dogrula(v)
    return v, eksik, hata


def istege_cevir(cumle, v, ad=None):
    ad = ad or re.sub(r"[^a-z0-9]+", "-", cumle.lower().replace("ı", "i").replace("ö", "o").replace("ü", "u")
                .replace("ş", "s").replace("ç", "c").replace("ğ", "g"))[:40].strip("-") or "istek"
    istek = dict(ad=ad, cumle=cumle, paket="rulolu_konveyor", boy=v["boy_mm"], genislik=v["genislik_mm"],
                 yukseklik=v["yukseklik_mm"],
                 yuk=dict(kutle=v["yuk_kutle_kg"], boy=v["yuk_boy_mm"], en=v["yuk_en_mm"]))
    if v.get("kapasite_adet_saat") is not None:
        istek["kapasite"] = v["kapasite_adet_saat"]
    if v.get("hiz_m_dk") is not None:
        istek["hiz"] = v["hiz_m_dk"]
    return istek


def main(cumle, yalniz_anla=False):
    ayar = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))
    v = modele_sor(cumle, ayar)
    print("Anlaşılan:")
    for alan, (ad, *_r) in ALANLAR.items():
        print(f"  {ad}: {v.get(alan) if v.get(alan) is not None else '—'}  [{alan}]")
    eksik, hata = dogrula(v)
    if hata:
        print("\nMakul olmayan değer, tasarım başlatılmadı:")
        for h in hata:
            print("  ✗", h)
    if eksik:
        print("\nEksik bilgi, lütfen belirtin:")
        for e in eksik:
            print("  ?", e)
    if eksik or hata:
        return 2
    istek = istege_cevir(cumle, v)
    yol = KOK / "ornekler" / f"{istek['ad']}.json"
    yol.write_text(json.dumps(istek, ensure_ascii=False, indent=2), encoding="utf-8")
    if yalniz_anla:
        return 0
    print()
    import calistir
    return calistir.main(str(yol))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--yalniz-anla"]
    sys.exit(main(" ".join(args), "--yalniz-anla" in sys.argv))
