boy = 2000
en = 600
yukseklik = 700
sac_kal = 4
taban_kal = 10
profil = 60
ayak_boy = yukseklik - taban_kal - sac_kal
cerceve_kot = taban_kal + ayak_boy - profil
cx = (boy - profil) // 2
cy = (en - profil) // 2
with m.grup("Taban"):
    t_sol_on = m.ekle("TABAN_SOL_ON", plaka(150, 150, taban_kal), "Taban plakası 150x150x10", tur="sac", yer=Pos(-cx, -cy, taban_kal / 2))
    t_sag_on = m.ekle("TABAN_SAG_ON", plaka(150, 150, taban_kal), "Taban plakası 150x150x10", tur="sac", yer=Pos(cx, -cy, taban_kal / 2))
    t_sag_arka = m.ekle("TABAN_SAG_ARKA", plaka(150, 150, taban_kal), "Taban plakası 150x150x10", tur="sac", yer=Pos(cx, cy, taban_kal / 2))
    t_sol_arka = m.ekle("TABAN_SOL_ARKA", plaka(150, 150, taban_kal), "Taban plakası 150x150x10", tur="sac", yer=Pos(-cx, cy, taban_kal / 2))
with m.grup("Şase"):
    a_sol_on = m.ustune_koy("AYAK_SOL_ON", kutu_profil("60x60x3", ayak_boy, eksen="z"), t_sol_on, "Dik ayak 60x60x3", tur="profil")
    a_sag_on = m.ustune_koy("AYAK_SAG_ON", kutu_profil("60x60x3", ayak_boy, eksen="z"), t_sag_on, "Dik ayak 60x60x3", tur="profil")
    a_sag_arka = m.ustune_koy("AYAK_SAG_ARKA", kutu_profil("60x60x3", ayak_boy, eksen="z"), t_sag_arka, "Dik ayak 60x60x3", tur="profil")
    a_sol_arka = m.ustune_koy("AYAK_SOL_ARKA", kutu_profil("60x60x3", ayak_boy, eksen="z"), t_sol_arka, "Dik ayak 60x60x3", tur="profil")
    ayaklar = [a_sol_on, a_sag_on, a_sag_arka, a_sol_arka]
    m.cevre_kusagi("CERCEVE", "60x60x3", ayaklar, cerceve_kot)
with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(boy, en, sac_kal), ayaklar, "Tabla sacı 2000x600x4", tur="sac")
