with m.grup("Taşıyıcı sistem"):
    noktalar = m.aks([0, 12000], [0, 8000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(14000, 10000), il="Tekirdağ")
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[2], sehim=500, tasma=1000)
    t2 = m.kemer_kiris("TK_2", kolonlar[1], kolonlar[3], sehim=500, tasma=1000)

with m.grup("Çatı"):
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kap = m.kemer_kaplama("KAPLAMA")
    m.alin_saci("ALIN", kap, yukseklik=600, oluk=True, inis=kolonlar)
