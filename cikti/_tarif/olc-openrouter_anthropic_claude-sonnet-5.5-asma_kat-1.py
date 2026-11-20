with m.grup("Taşıyıcı çerçeve"):
    noktalar = m.aks([0, 4000, 8000], [0, 6000])
    kolonlar = m.kolonlar("KOLON", noktalar, 2500, cati=(8000, 6000))
    for k in kolonlar:
        m.dikme_yuku(k, 4000)

with m.grup("Ana kirişler"):
    kiris_1 = m.kiris("KIRIS_1", kolonlar[0], kolonlar[3], yuk_genisligi=2000, tasma=0)
    kiris_2 = m.kiris("KIRIS_2", kolonlar[1], kolonlar[4], yuk_genisligi=4000, tasma=0)
    kiris_3 = m.kiris("KIRIS_3", kolonlar[2], kolonlar[5], yuk_genisligi=2000, tasma=0)
    m.yuk(kiris_1, 6000, dagilim="yayili", uc="basit")
    m.yuk(kiris_2, 12000, dagilim="yayili", uc="basit")
    m.yuk(kiris_3, 6000, dagilim="yayili", uc="basit")

with m.grup("Tali kirişler"):
    tali_1 = m.asiklar("TALI_A", kiris_1, kiris_2, aralik=1000, tasma=0)
    tali_2 = m.asiklar("TALI_B", kiris_2, kiris_3, aralik=1000, tasma=0)
    for t in list(tali_1) + list(tali_2):
        m.yuk(t, 2000, dagilim="yayili", uc="basit")

with m.grup("Döşeme"):
    m.kaplama("DOSEME", list(tali_1) + list(tali_2), kalinlik=6)
