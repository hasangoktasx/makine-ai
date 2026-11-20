noktalar = m.aks([-5000, 5000], [-3000, 3000])
kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(16000, 10000))

with m.grup("Çatı"):
    k1 = m.kiris("ANA_KIRIS_1", kolonlar[0], kolonlar[1], yuk_genisligi=3000, tasma=3000)
    k2 = m.kiris("ANA_KIRIS_2", kolonlar[3], kolonlar[2], yuk_genisligi=3000, tasma=3000)
    aşıklar = m.asiklar("ASIK", k1, k2, aralik=1500, tasma=2000)
    m.kaplama("KAPLAMA", aşıklar, kalinlik=0.5)

with m.grup("Pompa_Adalari"):
    ada1 = m.ekle("ADA_1", kutu(4000, 1200, 200), "Beton pompa adası 4000x1200x200", malzeme="beton", yer=Pos(-2000, -1500, 100))
    ada2 = m.ekle("ADA_2", kutu(4000, 1200, 200), "Beton pompa adası 4000x1200x200", malzeme="beton", yer=Pos(-2000, 1500, 100))
    m.ekle("POMPA_1_1", kutu(1000, 500, 1800), "Pompa ünitesi 450 kg", tur="satinalma", kutle=450, yer=Pos(-2500, -1500, 1100))
    m.ekle("POMPA_1_2", kutu(1000, 500, 1800), "Pompa ünitesi 450 kg", tur="satinalma", kutle=450, yer=Pos(-1500, -1500, 1100))
    m.ekle("POMPA_2_1", kutu(1000, 500, 1800), "Pompa ünitesi 450 kg", tur="satinalma", kutle=450, yer=Pos(-2500, 1500, 1100))
    m.ekle("POMPA_2_2", kutu(1000, 500, 1800), "Pompa ünitesi 450 kg", tur="satinalma", kutle=450, yer=Pos(-1500, 1500, 1100))
