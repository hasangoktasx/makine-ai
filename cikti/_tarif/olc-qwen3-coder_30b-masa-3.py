L, W, H, t = 1200.0, 800.0, 900.0, 5.0
a, et = profil_olculeri("60x60x3")
b, et2 = profil_olculeri("40x40x2")
ayak_boy = H - t
with m.grup("Ayaklar"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(f"AYAK_{i}", kutu_profil("60x60x3", ayak_boy), "Kutu profil 60x60x3 ayak", tur="profil",
                   yer=Pos(sx * (L / 2 - a / 2), sy * (W / 2 - a / 2), 0), boy=ayak_boy)
with m.grup("Tabla"):
    m.ekle("TABLA", plaka(L, W, t), f"Tabla sacı {L:g}x{W:g}x{t:g}", tur="sac", yer=Pos(0, 0, ayak_boy + t / 2))
with m.grup("Bağlantılar"):
    m.ekle("ALT_ENINE_BAGLANTI", kutu_profil("40x40x2", L), "Alt enine bağlantı 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150 - 150), boy=L)
    m.ekle("ALT_BOYUNA_BAGLANTI", kutu_profil("40x40x2", W), "Alt boyuna bağlantı 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150 - 150), boy=W)
    m.ekle("ENINE_BAGLANTI", kutu_profil("40x40x2", L), "Enine bağlantı 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150), boy=L)
    m.ekle("BOYUNA_BAGLANTI", kutu_profil("40x40x2", W), "Boyuna bağlantı 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150), boy=W)
    m.ekle("ALT_ENINE_BAGLANTI_2", kutu_profil("40x40x2", L), "Alt enine bağlantı 2 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150 - 300), boy=L)
    m.ekle("ALT_BOYUNA_BAGLANTI_2", kutu_profil("40x40x2", W), "Alt boyuna bağlantı 2 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150 - 300), boy=W)
    m.ekle("ENINE_BAGLANTI_2", kutu_profil("40x40x2", L), "Enine bağlantı 2 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150 + 300), boy=L)
    m.ekle("BOYUNA_BAGLANTI_2", kutu_profil("40x40x2", W), "Boyuna bağlantı 2 40x40x2", tur="profil",
           yer=Pos(0, 0, ayak_boy + t / 2 + 150 + 300), boy=W)
