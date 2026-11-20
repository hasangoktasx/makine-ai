with m.grup("Kolonlar"):
    noktalar = m.aks([0, 12000], [1000, 7000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")

with m.grup("Tonoz çatı"):
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[2], sehim=700, tasma=1000)
    t2 = m.kemer_kiris("TK_2", kolonlar[1], kolonlar[3], sehim=700, tasma=1000)
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kaplama = m.kemer_kaplama("KAPLAMA")

with m.grup("Alın bandı ve yağmur suyu"):
    m.alin_saci("ALIN", kaplama, yukseklik=600, oluk=True, inis=kolonlar)
