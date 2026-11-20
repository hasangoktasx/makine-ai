with m.grup("Kolonlar"):
    xs = [1000, 11000]
    ys = [1500, 6500]
    noktalar = m.aks(xs, ys)
    kolonlar = m.kolonlar("KOLON", noktalar, 5500, cati=(12000, 8000), il="Tekirdağ")
    for p in kolonlar:
        m.dikme_yuku(p, 3000)

with m.grup("Tonoz çatı"):
    t1 = m.kemer_kiris("TK_1", kolonlar[0], kolonlar[2], sehim=500, tasma=1500)
    t2 = m.kemer_kiris("TK_2", kolonlar[1], kolonlar[3], sehim=500, tasma=1500)
    m.kemer_asiklari("TAS_A", t1, t2, aralik=1000)
    kaplama = m.kemer_kaplama("KAPLAMA")

with m.grup("Alın bandı ve yağmur suyu"):
    m.alin_saci("ALIN", kaplama, yukseklik=600, oluk=True, inis=kolonlar)

with m.grup("Tavan ACP kaplama"):
    m.ekle("TAVAN_ACP", plaka(9400, 8000, 4),
           "Alüminyum kompozit panel (ACP) tavan kaplaması 4 mm",
           tur="sac", yuzey="boyali", yer=Pos(6000, 4000, 5502))

with m.grup("Aydınlatma"):
    n = 0
    for y in (2500, 5500):
        for x in (2500, 4250, 6000, 7750, 9500):
            n += 1
            m.ekle("LED_" + str(n), disk(150, 30),
                   "Gömme LED armatür Ex korumalı (ATEX) 150 mm",
                   tur="satinalma", yer=Pos(x, y, 5485))

with m.grup("Kolon kaplama ve çarpma koruması"):
    i = 0
    for y in ys:
        for x in xs:
            i += 1
            m.ekle("KOLON_ACP_" + str(i), Pos(x, y, 0) * halka(300, 296, 0, 5500),
                   "Kolon ACP kaplama 4 mm", tur="sac", yuzey="boyali")
            m.ekle("BARIYER_" + str(i), Pos(x, y, 0) * halka(600, 590, 0, 800),
                   "Çelik çarpma koruma bariyeri Ø1200x800", tur="sac", yuzey="galvaniz")
