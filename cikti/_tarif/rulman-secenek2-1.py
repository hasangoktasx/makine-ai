with m.grup("Taban"):
    taban = m.ekle("TABAN", plaka(120, 220, 10), "Taban plakası 120x220x10", tur="sac", yer=Pos(0, 0, 5))
with m.grup("Yatak duvarları"):
    duvar_1 = m.ekle("DUVAR_1", Rot(90, 0, 0) * plaka(120, 200, 10), "Yan duvar sacı 120x200x10", tur="sac", yer=Pos(0, -105, 110))
    duvar_2 = m.ekle("DUVAR_2", Rot(90, 0, 0) * plaka(120, 200, 10), "Yan duvar sacı 120x200x10", tur="sac", yer=Pos(0, 105, 110))
with m.grup("Mil"):
    mil = m.ekle("MIL", silindir(25, 300, eksen="y"), "Mil Ø25x300", tur="profil", yer=Pos(0, 0, 110))
with m.grup("Rulmanlar"):
    m.rulman_yatakla("RULMAN_1", mil, duvar_1, yuk=2500, devir=1450, tur="konik")
    m.rulman_yatakla("RULMAN_2", mil, duvar_2, yuk=2500, devir=1450, tur="konik")
