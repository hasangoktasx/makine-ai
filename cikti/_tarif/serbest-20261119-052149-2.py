with m.grup("Kolonlar"):
    noktalar = m.aks([0, 12000], [1000, 7000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")

with m.grup("Tonoz çatı"):
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[1], sehim=500, tasma=1000)
    t2 = m.kemer_kiris("TK_2", kolonlar[2], kolonlar[3], sehim=500, tasma=1000)
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kaplama = m.kemer_kaplama("KAPLAMA")

with m.grup("Alın ve su tahliyesi"):
    m.alin_saci("ALIN", kaplama, yukseklik=800, oluk=True, inis=kolonlar)

with m.grup("Çarpma koruyucu"):
    m.ekle("CARPMA_1", boru(168.3, 5, 1000), "Çarpma koruyucu bariyer boru Ø168.3x5", tur="profil", yuzey="galvaniz", yer=Pos(-900, 1700, 500))
    m.ekle("CARPMA_2", boru(168.3, 5, 1000), "Çarpma koruyucu bariyer boru Ø168.3x5", tur="profil", yuzey="galvaniz", yer=Pos(-900, 6300, 500))
    m.ekle("CARPMA_3", boru(168.3, 5, 1000), "Çarpma koruyucu bariyer boru Ø168.3x5", tur="profil", yuzey="galvaniz", yer=Pos(12900, 1700, 500))
    m.ekle("CARPMA_4", boru(168.3, 5, 1000), "Çarpma koruyucu bariyer boru Ø168.3x5", tur="profil", yuzey="galvaniz", yer=Pos(12900, 6300, 500))
