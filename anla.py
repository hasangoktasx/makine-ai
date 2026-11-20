"""Cümleden tasarıma.

Kullanım: .venv/bin/python anla.py "6 metre boyunda, 60 cm genişlikte ... konveyör"

Cümle önce kurallarla çözülür (kural_coz): sayı + birim + yanındaki sözcük. Bu anında olur ve
dil modeli gerektirmez. Kuralların yerleştiremediği bir ölçü kalırsa ya da hiçbir şey
bulunamazsa cümle dil modeline sorulur; ona ulaşılamazsa kuralların bulduğuyla devam edilir.

Her iki yol da yalnızca cümleyi sayılara çevirir. Hesap, model ve denetim motorda yapılır;
çıkan sayılar burada sınır kontrolünden geçer ve eksik bilgi uydurulmaz, kullanıcıya sorulur.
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

from cekirdek import cumle as C  # noqa: E402
from cekirdek import paket as P  # noqa: E402

KONVEYOR = "rulolu_konveyor"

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


# Konveyör alanları (soru, alt sınır, üst sınır, zorunlu). Kaynağı paketin kendi ALANLAR tablosudur; her ürün
# ailesi alanlarını kendi modülünde bildirir (cekirdek/paket.py). Bu ad eski çağıranlar için duruyor.
ALANLAR = {a: (t["ad"], t["alt"], t["ust"], t["zorunlu"]) for a, t in P.yukle(KONVEYOR).ALANLAR.items()}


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


# ---------------------------------------------------------------- kural tabanlı çözümleyici
_RAKAM2 = r"(\d{1,3}(?:\.\d{3})+(?!\d)|\d+(?:[.,]\d+)?)"   # "40x60" içindeki ikinci sayı: önünde harf var
_RAKAM = r"(?<![\w.,])" + _RAKAM2
_UZ = r"(mm|milimetre\w*|milim\w*|cm|santimetre\w*|santim\w*|metre\w*|mt|m)\b"
_KUT = r"(kg|kilogram\w*|kilo\w*|ton\w*|gram\w*|gr|g)\b"
_YUK = r"(?:yük|koli|kasa|palet|kutu|paket|sandık|çuval|ürün)\w*"
_SOZ = {"yarım": "0,5", "bir": "1", "iki": "2", "üç": "3", "dört": "4", "beş": "5", "altı": "6", "yedi": "7",
        "sekiz": "8", "dokuz": "9", "on": "10", "yirmi": "20", "otuz": "30", "kırk": "40", "elli": "50"}
# Ölçüden SONRA gelen sözcük ("6 metre boyunda") ve ölçüden ÖNCE gelen sözcük ("boyu 6 metre")
_SONRA = [("boy", r"boy(?:unda|lu)\b|uzun(?:luğunda|lukta)?\b"),
          ("genislik", r"geniş(?:liğinde|likte|likli)?\b|en(?:inde|li)\b"),
          ("yukseklik", r"yüksek(?:liğinde|likte|likli|te)?\b|kotunda\b")]
_ONCE = [("boy", r"boy(?:u|unu)?|uzunlu(?:k|ğu|ğunu)"),
         ("genislik", r"genişli(?:k|ği|ğini)|en(?:i|ini)"),
         ("yukseklik", r"yüksekli(?:k|ği|ğini)|kot(?:u|unu)?")]


def _sayi(s):
    """'6', '6,5', '6.5', '1.200' -> sayı. Üçlü gruplanmış nokta binlik ayracıdır."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        return float(s.replace(".", ""))
    return float(s.replace(",", "."))


def _uz_birim(b):
    if not b:
        return None
    return "mm" if b.startswith(("mm", "mili")) else "cm" if b.startswith(("cm", "santi")) else "m"


def kural_coz(cumle, genislik=None):
    """Cümleyi dil modeli olmadan çözer: (değerler, notlar, yerleştirilemeyen ifadeler).

    'genislik': cümlede genişlik yoksa "40x60" yük ölçüsünün yönünü belirlemek için bilinen konveyör genişliği.

    Bulunan her ifade metinden silinir, böylece bir sayı iki alana yazılmaz. Sonunda birimli
    bir ölçü artarsa cümle tam anlaşılmamış demektir; çağıran dil modeline başvurabilir."""
    m = " " + cumle.replace("İ", "i").replace("I", "ı").lower().replace("×", "x") + " "
    m = re.sub(r"\b(" + "|".join(_SOZ) + r")\b(?=\s+(?:buçuk\s+)?(?:metre|mt|santim|cm|mm|milim|kilo|kg|ton|gram))",
               lambda e: _SOZ[e.group(1)], m)
    m = re.sub(r"(\d+)\s+buçuk\b", r"\1,5", m)
    v = {a: None for a in ALANLAR}
    notlar = []

    def bul(desen):
        """İlk eşleşmeyi döndürür ve metinden siler."""
        nonlocal m
        e = re.search(desen, m)
        if e:
            m = m[:e.start()] + " " * (e.end() - e.start()) + m[e.end():]
        return e

    # Hız (m/dk) ve kapasite (adet/saat): içlerindeki "12 m", "600" başka alana gitmesin diye önce
    for desen, kat in ((_RAKAM + r"\s*(?:m|mt|metre)\s*/\s*(?:dk|dak|dakika|min)\b", 1),
                       (r"dakikada\s+" + _RAKAM + r"\s*(?:m|mt|metre)\b", 1),
                       (_RAKAM + r"\s*(?:m|mt|metre)\s*/\s*(?:sn|saniye|s)\b", 60),
                       (r"saniyede\s+" + _RAKAM + r"\s*(?:m|mt|metre)\b", 60),
                       (r"hız\w*\s*[:=]?\s*" + _RAKAM + r"(?!\s*" + _UZ + r")", 1)):
        e = bul(desen)
        if e:
            v["hiz_m_dk"] = round(_sayi(e.group(1)) * kat, 3)
            break
    for desen, kat in ((r"saatte\s+(?:en az\s+|yaklaşık\s+|ortalama\s+)?" + _RAKAM, 1),
                       (_RAKAM + r"\s*(?:adet|parça|" + _YUK + r")?\s*/\s*(?:saat|sa|h)\b", 1),
                       (r"saatlik\s+(?:kapasite\w*\s+)?" + _RAKAM, 1),
                       (r"kapasite\w*\s*[:=]?\s*(?:saatte\s+)?" + _RAKAM, 1),
                       (r"dakikada\s+" + _RAKAM + r"\s*(?:adet|parça|" + _YUK + ")", 60)):
        e = bul(desen)
        if e:
            v["kapasite_adet_saat"] = round(_sayi(e.group(1)) * kat, 3)
            break

    # Yük: ağırlık, "40x60" ölçüsü, "koli boyu 40 cm" gibi adıyla verilen ölçü
    e = bul(_RAKAM + r"\s*" + _KUT)
    if e:
        b = e.group(2)
        v["yuk_kutle_kg"] = round(_sayi(e.group(1)) * (1000.0 if b.startswith("ton") else 1.0 if b.startswith("k")
                                                       else 0.001), 3)
    ikili = bul(_RAKAM + r"\s*[x*]\s*" + _RAKAM2 + r"(?:\s*[x*]\s*" + _RAKAM2 + r")?(?:\s*" + _UZ + r")?")
    for alan, desen in (("yuk_boy_mm", r"boy\w*|uzunlu\w*"), ("yuk_en_mm", r"en\w*|genişli\w*")):
        e = bul(_YUK + r"\s+(?:" + desen + r")\s*[:=]?\s*" + _RAKAM + r"(?:\s*" + _UZ + r")?")
        if e:
            v[alan] = _mm(_sayi(e.group(1)), _uz_birim(e.group(2)))

    # Konveyör ölçüleri: önce "6 metre boyunda", sonra "boyu 6 metre" biçimi
    for alan, soz in _SONRA:
        e = bul(_RAKAM + r"\s*(?:" + _UZ + r")?\s+(?:olan\s+)?(?:" + soz + ")")
        if e:
            v[alan + "_mm"] = _mm(_sayi(e.group(1)), _uz_birim(e.group(2)))
    for alan, soz in _ONCE:
        if v[alan + "_mm"] is None:
            e = bul(r"\b(?:" + soz + r")\s*[:=]?\s+(?:(?:da|de|ise|artık)\s+)?" + _RAKAM + r"(?:\s*" + _UZ + r")?")
            if e:
                v[alan + "_mm"] = _mm(_sayi(e.group(1)), _uz_birim(e.group(2)))
    if v["boy_mm"] is None:          # "5 metrelik konveyör", "5 metre konveyör": adı konmamış uzunluk boydur
        e = bul(_RAKAM + r"\s*(metre\w*|mt|m)\b")
        if e:
            v["boy_mm"] = _mm(_sayi(e.group(1)), "m")

    if ikili:
        a, b = (_mm(_sayi(ikili.group(i)), _uz_birim(ikili.group(4))) for i in (1, 2))
        if ikili.group(3):
            notlar.append("Yük ölçüsü üç sayıyla verilmiş; ilk ikisi alındı, üçüncüsü (yükseklik) hesaba girmiyor.")
        gen = v["genislik_mm"] if v["genislik_mm"] is not None else genislik
        if gen is not None and (a == gen) != (b == gen):
            boy, en = (b, a) if a == gen else (a, b)
        elif gen is not None and (a <= gen) != (b <= gen):
            boy, en = (b, a) if a <= gen else (a, b)
        else:
            boy, en = a, b
            notlar.append(f"Yük ölçüsü {a:g}x{b:g} mm: hareket yönünde {a:g}, ende {b:g} kabul edildi. "
                          "Tersi ise formdan düzeltin.")
        v["yuk_boy_mm"], v["yuk_en_mm"] = boy, en

    artan = [e.group(0).strip() for e in re.finditer(_RAKAM + r"\s*(?:" + _UZ + "|" + _KUT + ")", m)]
    return v, notlar, artan


def _konveyor_coz(cumle, mevcut):
    """Konveyör cümlesi: kurallar, yerleşmeyen ölçü kalırsa dil modeli. (değerler, notlar, kaynak)"""
    v, notlar, artan = kural_coz(cumle, (mevcut or {}).get("genislik_mm"))
    bulunan = {a: x for a, x in v.items() if x is not None}
    if mevcut:
        v = {a: bulunan.get(a, mevcut.get(a)) for a in ALANLAR}
    kaynak = "kural"
    if artan or not bulunan:
        # Kurallar cümleyi tam yerleştiremedi: dil modeline sor, ulaşılamazsa kuralların bulduğuyla devam et
        try:
            ayar = json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))
            yanit = modele_sor(cumle, ayar, mevcut)
            v, notlar, kaynak = {a: yanit.get(a) for a in ALANLAR}, [], "model"
        except Exception as e:
            if not bulunan:
                raise RuntimeError("Cümleden hiçbir ölçü çıkaramadım ve dil modeline ulaşılamadı. Ölçüleri sayı ve "
                                   "birimle yazın (örnek: 6 metre boyunda, 60 cm genişlikte) ya da formu doldurun. "
                                   f"[{str(e)[:120]}]") from e
            notlar.append("Şu ifadeleri yerleştiremedim: " + ", ".join(artan)
                          + ". Dil modeline de ulaşılamadı; formdan denetleyin.")
    return v, notlar, kaynak


def coz(cumle, mevcut=None, paket=None):
    """Cümleyi (ya da mevcut tasarıma yapılacak değişikliği) bir ürün ailesine yönlendirir ve sayılara çevirir.

    dict(paket, degerler, eksik, hata, kaynak, notlar) döndürür; kaynak 'kural' ya da 'model'.
    Hiçbir aile tutmuyorsa paket None olur ve hata, hangi ailelerin olduğunu söyler."""
    aileler = P.hepsi()
    if paket is None:
        paket = KONVEYOR if mevcut else C.paket_bul(cumle, aileler)
    if paket is None:
        return dict(paket=None, degerler={}, eksik=[], kaynak="kural", notlar=[],
                    hata=["Bu cümlenin hangi makineyi istediğini çıkaramadım. Şu an tasarlayabildiklerim: "
                          + "; ".join(f"{m.AD} (örnek: “{m.ORNEK}”)" for _k, m in aileler)])
    mod = P.yukle(paket)
    if paket == KONVEYOR:
        v, notlar, kaynak = _konveyor_coz(cumle, mevcut)
    else:
        cozucu = getattr(mod, "cumle_coz", None)
        v, notlar, artan = cozucu(cumle, mevcut) if cozucu else C.alan_cikar(cumle, mod.ALANLAR)
        if mevcut:
            v = {a: (v[a] if v.get(a) is not None else mevcut.get(a)) for a in mod.ALANLAR}
        kaynak = "kural"
        if artan:
            notlar.append("Şu ifadeleri yerleştiremedim: " + ", ".join(artan) + ". Formdan denetleyin.")
    notlar = notlar + P.tamamla(mod, v)
    eksik, hata = P.dogrula(mod, v)
    return dict(paket=paket, degerler=v, eksik=eksik, hata=hata, kaynak=kaynak, notlar=notlar)


def dogrula(v, paket=KONVEYOR):
    """(eksikler, hatalar) döndürür. Sınır dışı değer kabul edilmez."""
    return P.dogrula(P.yukle(paket), v)


def anla(cumle, mevcut=None):
    """coz() ile aynı; eski çağıranlar için (değerler, eksik, hata) üçlüsü döndürür."""
    s = coz(cumle, mevcut)
    return s["degerler"], s["eksik"], s["hata"]


def istege_cevir(cumle, v, ad=None, paket=KONVEYOR):
    ad = ad or re.sub(r"[^a-z0-9]+", "-", cumle.lower().replace("ı", "i").replace("ö", "o").replace("ü", "u")
                .replace("ş", "s").replace("ç", "c").replace("ğ", "g"))[:40].strip("-") or "istek"
    return dict(ad=ad, cumle=cumle, paket=paket, **P.yukle(paket).istek_kur(v))


def main(cumle, yalniz_anla=False):
    s = coz(cumle)
    v, eksik, hata = s["degerler"], s["eksik"], s["hata"]
    if s["paket"] is None:
        print(hata[0])
        return 2
    mod = P.yukle(s["paket"])
    print(f"Ürün ailesi: {mod.AD}. Anlaşılan ({'kurallarla' if s['kaynak'] == 'kural' else 'dil modeliyle'}):")
    for alan, t in mod.ALANLAR.items():
        print(f"  {t['ad']}: {v.get(alan) if v.get(alan) is not None else '—'} {t.get('birim', '')}  [{alan}]")
    for n in s["notlar"]:
        print("  not:", n)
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
    istek = istege_cevir(cumle, v, paket=s["paket"])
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
