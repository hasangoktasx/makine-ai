L, D, t_govde, t_taban, t_kapak, h_ayak = 800.0, 600.0, 3.0, 5.0, 5.0, 300.0
a, et = profil_olculeri("60x60x3")
with m.grup("Tank"):
    m.ekle("GÖVDE", silindir(D, L, eksen="z"), "Paslanmaz silindirik gövde", tur="sac", yer=Pos(0, 0, h_ayak + t_taban / 2))
    m.ekle("TABAN", plaka(D, D, t_taban), "Düz paslanmaz taban", tur="sac", yer=Pos(0, 0, h_ayak + t_taban / 2))
    m.ekle("KAPAK", plaka(D, D, t_kapak), "Paslanmaz üst kapak", tur="sac", yer=Pos(0, 0, h_ayak + L + t_kapak / 2))
with m.grup("Ayaklar"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(f"AYAK_{i}", kutu_profil("60x60x3", h_ayak), "Kutu profil ayak", tur="profil",
                   yer=Pos(sx * (D / 2 - a / 2), sy * (D / 2 - a / 2), 0), boy=h_ayak)
