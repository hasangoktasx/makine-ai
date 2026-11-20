with m.grup("Taban"):
    taban = m.ekle("TABAN_PLAKA", plaka(260, 160, 10), "Taban sacı 260x160x10", tur="sac", yer=Pos(0, 0, 5))

with m.grup("Duvarlar"):
    duvar_1 = m.ekle("DUVAR_1", kutu(10, 120, 200), "Yan duvar sacı 120x200x10", tur="sac", yer=Pos(-105, 0, 110))
    duvar_2 = m.ekle("DUVAR_2", kutu(10, 120, 200), "Yan duvar sacı 120x200x10", tur="sac", yer=Pos(105, 0, 110))

with m.grup("Mil ve rulmanlar"):
    mil = m.ekle("MIL", silindir(25, 300, eksen="x"), "Mil Ø25x300", tur="profil", yer=Pos(0, 0, 130))
    m.rulman_yatakla("RULMAN_1", mil, duvar_1, yuk=2500, devir=1450, tur="sabit_bilyali")
    m.rulman_yatakla("RULMAN_2", mil, duvar_2, yuk=2500, devir=1450, tur="sabit_bilyali")
