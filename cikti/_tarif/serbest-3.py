L, D, H, t = 1500.0, 600.0, 900.0, 3.0
a, et = profil_olculeri("40x40x2")
dikme_boy = H
with m.grup("Dikmeler"):
    for sx in (1, -1):
        for sy in (1, -1):
            m.ekle(f"DIKME_{sx}_{sy}", kutu_profil("40x40x2", dikme_boy), "Kutu profil 40x40x2 dikme", tur="profil",
                   yer=Pos(sx * (L / 2 - a / 2), sy * (D / 2 - a / 2), 0), boy=dikme_boy)
with m.grup("Alt Raf"):
    m.ekle("RAF_ALT", plaka(L - 2 * a, D - 2 * a, t), f"Alt raf sacı {L:g}x{D:g}x{t:g}", tur="sac",
           yer=Pos(0, 0, 300 + t / 2))
with m.grup("Üst Raf"):
    m.ekle("RAF_UST", plaka(L - 2 * a, D - 2 * a, t), f"Üst raf sacı {L:g}x{D:g}x{t:g}", tur="sac",
           yer=Pos(0, 0, H - t / 2))
