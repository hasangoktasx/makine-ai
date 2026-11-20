with m.grup("Kolonlar"):
    noktalar = []
    for x in (0, 6000, 12000, 18000):
        noktalar += list(m.aks([x], [0, 3000]))
    kolonlar = m.kolonlar("KOLON", noktalar, 4000, cati=(18000, 3000))

with m.grup("Enine kirişler"):
    enine = []
    for i in range(4):
        k = m.kiris("ENINE_KIRIS_%d" % (i + 1), kolonlar[2 * i], kolonlar[2 * i + 1],
                    yuk_genisligi=6000, tasma=200)
        enine.append(k)

with m.grup("Boyuna kirişler"):
    boyuna_1 = m.ustune_koy("BOYUNA_KIRIS_1", Pos(9000, 1000, 0) * kutu_profil("100x100x4", 18400, eksen="x"),
                            enine, "Boyuna kiriş 100x100x4", tur="profil")
    boyuna_2 = m.ustune_koy("BOYUNA_KIRIS_2", Pos(9000, 2000, 0) * kutu_profil("100x100x4", 18400, eksen="x"),
                            enine, "Boyuna kiriş 100x100x4", tur="profil")

with m.grup("Borular"):
    for i, y in enumerate((1350, 1500, 1650)):
        m.ustune_koy("BORU_%d" % (i + 1), Pos(9000, y, 0) * boru(114.3, 4, 18000, eksen="x"),
                     enine, "DN100 boru Ø114.3x4", tur="profil")
