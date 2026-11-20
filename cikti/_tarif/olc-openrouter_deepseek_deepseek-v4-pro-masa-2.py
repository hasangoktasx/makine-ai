L, W, H, t = 1200.0, 800.0, 900.0, 5.0
a1, _ = profil_olculeri("60x60x3")
a2, _ = profil_olculeri("40x40x2")
ayak_boy = H - t

with m.grup("Ayaklar"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(
                f"AYAK_{i}",
                kutu_profil("60x60x3", ayak_boy),
                "60x60x3 ayak profili",
                tur="profil",
                yer=Pos(sx * (L / 2 - a1 / 2), sy * (W / 2 - a1 / 2), 0),
                boy=ayak_boy,
            )

with m.grup("Alt_Baglantilar"):
    # enine bağlantılar (Y yönünde) – tam boy, boyuna bağlantıların dayanağı olacak
    m.ekle(
        "ENINE_BAGLANTI_1",
        kutu_profil("40x40x2", W - 2 * a1, eksen="y"),
        "Enine bağlantı 40x40x2",
        tur="profil",
        yer=Pos(L / 2 - a1 - a2 / 2, 0, 150),
        boy=W - 2 * a1,
    )
    m.ekle(
        "ENINE_BAGLANTI_2",
        kutu_profil("40x40x2", W - 2 * a1, eksen="y"),
        "Enine bağlantı 40x40x2",
        tur="profil",
        yer=Pos(-L / 2 + a1 + a2 / 2, 0, 150),
        boy=W - 2 * a1,
    )
    # boyuna bağlantılar (X yönünde) – enine profillerin içinde kalacak boyda
    boy_boyuna = L - 2 * a1 - 2 * a2
    m.ekle(
        "BOYUNA_BAGLANTI_1",
        kutu_profil("40x40x2", boy_boyuna, eksen="x"),
        "Boyuna bağlantı 40x40x2",
        tur="profil",
        yer=Pos(0, W / 2 - a1 - a2 / 2, 150),
        boy=boy_boyuna,
    )
    m.ekle(
        "BOYUNA_BAGLANTI_2",
        kutu_profil("40x40x2", boy_boyuna, eksen="x"),
        "Boyuna bağlantı 40x40x2",
        tur="profil",
        yer=Pos(0, -W / 2 + a1 + a2 / 2, 150),
        boy=boy_boyuna,
    )

with m.grup("Tabla"):
    m.ekle(
        "TABLA",
        plaka(L, W, t),
        f"Tabla sacı {L:g}x{W:g}x{t:g}",
        tur="sac",
        yer=Pos(0, 0, ayak_boy + t / 2),
    )
