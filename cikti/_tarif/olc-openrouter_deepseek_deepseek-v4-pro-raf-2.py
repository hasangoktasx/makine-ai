L, W, H, t = 1500.0, 500.0, 1800.0, 3.0
a, et = profil_olculeri("40x40x2")
L_raf = L - 2 * a
W_raf = W - 2 * a
z_alt = 400.0
z_ust = 1200.0

with m.grup("Ayaklar"):
    i = 0
    for sx in (1, -1):
        for sy in (1, -1):
            i += 1
            m.ekle(f"AYAK_{i}", kutu_profil("40x40x2", H), "Kutu profil 40x40x2 ayak", tur="profil",
                   yer=Pos(sx * (L / 2 - a / 2), sy * (W / 2 - a / 2), 0), boy=H)

with m.grup("Traversler"):
    for sx in (1, -1):
        x_inner = sx * (L / 2 - a)
        x_center = x_inner - sx * (a / 2)
        m.ekle(f"ALT_TRAV_{'SAG' if sx>0 else 'SOL'}", kutu_profil("40x40x2", W_raf, eksen="y"),
               "Travers 40x40x2", tur="profil",
               yer=Pos(x_center, 0, z_alt - a / 2), boy=W_raf)
        m.ekle(f"UST_TRAV_{'SAG' if sx>0 else 'SOL'}", kutu_profil("40x40x2", W_raf, eksen="y"),
               "Travers 40x40x2", tur="profil",
               yer=Pos(x_center, 0, z_ust - a / 2), boy=W_raf)

with m.grup("Raflar"):
    m.ekle("ALT_RAF", plaka(L_raf, W_raf, t), f"Alt raf sacı {L_raf:g}x{W_raf:g}x{t:g}", tur="sac",
           yer=Pos(0, 0, z_alt + t / 2))
    m.ekle("UST_RAF", plaka(L_raf, W_raf, t), f"Üst raf sacı {L_raf:g}x{W_raf:g}x{t:g}", tur="sac",
           yer=Pos(0, 0, z_ust + t / 2))
