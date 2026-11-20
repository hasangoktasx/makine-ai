with m.grup("Taşıyıcı çerçeve"):
    noktalar = [(-1450, -950), (1450, -950), (1450, 950), (-1450, 950)]
    kolon_listesi = []
    for i, (x, y) in enumerate(noktalar, 1):
        m.ekle(f"TABAN_PLAKA_{i}", plaka(200, 200, 10), "Taban plakası 200x200x10",
               tur="sac", yer=Pos(x, y, 5))
        k = m.ekle(f"KOLON_{i}", kutu_profil("100x100x4", 2485),
                   "Kutu profil 100x100x4 kolon", tur="profil", yer=Pos(x, y, 10))
        m.dikme_yuku(k, 1000)
        kolon_listesi.append(k)

    # Döşeme kirişleri (üst yüzleri z = 2495)
    for n, y in enumerate((-950, 950), 1):
        b = m.ekle(f"KIRIS_X_{n}", kutu_profil("100x100x4", 2800, eksen="x"),
                   "Kutu profil 100x100x4 döşeme çevre kirişi", tur="profil",
                   yer=Pos(0, y, 2445))
        m.yuk(b, 1000, dagilim="tekil", uc="basit")
    for n, x in enumerate((-1450, 1450), 1):
        b = m.ekle(f"KIRIS_Y_KENAR_{n}", kutu_profil("100x100x4", 1800, eksen="y"),
                   "Kutu profil 100x100x4 döşeme kenar kirişi", tur="profil",
                   yer=Pos(x, 0, 2445))
        m.yuk(b, 500, dagilim="yayili", uc="basit")
    for n, x in enumerate((-500, 500), 1):
        b = m.ekle(f"KIRIS_Y_ARA_{n}", kutu_profil("100x100x4", 1800, eksen="y"),
                   "Kutu profil 100x100x4 döşeme ara kirişi", tur="profil",
                   yer=Pos(x, 0, 2445))
        m.yuk(b, 1000, dagilim="yayili", uc="basit")

with m.grup("Döşeme"):
    m.ekle("DOSEME_SACI", plaka(3000, 2000, 5), "Baklavalı sac 3000x2000x5",
           tur="sac", yer=Pos(0, 0, 2497.5))

with m.grup("Korkuluk"):
    direk_sayac = [0]
    kupeste_sayac = [0]

    def direk(x, y):
        direk_sayac[0] += 1
        m.ekle(f"KORKULUK_DIREK_{direk_sayac[0]}", kutu_profil("40x40x2", 1100),
               "Kutu profil 40x40x2 korkuluk direği", tur="profil",
               yer=Pos(x, y, 2500))

    def kupeste_x(xc, y, boy):
        for z in (3580, 3050):
            kupeste_sayac[0] += 1
            m.ekle(f"KUPESTE_{kupeste_sayac[0]}", kutu_profil("40x40x2", boy, eksen="x"),
                   "Kutu profil 40x40x2 küpeşte", tur="profil", yer=Pos(xc, y, z))

    def kupeste_y(x, yc, boy):
        for z in (3580, 3050):
            kupeste_sayac[0] += 1
            m.ekle(f"KUPESTE_{kupeste_sayac[0]}", kutu_profil("40x40x2", boy, eksen="y"),
                   "Kutu profil 40x40x2 küpeşte", tur="profil", yer=Pos(x, yc, z))

    # ön ve arka kenar
    for y in (-980, 980):
        for x in (-1480, -500, 500, 1480):
            direk(x, y)
        kupeste_x(-990, y, 940)
        kupeste_x(0, y, 960)
        kupeste_x(990, y, 940)

    # sol kenar
    direk(-1480, 0)
    kupeste_y(-1480, -490, 940)
    kupeste_y(-1480, 490, 940)

    # sağ kenar (merdiven girişi açık)
    direk(1480, -440)
    direk(1480, 440)
    kupeste_y(1480, -710, 500)
    kupeste_y(1480, 710, 500)

with m.grup("Merdiven"):
    # 45 derece: 10 yükselti x 250 mm, 10 basamak x 250 mm
    for k in range(1, 11):
        xc = 1625 + 250 * (10 - k)
        ust = 250 * k
        m.ekle(f"BASAMAK_{k}", plaka(250, 800, 4), "Baklavalı sac basamak 250x800x4",
               tur="sac", yer=Pos(xc, 0, ust - 2))
        for s, y in enumerate((-396, 396), 1):
            m.ekle(f"MERDIVEN_YAN_{k}_{s}", kutu(250, 8, ust - 4),
                   "Merdiven yan sacı 8 mm", tur="sac",
                   yer=Pos(xc, y, (ust - 4) / 2))
