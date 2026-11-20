with m.grup("Taşıyıcı"):
    noktalar = m.aks([1500, 10500], [1000, 7000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")

with m.grup("Çatı"):
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[1], sehim=500, tasma=0)
    t2 = m.kemer_kiris("TK_2", kolonlar[2], kolonlar[3], sehim=500, tasma=0)
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kap = m.kemer_kaplama("KAPLAMA")
    m.alin_saci("ALIN", kap, yukseklik=600)

with m.grup("Çarpma bariyerleri"):
    n = 1
    for x in (1500, 10500):
        for y in (1000, 7000):
            m.ekle("BARIYER_%d" % n, halka(505, 500, 0, 1000),
                   "Çarpma koruma bariyeri Ø1010x1000 sac, galvaniz+boya",
                   tur="sac", yuzey="galvaniz", yer=Pos(x, y, 0))
            n += 1
