with m.grup("Gövde"):
    m.ekle("TABAN", plaka(290, 120, 10), "Gövde taban sacı 290x120x10", tur="sac", yer=Pos(90, 0, 5))
    for ad, y in (("YAN_DUVAR_ON", -55), ("YAN_DUVAR_ARKA", 55)):
        duvar = plaka(290, 10, 210)
        duvar = duvar - (Pos(-90, 0, -5) * silindir(25, 20, eksen="y"))
        duvar = duvar - (Pos(30, 0, -5) * silindir(40, 20, eksen="y"))
        m.ekle(ad, Pos(90, y, 115) * duvar, "Yan duvar sacı 290x210x10 (mil delikli)", tur="sac")
    m.ekle("UC_DUVAR_SOL", plaka(10, 100, 210), "Uç duvar sacı 100x210x10", tur="sac", yer=Pos(-50, 0, 115))
    m.ekle("UC_DUVAR_SAG", plaka(10, 100, 210), "Uç duvar sacı 100x210x10", tur="sac", yer=Pos(230, 0, 115))

with m.grup("Giriş mili"):
    m.ekle("GIRIS_MILI", silindir(25, 200, eksen="y"), "Giriş mili Ø25x200", tur="profil", yer=Pos(0, 0, 110))
    pinyon = duz_disli(3, 20, 30, 25)
    pinyon = pinyon - (Pos(0, -20, 15) * kutu(12, 40, 30))
    m.ekle("PINYON", pinyon, "Düz pinyon m3 z20 b30 Ø25 (kama kanallı)", yer=Pos(0, -15, 110) * Rot(-90, 0, 0))
    m.ekle("KAMA_GIRIS", kama(25, 25), "Paralel kama Ø25 mil", tur="satinalma", yer=Pos(0, 0, 122.5) * Rot(0, 0, 90))

with m.grup("Çıkış mili"):
    m.ekle("CIKIS_MILI", silindir(40, 200, eksen="y"), "Çıkış mili Ø40x200", tur="profil", yer=Pos(120, 0, 110))
    cark = Rot(0, 0, 3) * duz_disli(3, 60, 30, 40)
    cark = cark - (Pos(0, -25, 15) * kutu(16, 50, 30))
    m.ekle("CARK", cark, "Düz çark m3 z60 b30 Ø40 (kama kanallı)", yer=Pos(120, -15, 110) * Rot(-90, 0, 0))
    m.ekle("KAMA_CIKIS", kama(40, 25), "Paralel kama Ø40 mil", tur="satinalma", yer=Pos(120, 0, 130) * Rot(0, 0, 90))
