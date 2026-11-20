with m.grup("Taşıyıcı çerçeve"):
    ayaklar = m.kose_ayaklari("AYAK", "100x100x4", 3000, 2000, 2500 - 80 - 4)
    m.cevre_kusagi("ALT_KUSAK", "80x80x4", ayaklar, 300)
    m.cevre_kusagi("ORTA_KUSAK", "80x80x4", ayaklar, 1200)

with m.grup("Döşeme"):
    raf = m.raf("DOSEME", 4, ayaklar, 2500, kusak="80x80x4")

# Yük bildirimi: 6 m2 x 300 kg/m2 = 1800 kg + 150 kg x 1,5 motor + sac ağırlığı
m.yuk(raf, 2100, dagilim="yayili")
for a in ayaklar:
    m.dikme_yuku(a, 600)

with m.grup("Korkuluk"):
    for i, x in enumerate([-1480, -500, 500, 1480]):
        for j, y in enumerate([-980, 980]):
            m.ekle("KORK_DIKME_%d_%d" % (i, j), kutu_profil("40x40x2", 1100),
                   "Korkuluk dikmesi 40x40x2", tur="profil", yer=Pos(x, y, 2500))
    m.ekle("KORK_DIKME_ARKA", kutu_profil("40x40x2", 1100),
           "Korkuluk dikmesi 40x40x2", tur="profil", yer=Pos(-1480, 0, 2500))
    for j, y in enumerate([-400, 400]):
        m.ekle("KORK_DIKME_GIRIS_%d" % j, kutu_profil("40x40x2", 1100),
               "Korkuluk dikmesi 40x40x2", tur="profil", yer=Pos(1480, y, 2500))
    for k, z in enumerate([2500 + 1080, 2500 + 550]):
        for j, y in enumerate([-1020, 1020]):
            m.ekle("KORK_TUTAMAK_%d_%d" % (k, j), kutu_profil("40x40x2", 2960, eksen="x"),
                   "Korkuluk küpeşte/ara kuşak 40x40x2", tur="profil", yer=Pos(0, y, z))
        m.ekle("KORK_TUTAMAK_ARKA_%d" % k, kutu_profil("40x40x2", 1960, eksen="y"),
               "Korkuluk küpeşte/ara kuşak 40x40x2", tur="profil", yer=Pos(-1520, 0, z))
        for j, y in enumerate([-700, 700]):
            m.ekle("KORK_TUTAMAK_GIRIS_%d_%d" % (k, j), kutu_profil("40x40x2", 600, eksen="y"),
                   "Korkuluk küpeşte/ara kuşak 40x40x2", tur="profil", yer=Pos(1520, y, z))

with m.grup("Merdiven"):
    import_yok = None
    n = 14
    rise = 2500.0 / n
    run = 200.0
    L = ((rise * n) ** 2 + (run * n) ** 2) ** 0.5
    ang = 41.8
    for j, y in enumerate([-404, 404]):
        m.ekle("MERD_KIRIS_%d" % j, plaka(L, 8, 200),
               "Merdiven yan kirişi sac 8x200", tur="sac",
               yer=Pos(1500 + run * n / 2, y, 1250) * Rot(0, ang, 0))
    for i in range(1, n):
        m.ekle("BASAMAK_%d" % i, plaka(run, 800, 4),
               "Kaymaz desenli basamak sacı 800x200x4", tur="sac",
               yer=Pos(1500 + (i - 0.5) * run, 0, 2500 - i * rise - 2))
