"""Geometri denetimi: üretilen montajı, onu üreten koddan bağımsız olarak sınar.

- girişim: iki katının ortak hacmi var mı (parçalar birbirinin içine girmiş mi)
- askıda parça: zemine temas zinciriyle bağlanmayan parça var mı

Denetim her parçanın sade şekline bakar (Parca.kaba): dişli dişleri, bakla konturu gibi ayrıntı aynı zarfı
dolduran temiz katıyla temsil edilir. Bağlantı elemanları (cıvata, pul, dübel; Parca.donanim) deliklerine
göre yerleştirildiği için ortak hacim testine girmez; yalnız kutusu değen parçalara bağlı sayılır.
"""


def _kutu(s):
    b = s.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)


def _ortusur(a, b, pay):
    return all(a[i] - pay < b[i + 3] and b[i] - pay < a[i + 3] for i in range(3))


def _hacim(x):
    if x is None:
        return 0.0
    if isinstance(x, (list, tuple)):
        return sum(_hacim(i) for i in x)
    try:
        return float(x.volume)
    except Exception:
        return 0.0


def _uzaklik(a, b):
    f = getattr(a, "distance_to", None) or getattr(a, "distance")
    return float(f(b))


def geometri_denetimi(parcalar, temas_tol=0.5, hacim_esik=1.0):
    """(girisimler, askidakiler, istatistik) döndürür."""
    n = len(parcalar)
    kutular = [_kutu(p.kaba()) for p in parcalar]
    girisim = []
    komsu = {i: set() for i in range(n)}
    bool_say = uzak_say = 0

    for i in range(n):
        for j in range(i + 1, n):
            if not _ortusur(kutular[i], kutular[j], temas_tol):
                continue
            if parcalar[i].donanim or parcalar[j].donanim:
                komsu[i].add(j)
                komsu[j].add(i)
                continue
            a, b = parcalar[i].kaba(), parcalar[j].kaba()
            uzak_say += 1
            if _uzaklik(a, b) <= temas_tol:
                komsu[i].add(j)
                komsu[j].add(i)
            # Kutular gerçekten iç içe ise ortak hacme bak
            if _ortusur(kutular[i], kutular[j], -0.01):
                bool_say += 1
                try:
                    v = _hacim(a.intersect(b))
                except Exception:
                    v = _hacim(a & b)
                if v > hacim_esik:
                    girisim.append(dict(a=parcalar[i].ad, b=parcalar[j].ad, hacim_mm3=round(v, 1)))

    zemin = [i for i in range(n) if kutular[i][2] <= temas_tol]
    gorulen = set(zemin)
    kuyruk = list(zemin)
    while kuyruk:
        i = kuyruk.pop()
        for j in komsu[i]:
            if j not in gorulen:
                gorulen.add(j)
                kuyruk.append(j)
    askida = [parcalar[i].ad for i in range(n) if i not in gorulen]

    zarf = (
        min(k[0] for k in kutular), min(k[1] for k in kutular), min(k[2] for k in kutular),
        max(k[3] for k in kutular), max(k[4] for k in kutular), max(k[5] for k in kutular),
    )
    # Temas çizgesi: hangi parça hangisine değiyor. Arayüzün inceleme görünümü bir parçaya tıklanınca
    # yalnız onu ve bağlı olduğu parçaları göstermek için bunu kullanır.
    baglanti = {parcalar[i].ad: sorted(parcalar[j].ad for j in komsu[i]) for i in range(n)}
    return girisim, askida, dict(parca=n, mesafe_testi=uzak_say, hacim_testi=bool_say, zarf=zarf, komsu=baglanti)
