with m.grup("Dikme çerçeveleri"):
    dikmeler = {}
    for i in range(4):
        for j, (yn, y) in enumerate((("ON", -550), ("ARKA", 550))):
            dikmeler[(i, yn)] = m.ekle(
                "DIKME_%d_%s" % (i + 1, yn),
                kutu_profil("100x100x4", 4500),
                "Dikme 100x100x4 L=4500",
                tur="profil",
                yer=Pos(i * 2700, y, 0),
                boy=4500,
            )

with m.grup("Çerçeve bağlantıları"):
    for i in range(4):
        for k, kot in enumerate((1000, 4000)):
            m.ekle(
                "BAG_%d_%d" % (i + 1, k + 1),
                kutu_profil("60x60x3", 1000, eksen="y"),
                "Çerçeve bağlantı profili 60x60x3 L=1000",
                tur="profil",
                yer=Pos(i * 2700, 0, kot + 30),
                boy=1000,
            )

with m.grup("Taşıyıcı kirişler"):
    for g in range(3):
        for kat, kot in enumerate((1500, 3000)):
            for yn, y in (("ON", -550), ("ARKA", 550)):
                m.ekle(
                    "KIRIS_%d_%d_%s" % (g + 1, kat + 1, yn),
                    kutu_profil("100x100x4", 2600, eksen="x"),
                    "Palet kirişi 100x100x4 L=2600",
                    tur="profil",
                    yer=Pos(g * 2700 + 1350, y, kot + 50),
                    boy=2600,
                )
