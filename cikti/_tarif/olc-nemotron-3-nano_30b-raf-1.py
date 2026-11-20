L, W, H, t = 1500.0, 500.0, 1800.0, 3.0
a, et = profil_olculeri("40x40x2")
with m.grup("Ayaklar"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(f"AYAK_{i}", kutu_profil("40x40x2", H), f"Kutu profil 40x40x2 ayak {i}", tur="profil",
                   yer=Pos(sx * (L/2 - a/2), sy * (W/2 - a/2), 0))
with m.grup("Raf"):
    m.ekle("RAF_1", plaka(L, W, t), "Raf 1 3mm sac", tur="sac", yer=Pos(0,0,400))
    m.ekle("RAF_2", plaka(L, W, t), "Raf 2 3mm sac", tur="sac", yer=Pos(0,0,1200))
