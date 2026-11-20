L, W, H, t = 1500.0, 500.0, 1800.0, 3.0
a, et = profil_olculeri("40x40x2")
ayak_boy = H - t
raf1_z = 400.0
raf2_z = 1200.0
with m.grup("Ayaklar"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(f"AYAK_{i}", kutu_profil("40x40x2", ayak_boy), "Kutu profil 40x40x2 ayak", tur="profil",
                   yer=Pos(sx * (L / 2 - a / 2), sy * (W / 2 - a / 2), 0), boy=ayak_boy)
with m.grup("Raf1"):
    m.ekle("RAF1", plaka(L, W, t), f"Raf sacı {L:g}x{W:g}x{t:g}", tur="sac", yer=Pos(0, 0, raf1_z + t / 2))
with m.grup("Raf2"):
    m.ekle("RAF2", plaka(L, W, t), f"Raf sacı {L:g}x{W:g}x{t:g}", tur="sac", yer=Pos(0, 0, raf2_z + t / 2))
