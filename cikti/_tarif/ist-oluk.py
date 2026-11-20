with m.grup("Taşıyıcı sistem"):
    noktalar = m.aks([0, 12000], [0, 8000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[2], sehim=500, tasma=1000)
    t2 = m.kemer_kiris("TK_2", kolonlar[1], kolonlar[3], sehim=500, tasma=1000)

with m.grup("Çatı"):
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kap = m.kemer_kaplama("KAPLAMA")
    m.alin_saci("ALIN", kap, yukseklik=600, oluk=True, inis=kolonlar)

with m.grup("Pompa adaları"):
    m.ekle("ADA_1", kutu(8000, 1200, 200), "Pompa adası betonarme 8000x1200x200",
           tur="satinalma", malzeme="beton", yer=Pos(6000, 2500, 100))
    m.ekle("ADA_2", kutu(8000, 1200, 200), "Pompa adası betonarme 8000x1200x200",
           tur="satinalma", malzeme="beton", yer=Pos(6000, 5500, 100))

with m.grup("Kolon koruma"):
    m.ekle("BARIYER_1", boru(114.3, 4, 1000), "Çarpma koruma direği Ø114.3x4",
           tur="profil", yuzey="galvaniz", yer=Pos(900, 900, 500))
    m.ekle("BARIYER_2", boru(114.3, 4, 1000), "Çarpma koruma direği Ø114.3x4",
           tur="profil", yuzey="galvaniz", yer=Pos(11100, 900, 500))
    m.ekle("BARIYER_3", boru(114.3, 4, 1000), "Çarpma koruma direği Ø114.3x4",
           tur="profil", yuzey="galvaniz", yer=Pos(900, 7100, 500))
    m.ekle("BARIYER_4", boru(114.3, 4, 1000), "Çarpma koruma direği Ø114.3x4",
           tur="profil", yuzey="galvaniz", yer=Pos(11100, 7100, 500))
