with m.grup("Taşıyıcı sistem"):
    noktalar = m.aks([0, 12000], [0, 8000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[2], sehim=500, tasma=1000)
    t2 = m.kemer_kiris("TK_2", kolonlar[1], kolonlar[3], sehim=500, tasma=1000)

with m.grup("Çatı"):
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kap = m.kemer_kaplama("KAPLAMA")
    m.alin_saci("ALIN", kap, yukseklik=600)

with m.grup("Aydınlatma ve kablo yolu"):
    m.arasina("AYDINLATMA_TASIYICI_1", "40x40x2", kolonlar[0], kolonlar[2], 5000)
    m.arasina("AYDINLATMA_TASIYICI_2", "40x40x2", kolonlar[1], kolonlar[3], 5000)

with m.grup("Tabela taşıyıcı"):
    m.ustune_koy("TABELA_TASIYICI_1", Pos(6000, 0, 0) * kutu_profil("60x60x3", 12000, eksen="x"),
                 kolonlar, "Kutu profil 60x60x3 tabela taşıyıcısı", tur="profil")
    m.ustune_koy("TABELA_TASIYICI_2", Pos(6000, 8000, 0) * kutu_profil("60x60x3", 12000, eksen="x"),
                 kolonlar, "Kutu profil 60x60x3 tabela taşıyıcısı", tur="profil")

with m.grup("Drenaj"):
    m.ustune_koy("OLUK_1", Pos(6000, 0, 0) * kutu_profil("80x80x3", 12000, eksen="x"),
                 kolonlar, "Kutu profil 80x80x3 oluk taşıyıcı", tur="profil")
    m.ustune_koy("OLUK_2", Pos(6000, 8000, 0) * kutu_profil("80x80x3", 12000, eksen="x"),
                 kolonlar, "Kutu profil 80x80x3 oluk taşıyıcı", tur="profil")
    for i, (cx, cy) in enumerate([(0, 0), (12000, 0), (12000, 8000), (0, 8000)], 1):
        sy = 1 if cy == 0 else -1
        m.ekle("INIS_BORUSU_" + str(i), boru(88.9, 3, 5000),
               "İniş borusu Ø88.9x3 galvaniz",
               tur="profil", yuzey="galvaniz",
               yer=Pos(cx, cy + sy * 550, 2500))

with m.grup("Pompa adaları"):
    m.ekle("ADA_1", kutu(8000, 1200, 200), "Pompa adası betonarme 8000x1200x200",
           tur="satinalma", malzeme="beton", yer=Pos(6000, 2500, 100))
    m.ekle("ADA_2", kutu(8000, 1200, 200), "Pompa adası betonarme 8000x1200x200",
           tur="satinalma", malzeme="beton", yer=Pos(6000, 5500, 100))

with m.grup("Kolon koruma"):
    for i, (cx, cy) in enumerate([(0, 0), (12000, 0), (12000, 8000), (0, 8000)], 1):
        sx = 1 if cx == 0 else -1
        m.ekle("BARIYER_" + str(i), boru(114.3, 4, 1000),
               "Çarpma koruma direği Ø114.3x4",
               tur="profil", yuzey="galvaniz",
               yer=Pos(cx + sx * 550, cy, 500))

with m.grup("Topraklama"):
    for i, (cx, cy) in enumerate([(0, 0), (12000, 0), (12000, 8000), (0, 8000)], 1):
        sx = 1 if cx == 0 else -1
        sy = 1 if cy == 0 else -1
        m.ekle("TOPRAKLAMA_" + str(i), kutu(40, 40, 10),
               "Topraklama bağlantı noktası 40x40x10",
               tur="satinalma", yuzey="galvaniz",
               yer=Pos(cx + sx * 550, cy + sy * 250, 5))
