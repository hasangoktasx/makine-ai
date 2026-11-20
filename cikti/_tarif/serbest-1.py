with m.grup("Gövde"):
    taban = m.ekle("TABAN", plaka(280, 100, 10), "Taban sacı 280x100x10", tur="sac",
                   yer=Pos(30, 0, 5))
    duvar_1 = m.ekle("YAN_DUVAR_1", Rot(90, 0, 0) * plaka(280, 230, 10),
                     "Yan duvar sacı 280x230x10", tur="sac",
                     yer=Pos(30, -45, 125))
    duvar_2 = m.ekle("YAN_DUVAR_2", Rot(90, 0, 0) * plaka(280, 230, 10),
                     "Yan duvar sacı 280x230x10", tur="sac",
                     yer=Pos(30, 45, 125))
    m.ekle("UC_DUVAR_1", Rot(0, 90, 0) * plaka(240, 80, 10),
           "Uç duvar sacı 240x80x10", tur="sac",
           yer=Pos(-105, 0, 130))
    m.ekle("UC_DUVAR_2", Rot(0, 90, 0) * plaka(240, 80, 10),
           "Uç duvar sacı 240x80x10", tur="sac",
           yer=Pos(165, 0, 130))
    flans_1 = m.ekle("FLANS_1", plaka(280, 30, 10), "Kapak flanşı 280x30x10", tur="sac",
                     yer=Pos(30, -55, 245))
    flans_2 = m.ekle("FLANS_2", plaka(280, 30, 10), "Kapak flanşı 280x30x10", tur="sac",
                     yer=Pos(30, 55, 245))

with m.grup("Kapak"):
    kapak = m.ekle("KAPAK", plaka(280, 140, 6), "Kapak sacı 280x140x6", tur="sac",
                   yer=Pos(30, 0, 253))
    m.civatali_baglanti("CIV_1", kapak, flans_1, "M8",
                        [(-90, -60), (-30, -60), (30, -60), (90, -60), (150, -60)])
    m.civatali_baglanti("CIV_2", kapak, flans_2, "M8",
                        [(-90, 60), (-30, 60), (30, 60), (90, 60), (150, 60)])

with m.grup("Giriş mili"):
    mil_1 = m.ekle("MIL_GIRIS", silindir(25, 160, eksen="y"), "Giriş mili Ø25x160",
                   tur="profil", boy=160, yer=Pos(-60, 0, 125))
    pinyon = m.ekle("PINYON",
                    Rot(-90, 0, 0) * duz_disli(3, 20, 30, 25),
                    "Düz dişli m3 z20 b30 Ø25 delik",
                    yer=Pos(-60, -15, 125))
    m.kamali_gecme("KAMA_1", mil_1, pinyon)
    m.rulman_yatakla("RULMAN_1", mil_1, duvar_1)
    m.rulman_yatakla("RULMAN_2", mil_1, duvar_2)

with m.grup("Çıkış mili"):
    mil_2 = m.ekle("MIL_CIKIS", silindir(40, 160, eksen="y"), "Çıkış mili Ø40x160",
                   tur="profil", boy=160, yer=Pos(60, 0, 125))
    cark = m.ekle("CARK",
                  Rot(-90, 0, 0) * Rot(0, 0, 3) * duz_disli(3, 60, 30, 40),
                  "Düz dişli m3 z60 b30 Ø40 delik",
                  yer=Pos(60, -15, 125))
    m.kamali_gecme("KAMA_2", mil_2, cark)
    m.rulman_yatakla("RULMAN_3", mil_2, duvar_1)
    m.rulman_yatakla("RULMAN_4", mil_2, duvar_2)
