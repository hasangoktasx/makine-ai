with m.grup("Kolonlar"):
    k = m.kolonlar("KOLON", m.aks([3000, 13000], [2000, 8000]), 5500, cati=(16000, 10000), il="Tekirdağ", ankraj_adet=6)
with m.grup("Kirişler"):
    k1 = m.kiris("ANA_KIRIS_1", k[0], k[1], tasma=3000)
    k2 = m.kiris("ANA_KIRIS_2", k[2], k[3], tasma=3000)
with m.grup("Aşıklar"):
    a = m.asiklar("ASIK", k1, k2, aralik=1500, tasma=2000)
with m.grup("Kaplama"):
    m.kaplama("KAPLAMA", a)
with m.grup("Pompa adaları"):
    for i, x in enumerate([5000, 11000], 1):
        ada = m.ekle(f"ADA_{i}", kutu(4000, 1200, 200), "Beton pompa adası 4000x1200x200", "satinalma", yer=Pos(x, 5000, 100), malzeme="beton")
        for j, dx in enumerate([-1000, 1000], 1):
            m.ustune_koy(f"POMPA_{i}_{j}", kutu(1000, 500, 1800), ada, "Akaryakıt pompası (satın alma)", tur="satinalma", x=x + dx, kutle=450.0)
with m.grup("Alın sacı"):
    m.alin_saci("ALIN", m.bul("KAPLAMA"))
