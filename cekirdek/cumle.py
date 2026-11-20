"""Cümleden sayı çıkarmanın paketten bağımsız araçları: yönlendirme ve alan çıkarma.

Bir paket alanlarını bildirirken her alanın ölçü sınıfını ('sinif') ve yanında aranacak sözcükleri ('soz')
yazar; alan_cikar cümledeki "sayı + birim" ifadelerini bu alanlara dağıtır. Birim çevirisini kod yapar.
Dil modeli kullanılmaz.
"""
import re

RAKAM2 = r"(\d{1,3}(?:\.\d{3})+(?!\d)|\d+(?:[.,]\d+)?)"
RAKAM = r"(?<![\w.,])" + RAKAM2
SOZ = {"yarım": "0,5", "bir": "1", "iki": "2", "üç": "3", "dört": "4", "beş": "5", "altı": "6", "yedi": "7",
       "sekiz": "8", "dokuz": "9", "on": "10", "yirmi": "20", "otuz": "30", "kırk": "40", "elli": "50",
       "altmış": "60", "yetmiş": "70", "seksen": "80", "doksan": "90", "yüz": "100", "bin": "1000"}

# sınıf: [(birim deseni, alanın temel birimine çarpan)]. Temel birimler: L, °C, dk, kW, kg, mm, kg/m3, d/dk.
SINIF = {
    "yogunluk": [(r"kg\s*/\s*m\s*(?:3|³)", 1.0), (r"gr?\s*/\s*cm\s*(?:3|³)", 1000.0), (r"kg\s*/\s*(?:litre|lt|l)\b", 1000.0)],
    "devir": [(r"(?:d|dev|devir)\s*/\s*(?:dk|dak|dakika)\b", 1.0), (r"rpm\b", 1.0), (r"devir\w*", 1.0)],
    "hacim": [(r"(?:m\s*(?:3|³)|metreküp\w*)", 1000.0), (r"(?:litre\w*|lt|l)\b", 1.0), (r"ton\w*", 1000.0)],
    "sicaklik": [(r"(?:°\s*c\b|santigrat\w*|derece\w*|°)", 1.0)],
    "sure": [(r"saat\w*", 60.0), (r"(?:dakika\w*|dk|dak)\b", 1.0)],
    "guc": [(r"(?:kw|kilovat\w*)", 1.0), (r"(?:hp|beygir\w*)", 0.746)],
    "kutle": [(r"ton\w*", 1000.0), (r"(?:kg|kilogram\w*|kilo\w*)", 1.0), (r"(?:gram\w*|gr|g)\b", 0.001)],
    "uzunluk": [(r"(?:mm|milimetre\w*|milim\w*)", 1.0), (r"(?:cm|santimetre\w*|santim\w*)", 10.0),
                (r"(?:metre\w*|mt|m)\b", 1000.0)],
}
ONCELIK = ["yogunluk", "devir", "hacim", "sicaklik", "sure", "guc", "kutle", "uzunluk"]
_HER_BIRIM = "|".join(d for s in ONCELIK for d, _k in SINIF[s])


def sayi(s):
    """'6', '6,5', '6.5', '1.200' -> sayı. Üçlü gruplanmış nokta binlik ayracıdır."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s):
        return float(s.replace(".", ""))
    return float(s.replace(",", "."))


def duzle(cumle):
    """Küçük harfe çevirir, yazıyla verilen sayıları ("iki saatte", "seksen dereceye") rakama çevirir."""
    m = " " + cumle.replace("İ", "i").replace("I", "ı").lower().replace("×", "x") + " "
    m = re.sub(r"\b(" + "|".join(SOZ) + r")\b(?=\s+(?:buçuk\s+)?(?:" + _HER_BIRIM + "))", lambda e: SOZ[e.group(1)], m)
    return re.sub(r"(\d+)\s+buçuk\b", r"\1,5", m)


def paket_bul(cumle, paketler):
    """Cümleyi anahtar sözcüklerine göre bir ürün ailesine yönlendirir: en çok sözcüğü tutan aile.
    paketler: [(kod, modül)]. Hiçbiri tutmuyorsa None."""
    m = duzle(cumle)
    en_iyi, puan = None, 0
    for kod, p in paketler:
        n = sum(1 for k in getattr(p, "ANAHTAR", ()) if re.search(r"(?<!\w)(?:" + k + ")", m))
        if n > puan:
            en_iyi, puan = kod, n
    return en_iyi


def alan_cikar(cumle, alanlar):
    """Cümledeki "sayı + birim" ifadelerini alanlara dağıtır: (değerler, notlar, yerleştirilemeyenler).

    alanlar: {alan: dict(sinif=..., soz=düzenli ifade, ...)}. Aynı sınıfta birden çok alan varsa ifade,
    'soz' sözcüğü en yakın olan alana gider; sözcüğü tutmayan ifade sınıfın 'adsiz' işaretli alanına yazılır.
    Bulunan her ifade metinden silinir, böylece bir sayı iki alana yazılmaz."""
    m = duzle(cumle)
    v = {a: None for a in alanlar}

    def yakinlik(alan, bas, son):
        soz = alanlar[alan].get("soz")
        if not soz:
            return None
        once = [e for e in re.finditer(soz, m[max(0, bas - 40):bas])]
        sonra = re.search(soz, m[son:son + 32])
        uz = []
        if once:
            uz.append(len(m[max(0, bas - 40):bas]) - once[-1].end())
        if sonra:
            uz.append(sonra.start())
        return min(uz) if uz else None

    for sinif in ONCELIK:
        ilgili = [a for a, t in alanlar.items() if t.get("sinif") == sinif]
        if not ilgili:
            continue
        for birim, kat in SINIF[sinif]:
            konum = 0
            while True:
                e = re.compile(RAKAM + r"\s*(?:" + birim + ")").search(m, konum)
                if not e:
                    break
                konum = e.end()
                bos = [a for a in ilgili if v[a] is None]
                puanli = sorted((y, a) for a in bos for y in [yakinlik(a, e.start(), e.end())] if y is not None)
                if puanli:
                    alan = puanli[0][1]
                elif len(ilgili) == 1 and bos:
                    alan = bos[0]
                else:
                    alan = next((a for a in bos if alanlar[a].get("adsiz")), None)
                if alan is None:
                    continue
                v[alan] = round(sayi(e.group(1)) * kat * alanlar[alan].get("kat", 1.0), 4)
                m = m[:e.start()] + " " * (e.end() - e.start()) + m[e.end():]

    # Birimi yazılmamış ama adı konmuş değer: "devir 120", "sıcaklık: 80"
    for a, t in alanlar.items():
        if v[a] is None and t.get("soz"):
            e = re.search(r"(?:" + t["soz"] + r")\w*\s*[:=]?\s*" + RAKAM + r"(?!\s*(?:" + _HER_BIRIM + r"|[.,]?\d))", m)
            if e:
                v[a] = sayi(e.group(1))
                m = m[:e.start()] + " " * (e.end() - e.start()) + m[e.end():]

    artan = [e.group(0).strip() for e in re.finditer(RAKAM + r"\s*(?:" + _HER_BIRIM + ")", m)]
    return v, [], artan


def mm(sayi_, birim):
    """Uzunluğu mm'ye çevirir. Birim yazılmamışsa büyüklüğe göre: 10'dan küçük metre, 250'den küçük santim, gerisi mm."""
    if birim and birim.startswith(("mm", "mili")):
        return round(sayi_, 3)
    if birim and birim.startswith(("cm", "santi")):
        return round(sayi_ * 10.0, 3)
    if birim:
        return round(sayi_ * 1000.0, 3)
    return round(sayi_ * (1000.0 if sayi_ < 10 else 10.0 if sayi_ < 250 else 1.0), 3)


def carpimli_olcu(cumle):
    """"1200x800", "120 x 80 cm", "2x1 metre" biçimindeki ölçüyü bulur: (mm listesi, ifadesi silinmiş cümle) ya da (None, cümle)."""
    m = duzle(cumle)
    uz = SINIF["uzunluk"]
    birim = "|".join(d for d, _k in uz)
    e = re.search(RAKAM + r"\s*[x*]\s*" + RAKAM2 + r"(?:\s*[x*]\s*" + RAKAM2 + r")?(?:\s*(" + birim + r"))?", m)
    if not e:
        return None, cumle
    b = e.group(4)
    olculer = [mm(sayi(g), b) for g in e.groups()[:3] if g]
    return olculer, m[:e.start()] + " " + m[e.end():]
