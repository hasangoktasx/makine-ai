with m.grup("Taşıyıcı iskelet"):
    noktalar = m.aks([0, 3000], [0, 2000])
    # Döşeme üstü 2500: kolon başı + IPE 200 kiriş + IPE 120 aşık + 5 mm kaymaz sac
    kolonlar = m.kolonlar("KOLON", noktalar, 2500 - 5 - 120 - 200, cati=(3000, 2000))
    k1 = m.kiris("KIRIS_1", kolonlar[0], kolonlar[1], yuk_genisligi=1000, tasma=0, kesit="IPE 200")
    k2 = m.kiris("KIRIS_2", kolonlar[2], kolonlar[3], yuk_genisligi=1000, tasma=0, kesit="IPE 200")
    asiklar = m.asiklar("ASIK", k1, k2, aralik=750, tasma=0, kesit="IPE 120")

    # Yük bildirimi: 300 kg/m² (2 kişi dahil) + sac ağırlığı + 150 kg yedek motor
    m.yuk(k1, 1300, dagilim="yayili")
    m.yuk(k2, 1300, dagilim="yayili")
    for a in asiklar:
        m.yuk(a, 900, dagilim="yayili")
    for k in kolonlar:
        m.dikme_yuku(k, 1000)

with m.grup("Döşeme"):
    m.kaplama("DOSEME", asiklar, kalinlik=5)

ZD = 2500  # döşeme üst kotu

with m.grup("Korkuluk"):
    xs = [20, 760, 1500, 2240, 2980]
    n = 0
    for py in [20, 1980]:
        for px in xs:
            n = n + 1
            m.ekle("KORK_DIKME_%d" % n, kutu_profil("40x40x2", 1100, eksen="z"),
                   "Korkuluk dikmesi Kutu profil 40x40x2", tur="profil",
                   yuzey="boyali", boy=1100, yer=Pos(px, py, ZD))
    for (px, py) in [(20, 1000), (2980, 520), (2980, 1480)]:
        n = n + 1
        m.ekle("KORK_DIKME_%d" % n, kutu_profil("40x40x2", 1100, eksen="z"),
               "Korkuluk dikmesi Kutu profil 40x40x2", tur="profil",
               yuzey="boyali", boy=1100, yer=Pos(px, py, ZD))

    # (x1, y1, x2, y2, yatay_mi)  merdiven ağzı y=520..1480 açık
    segmentler = [
        (20, 20, 760, 20, True),
        (760, 20, 1500, 20, True),
        (1500, 20, 2240, 20, True),
        (2240, 20, 2980, 20, True),
        (20, 1980, 760, 1980, True),
        (760, 1980, 1500, 1980, True),
        (1500, 1980, 2240, 1980, True),
        (2240, 1980, 2980, 1980, True),
        (20, 20, 20, 1000, False),
        (20, 1000, 20, 1980, False),
        (2980, 20, 2980, 520, False),
        (2980, 1480, 2980, 1980, False),
    ]

    n = 0
    for (x1, y1, x2, y2, yatay) in segmentler:
        n = n + 1
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        L = (x2 - x1) + (y2 - y1) - 40
        if yatay:
            ek = "x"
            tb = kutu(L, 3, 100)
        else:
            ek = "y"
            tb = kutu(3, L, 100)
        m.ekle("KORK_UST_%d" % n, kutu_profil("40x40x2", L, eksen=ek),
               "Korkuluk tutamak Kutu profil 40x40x2", tur="profil",
               yuzey="boyali", boy=L, yer=Pos(cx, cy, ZD + 1080))
        m.ekle("KORK_ORTA_%d" % n, kutu_profil("40x40x2", L, eksen=ek),
               "Korkuluk ara trabzan Kutu profil 40x40x2", tur="profil",
               yuzey="boyali", boy=L, yer=Pos(cx, cy, ZD + 560))
        m.ekle("KORK_TOPUK_%d" % n, tb, "Topuk sacı 3 mm, h=100", tur="sac",
               yuzey="boyali", yer=Pos(cx, cy, ZD + 50))

with m.grup("Merdiven"):
    h = 2500 / 14.0
    for k in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]:
        ztop = ZD - k * h
        x0 = 3060 + (k - 1) * 250
        m.ekle("BASAMAK_%d" % k, plaka(250, 900, 8),
               "Kaymaz desenli sac basamak 250x900x8", tur="sac",
               yuzey="boyali", yer=Pos(x0 + 125, 1000, ztop - 4))
        lh = ztop - 8
        m.ekle("BASAMAK_AYAK_%d_1" % k,
               kutu_profil("60x60x3", lh, eksen="z"),
               "Basamak ayağı Kutu profil 60x60x3", tur="profil",
               yuzey="boyali", boy=lh, yer=Pos(x0 + 210, 580, 0))
        m.ekle("BASAMAK_AYAK_%d_2" % k,
               kutu_profil("60x60x3", lh, eksen="z"),
               "Basamak ayağı Kutu profil 60x60x3", tur="profil",
               yuzey="boyali", boy=lh, yer=Pos(x0 + 210, 1420, 0))
