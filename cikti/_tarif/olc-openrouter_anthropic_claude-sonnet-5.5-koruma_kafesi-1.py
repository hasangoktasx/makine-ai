with m.grup("Taban plakaları"):
    ayak_yerleri = [(-980, -730), (980, -730), (980, 730), (-980, 730)]
    for i, (x, y) in enumerate(ayak_yerleri, start=1):
        m.ekle("TABAN_PLAKA_%d" % i, plaka(150, 150, 8), "Taban plakası 150x150x8", tur="sac", yer=Pos(x, y, 4))

with m.grup("Çerçeve"):
    for i, (x, y) in enumerate(ayak_yerleri, start=1):
        m.ekle("AYAK_%d" % i, kutu_profil("40x40x2", 1792), "Kutu profil 40x40x2 köşe ayağı", tur="profil", yer=Pos(x, y, 8))
    # kapı pervazı dikmeleri (açıklık 900 mm)
    m.ekle("KAPI_DIKME_1", kutu_profil("40x40x2", 1760), "Kutu profil 40x40x2 kapı dikmesi", tur="profil", yer=Pos(-470, -730, 0))
    m.ekle("KAPI_DIKME_2", kutu_profil("40x40x2", 1760), "Kutu profil 40x40x2 kapı dikmesi", tur="profil", yer=Pos(470, -730, 0))
    # üst kuşaklar
    m.ekle("UST_KUSAK_ON", kutu_profil("40x40x2", 1920, eksen="x"), "Kutu profil 40x40x2 üst kuşak ön", tur="profil", yer=Pos(0, -730, 1780))
    m.ekle("UST_KUSAK_ARKA", kutu_profil("40x40x2", 1920, eksen="x"), "Kutu profil 40x40x2 üst kuşak arka", tur="profil", yer=Pos(0, 730, 1780))
    m.ekle("UST_KUSAK_SOL", kutu_profil("40x40x2", 1420, eksen="y"), "Kutu profil 40x40x2 üst kuşak sol", tur="profil", yer=Pos(-980, 0, 1780))
    m.ekle("UST_KUSAK_SAG", kutu_profil("40x40x2", 1420, eksen="y"), "Kutu profil 40x40x2 üst kuşak sağ", tur="profil", yer=Pos(980, 0, 1780))
    # alt kuşaklar (kapı açıklığında yok)
    m.ekle("ALT_KUSAK_ON_1", kutu_profil("40x40x2", 470, eksen="x"), "Kutu profil 40x40x2 alt kuşak ön sol", tur="profil", yer=Pos(-725, -730, 120))
    m.ekle("ALT_KUSAK_ON_2", kutu_profil("40x40x2", 470, eksen="x"), "Kutu profil 40x40x2 alt kuşak ön sağ", tur="profil", yer=Pos(725, -730, 120))
    m.ekle("ALT_KUSAK_ARKA", kutu_profil("40x40x2", 1920, eksen="x"), "Kutu profil 40x40x2 alt kuşak arka", tur="profil", yer=Pos(0, 730, 120))
    m.ekle("ALT_KUSAK_SOL", kutu_profil("40x40x2", 1420, eksen="y"), "Kutu profil 40x40x2 alt kuşak sol", tur="profil", yer=Pos(-980, 0, 120))
    m.ekle("ALT_KUSAK_SAG", kutu_profil("40x40x2", 1420, eksen="y"), "Kutu profil 40x40x2 alt kuşak sağ", tur="profil", yer=Pos(980, 0, 120))

with m.grup("Paneller"):
    m.ekle("PANEL_ARKA", kutu(1920, 2, 1660), "Delikli sac panel 1920x1660x2 arka", tur="sac", yer=Pos(0, 751, 930))
    m.ekle("PANEL_SOL", kutu(2, 1500, 1660), "Delikli sac panel 1500x1660x2 sol", tur="sac", yer=Pos(-1001, 0, 930))
    m.ekle("PANEL_SAG", kutu(2, 1500, 1660), "Delikli sac panel 1500x1660x2 sağ", tur="sac", yer=Pos(1001, 0, 930))
    m.ekle("PANEL_ON_SOL", kutu(490, 2, 1660), "Delikli sac panel 490x1660x2 ön sol", tur="sac", yer=Pos(-715, -751, 930))
    m.ekle("PANEL_ON_SAG", kutu(490, 2, 1660), "Delikli sac panel 490x1660x2 ön sağ", tur="sac", yer=Pos(715, -751, 930))

with m.grup("Kapı"):
    m.ekle("KAPI", kutu(940, 2, 1660), "Delikli sac kapı kanadı 940x1660x2 (900 mm açıklık)", tur="sac", yer=Pos(0, -751, 930))
    m.ekle("MENTESE_1", kutu(20, 10, 80), "Kapı menteşesi", tur="satinalma", kutle=0.2, yer=Pos(-440, -757, 400))
    m.ekle("MENTESE_2", kutu(20, 10, 80), "Kapı menteşesi", tur="satinalma", kutle=0.2, yer=Pos(-440, -757, 1400))
    m.ekle("KAPI_TUTAMAK", kutu(20, 20, 150), "Kapı tutamağı", tur="satinalma", kutle=0.3, yer=Pos(400, -762, 900))
