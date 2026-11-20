with m.grup("Taşıyıcı çerçeve"):
    ayaklar = m.kose_ayaklari("AYAK", "100x100x4", 3000, 2000, 2496)
    m.cevre_kusagi("ALT_KUSAK", "80x80x4", ayaklar, 300)
    m.cevre_kusagi("ORTA_KUSAK", "80x80x4", ayaklar, 1200)
    ust_kusak = m.cevre_kusagi("UST_KUSAK", "100x100x4", ayaklar, 2396)

with m.grup("Döşeme"):
    doseme = m.ustune_koy("DOSEME", plaka(3000, 2000, 4),
                          list(ayaklar) + list(ust_kusak),
                          "Kaymaz desenli döşeme sacı 3000x2000x4", tur="sac")

# Yük bildirimi: 6 m2 x 300 = 1800 kg + 150 kg x 1,5 motor (~225) + sac ağırlığı -> ~2100 kg
for k in ust_kusak:
    m.yuk(k, 1050, dagilim="yayili")
for a in ayaklar:
    m.dikme_yuku(a, 600)

with m.grup("Korkuluk"):
    for i, x in enumerate([-1480, -500, 500, 1480]):
        for j, y in enumerate([-980, 980]):
            m.ekle("KORK_DIKME_%d_%d" % (i, j), kutu_profil("40x40x2", 1100),
                   "Korkuluk dikmesi 40x40x2", tur="profil", yer=Pos(x, y, 2500))
    m.ekle("KORK_DIKME_ARKA", kutu_profil("40x40x2", 1100),
           "Korkuluk dikmesi 40x40x2", tur="profil", yer=Pos(-1480, 0, 2500))
    for k, z in enumerate([3580, 3050]):
        for j, y in enumerate([-1020, 1020]):
            m.ekle("KORK_TUTAMAK_%d_%d" % (k, j), kutu_profil("40x40x2", 2960, eksen="x"),
                   "Korkuluk küpeşte/ara kuşak 40x40x2", tur="profil", yer=Pos(0, y, z))
        m.ekle("KORK_TUTAMAK_ARKA_%d" % k, kutu_profil("40x40x2", 1960, eksen="y"),
               "Korkuluk küpeşte/ara kuşak 40x40x2", tur="profil", yer=Pos(-1520, 0, z))

with m.grup("Merdiven"):
    n = 14
    rise = 2500.0 / n
    run = 250.0
    ang = 35.54
    # yan kirişler: döşeme kuşağının dış yüzüne (y = ±1000) yaslanır, zemine iner
    for j, y in enumerate([-1004, 1004]):
        m.ekle("MERD_KIRIS_%d" % j, plaka(4021, 8, 200),
               "Merdiven yan kirişi sac 8x200", tur="sac",
               yer=Pos(3136, y, 1250) * Rot(0, ang, 0))
    for i in range(1, n):
        m.ekle("BASAMAK_%d" % i, plaka(run, 2000, 4),
               "Kaymaz desenli basamak sacı 2000x250x4", tur="sac",
               yer=Pos(1500 + (i - 0.5) * run, 0, 2500 - i * rise - 2))
