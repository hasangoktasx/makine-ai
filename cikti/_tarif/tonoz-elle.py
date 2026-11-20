with m.grup("Kolonlar"):
    k = m.kolonlar("KOLON", m.aks([0, 8105], [0, 4000, 8000]), 5000, cati=(8105, 8000))
with m.grup("Kemer kirişler"):
    t1 = m.kemer_kiris("TK_1", k[0], k[1], 500)
    t2 = m.kemer_kiris("TK_2", k[2], k[3], 500)
    t3 = m.kemer_kiris("TK_3", k[4], k[5], 500)
with m.grup("Aşıklar"):
    a1 = m.kemer_asiklari("TAS_A", t1, t2, aralik=1020)
    a2 = m.kemer_asiklari("TAS_B", t2, t3, aralik=1020)
with m.grup("Kaplama"):
    m.kemer_kaplama("KAPLAMA")
