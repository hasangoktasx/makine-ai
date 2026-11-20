with m.grup("Taşıyıcı"):
    noktalar = m.aks([1000, 11000], [1500, 6500])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")

with m.grup("Çatı"):
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[2], sehim=600, tasma=1500)
    t2 = m.kemer_kiris("TK_2", kolonlar[1], kolonlar[3], sehim=600, tasma=1500)
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kap = m.kemer_kaplama("KAPLAMA", kalinlik=0.5)
    m.alin_saci("ALIN", kap, yukseklik=600, oluk=True, inis=kolonlar)

with m.grup("Kolon koruma"):
    n = 0
    for (x, y) in [(1000, 1500), (11000, 1500), (1000, 6500), (11000, 6500)]:
        for (dx, dy) in [(-700, 0), (700, 0), (0, -700), (0, 700)]:
            n += 1
            m.ekle("BARIYER_%d" % n, boru(114.3, 4, 1000), "Çarpma bariyeri Boru Ø114.3x4",
                   tur="profil", yuzey="galvaniz", yer=Pos(x + dx, y + dy, 500))
