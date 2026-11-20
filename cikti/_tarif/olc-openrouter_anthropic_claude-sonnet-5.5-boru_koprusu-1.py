with m.grup("Taşıyıcı çelik"):
    noktalar = m.aks([0, 6000, 12000, 18000], [0, 3000])
    kolonlar = m.kolonlar("KOLON", noktalar, 4000, cati=(18000, 3000))
    n = 4
    enine = []
    for i in range(n):
        k = m.kiris("ENINE_KIRIS_%d" % (i + 1), kolonlar[i], kolonlar[n + i],
                    yuk_genisligi=6000, tasma=200)
        enine.append(k)

with m.grup("Borular"):
    m.boru_dose("BORU_1", "Ø114.3x4", enine, kaydir=-800)
    m.boru_dose("BORU_2", "Ø114.3x4", enine, kaydir=0)
    m.boru_dose("BORU_3", "Ø114.3x4", enine, kaydir=800)
