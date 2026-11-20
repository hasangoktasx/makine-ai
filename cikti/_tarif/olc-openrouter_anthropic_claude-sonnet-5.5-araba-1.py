with m.grup("Taban plakaları"):
    konumlar = [(-970, -270), (970, -270), (970, 270), (-970, 270)]
    for i, (px, py) in enumerate(konumlar, start=1):
        m.ekle("TABAN_%d" % i, plaka(150, 150, 10), "Taban plakası 150x150x10", tur="sac", yer=Pos(px, py, 5))
with m.grup("Şase"):
    ayaklar = []
    for i, (px, py) in enumerate(konumlar, start=1):
        a = m.ekle("AYAK_%d" % i, kutu_profil("60x60x3", 686), "Ayak 60x60x3 kutu profil", tur="profil", boy=686, yer=Pos(px, py, 10))
        ayaklar.append(a)
    m.cevre_kusagi("CERCEVE", "60x60x3", ayaklar, 696 - 60)
with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(2000, 600, 4), ayaklar, "Tabla sacı 2000x600x4", tur="sac")
