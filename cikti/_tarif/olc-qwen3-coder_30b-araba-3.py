L, W, H, t = 2000.0, 600.0, 700.0, 4.0
a, et = profil_olculeri("60x60x3")
b = 150.0
t_plaka = 10.0

with m.grup("Iskelet"):
    # Çevre çerçeve
    # Ön ve arka kenarlar
    m.ekle("ON_KENAR", kutu_profil("60x60x3", L), "Ön kenar", tur="profil",
           yer=Pos(0, -W/2 + a/2, H/2))
    m.ekle("ARKA_KENAR", kutu_profil("60x60x3", L), "Arka kenar", tur="profil",
           yer=Pos(0, W/2 - a/2, H/2))

    # Sol ve sağ kenarlar
    m.ekle("SOL_KENAR", kutu_profil("60x60x3", W - a), "Sol kenar", tur="profil",
           yer=Pos(-L/2 + a/2, 0, H/2))
    m.ekle("SAG_KENAR", kutu_profil("60x60x3", W - a), "Sağ kenar", tur="profil",
           yer=Pos(L/2 - a/2, 0, H/2))

    # Dört köşe ayakları
    ayak_sayac = 0
    for sx in (1, -1):
        for sy in (1, -1):
            ayak_boy = H - t_plaka
            ayak_sayac += 1
            m.ekle(f"AYAK_{ayak_sayac}", kutu_profil("60x60x3", ayak_boy), "Ayak", tur="profil",
                   yer=Pos(sx * (L/2 - a/2), sy * (W/2 - a/2), t_plaka/2))

with m.grup("Taban"):
    # Taban plakalar
    taban_sayac = 0
    for sx in (1, -1):
        for sy in (1, -1):
            taban_sayac += 1
            m.ekle(f"TABAN_{taban_sayac}", plaka(b, b, t_plaka), "Taban plakası", tur="sac",
                   yer=Pos(sx * (L/2 - b/2), sy * (W/2 - b/2), 0))

with m.grup("Tabla"):
    # Üst tabla
    m.ekle("TABLA", plaka(L, W, t), "Tabla sacı", tur="sac", yer=Pos(0, 0, H + t/2))
