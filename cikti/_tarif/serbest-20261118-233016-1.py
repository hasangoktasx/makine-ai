with m.grup("Çelik yapı"):
    noktalar = m.aks([3000, 13000], [2000, 8000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(16000, 10000))
    k1 = m.kiris("KIRIS_1", kolonlar[0], kolonlar[1], yuk_genisligi=5000, tasma=3000)
    k2 = m.kiris("KIRIS_2", kolonlar[2], kolonlar[3], yuk_genisligi=5000, tasma=3000)
    asiklar = m.asiklar("ASIK", k1, k2, aralik=1500, tasma=2000)
with m.grup("Çatı kaplaması"):
    m.kaplama("KAPLAMA", asiklar, kalinlik=0.5)
with m.grup("Pompa adaları"):
    m.ekle("ADA_1", kutu(5000, 1000, 150), "Pompa adası beton 5000x1000x150",
           malzeme="beton", yer=Pos(8000, 3500, 75))
    m.ekle("ADA_2", kutu(5000, 1000, 150), "Pompa adası beton 5000x1000x150",
           malzeme="beton", yer=Pos(8000, 6500, 75))
with m.grup("Pompalar"):
    m.ekle("POMPA_1", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=250, yer=Pos(6500, 3500, 1050))
    m.ekle("POMPA_2", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=250, yer=Pos(9500, 3500, 1050))
    m.ekle("POMPA_3", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=250, yer=Pos(6500, 6500, 1050))
    m.ekle("POMPA_4", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=250, yer=Pos(9500, 6500, 1050))
