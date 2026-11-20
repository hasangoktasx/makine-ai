with m.grup("Şase"):
    ayak_pozisyonlari = [
        ("AYAK_SOL_ON", -970, 270),
        ("AYAK_SAG_ON", 970, 270),
        ("AYAK_SAG_ARKA", 970, -270),
        ("AYAK_SOL_ARKA", -970, -270),
    ]
    ayaklar = []
    for ad, x, y in ayak_pozisyonlari:
        ayak = m.ekle(ad, kutu_profil("60x60x3", 686, eksen="z"), "Ayak 60x60x3", tur="profil", yer=Pos(x, y, 10))
        ayaklar.append(ayak)

    taban_merkezleri = [(-970, 270), (970, 270), (970, -270), (-970, -270)]
    taban_adlari = ["TABAN_SOL_ON", "TABAN_SAG_ON", "TABAN_SAG_ARKA", "TABAN_SOL_ARKA"]
    for ad, (x, y) in zip(taban_adlari, taban_merkezleri):
        m.ekle(ad, plaka(150, 150, 10), "Taban plakası 150x150x10", tur="sac", yer=Pos(x, y, 5))

    m.cevre_kusagi("UST_CERCEVE", "60x60x3", ayaklar, 636)

with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(2000, 600, 4), ayaklar, "Üst tabla 2000x600x4", tur="sac")
