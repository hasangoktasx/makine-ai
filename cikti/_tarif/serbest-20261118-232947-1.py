with m.grup("Çelik yapı"):
    noktalar = m.aks([2000, 14000], [1500, 8500])
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(16000, 10000))
    k1 = m.kiris("KIRIS_1", kolonlar[0], kolonlar[1], yuk_genisligi=5000, tasma=2000)
    k2 = m.kiris("KIRIS_2", kolonlar[2], kolonlar[3], yuk_genisligi=5000, tasma=2000)
    asiklar = m.asiklar("ASIK", k1, k2, aralik=1500, tasma=1500)
    m.kaplama("KAPLAMA", asiklar, kalinlik=0.5)

with m.grup("Pompa adaları"):
    m.ekle("ADA_1", kutu(4000, 1000, 150), "Beton pompa adası 4000x1000x150",
           malzeme="beton", yer=Pos(8000, 3500, 75))
    m.ekle("ADA_2", kutu(4000, 1000, 150), "Beton pompa adası 4000x1000x150",
           malzeme="beton", yer=Pos(8000, 6500, 75))

with m.grup("Pompalar"):
    m.ekle("POMPA_1", kutu(600, 400, 1800), "Yakıt dağıtım pompası",
           tur="satinalma", kutle=450, yer=Pos(7000, 3500, 150 + 900))
    m.ekle("POMPA_2", kutu(600, 400, 1800), "Yakıt dağıtım pompası",
           tur="satinalma", kutle=450, yer=Pos(9000, 3500, 150 + 900))
    m.ekle("POMPA_3", kutu(600, 400, 1800), "Yakıt dağıtım pompası",
           tur="satinalma", kutle=450, yer=Pos(7000, 6500, 150 + 900))
    m.ekle("POMPA_4", kutu(600, 400, 1800), "Yakıt dağıtım pompası",
           tur="satinalma", kutle=450, yer=Pos(9000, 6500, 150 + 900))
