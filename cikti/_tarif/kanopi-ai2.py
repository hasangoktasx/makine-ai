with m.grup("Kolonlar"):
    kol_on = m.kolonlar("KOLON_ON", m.aks([2000, 14000], [1500]), 5500, cati=(16000, 10000))
    kol_arka = m.kolonlar("KOLON_ARKA", m.aks([2000, 14000], [8500]), 5500, cati=(16000, 10000))

with m.grup("Çatı çerçevesi"):
    k1 = m.kiris("KIRIS_1", kol_on[0], kol_on[1], yuk_genisligi=5000, tasma=2000)
    k2 = m.kiris("KIRIS_2", kol_arka[0], kol_arka[1], yuk_genisligi=5000, tasma=2000)
    asiklar = m.asiklar("ASIK", k1, k2, aralik=1500, tasma=1500)

with m.grup("Çatı kaplaması"):
    kaplama = m.kaplama("KAPLAMA", asiklar, kalinlik=0.5)
    m.alin_saci("ALIN", kaplama, yukseklik=600)

with m.grup("Pompa adaları"):
    m.ekle("ADA_1", kutu(5000, 1200, 150), "Pompa adası beton 5000x1200x150",
           malzeme="beton", yer=Pos(8000, 3500, 75))
    m.ekle("ADA_2", kutu(5000, 1200, 150), "Pompa adası beton 5000x1200x150",
           malzeme="beton", yer=Pos(8000, 6500, 75))

with m.grup("Pompalar"):
    m.ekle("POMPA_1", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=450, yer=Pos(6500, 3500, 150 + 900))
    m.ekle("POMPA_2", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=450, yer=Pos(9500, 3500, 150 + 900))
    m.ekle("POMPA_3", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=450, yer=Pos(6500, 6500, 150 + 900))
    m.ekle("POMPA_4", kutu(600, 400, 1800), "Akaryakıt pompası", tur="satinalma",
           kutle=450, yer=Pos(9500, 6500, 150 + 900))
