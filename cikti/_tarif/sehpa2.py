L, W, H, t = 800.0, 500.0, 450.0, 5.0
a, et = profil_olculeri("40x40x2")
ayak_boy = H - t                       # tabla ayakların üstüne oturur
with m.grup("Şase"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(f"AYAK_{i}", kutu_profil("40x40x2", ayak_boy), "Kutu profil 40x40x2 ayak", tur="profil",
                   yer=Pos(sx * (L / 2 - a / 2), sy * (W / 2 - a / 2), 0), boy=ayak_boy)
with m.grup("Tabla"):
    m.ekle("TABLA", plaka(L, W, t), f"Tabla sacı {L:g}x{W:g}x{t:g}", tur="sac", yer=Pos(0, 0, ayak_boy + t / 2))

m.ekle("RAF", plaka(L, W, 3.0), "Raf", yer=Pos(0, 0, 200))
m.ekle("HAVADA", kutu(50, 50, 50), "Kutu", yer=Pos(0, 0, 900))
