with m.grup("Dikme çerçeveleri"):
    ayak = []
    for i in range(4):
        sira = []
        for j in range(2):
            x = i * 2800
            y = -600 if j == 0 else 600
            p = m.ekle("DIKME_%d_%d" % (i + 1, j + 1), kutu_profil("100x100x4", 3300),
                       "Dikme Kutu profil 100x100x4", tur="profil", yer=Pos(x, y, 0))
            m.dikme_yuku(p, 2000)
            sira.append(p)
        ayak.append(sira)

    for i in range(4):
        m.arasina("DERINLIK_ALT_%d" % (i + 1), "40x40x2", ayak[i][0], ayak[i][1], 300)
        m.arasina("DERINLIK_UST_%d" % (i + 1), "40x40x2", ayak[i][0], ayak[i][1], 3200)

with m.grup("Yük kirişleri"):
    for b in range(3):
        for l, kot in enumerate([1400, 2900]):
            for j, ad in enumerate(["ON", "ARKA"]):
                k = m.arasina("KIRIS_%d_%d_%s" % (l + 1, b + 1, ad), "100x100x4",
                              ayak[b][j], ayak[b + 1][j], kot)
                m.yuk(k, 1000, dagilim="yayili", uc="basit")
