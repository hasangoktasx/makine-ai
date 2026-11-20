with m.grup("Taşıyıcı sistem"):
    noktalar = m.aks([0, 8000], [0, 4000, 8000, 12000])
    kolonlar = m.kolonlar("KOLON", noktalar, 5000, cati=(8000, 12000))

    kol = list(kolonlar)
    sol = [kol[i * 2] for i in range(4)]
    sag = [kol[i * 2 + 1] for i in range(4)]

with m.grup("Tonoz kemerler"):
    kemerler = []
    for i in range(4):
        kemerler.append(m.kemer_kiris("TK_%d" % (i + 1), sol[i], sag[i], sehim=500))

with m.grup("Aşıklar"):
    adlar = ["TAS_A", "TAS_B", "TAS_C"]
    for i in range(3):
        m.kemer_asiklari(adlar[i], kemerler[i], kemerler[i + 1], aralik=1000)

with m.grup("Kaplama"):
    m.kemer_kaplama("KAPLAMA")
