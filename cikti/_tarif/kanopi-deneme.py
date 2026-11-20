with m.grup("Ankraj Plakaları"):
    plaka_konum = [(3000, 2000), (13000, 2000), (13000, 8000), (3000, 8000)]
    for i, (x, y) in enumerate(plaka_konum, 1):
        m.ekle(f"AP_{i}", plaka(400, 400, 20), f"Ankraj plakası 400x400x20", tur="sac", yer=Pos(x, y, 10))

with m.grup("Kolonlar"):
    for i, (x, y) in enumerate(plaka_konum, 1):
        m.ekle(f"KOLON_{i}", kutu_profil("100x100x4", 5480, eksen="z"), f"Kolon 100x100x4 L=5480", tur="profil", yer=Pos(x, y, 20))

with m.grup("Ana Kirişler"):
    for i, y in enumerate([2000, 8000], 1):
        m.ekle(f"ANA_KIRIS_{i}", kutu_profil("100x100x4", 16000, eksen="x"), f"Ana kiriş 100x100x4 L=16000", tur="profil", yer=Pos(8000, y, 5550))

with m.grup("Aşıklar"):
    x_baslangic = [0]
    while x_baslangic[-1] + 1500 <= 16000:
        x_baslangic.append(x_baslangic[-1] + 1500)
    if 16000 not in x_baslangic:
        x_baslangic.append(16000)
    for i, x in enumerate(x_baslangic, 1):
        m.ekle(f"ASIK_{i}", kutu_profil("60x60x3", 10000, eksen="y"), f"Aşık 60x60x3 L=10000", tur="profil", yer=Pos(x, 5000, 5630))

with m.grup("Kaplama"):
    m.ekle("KAPLAMA", plaka(16000, 10000, 1), "Çatı kaplaması 1 mm", tur="sac", yer=Pos(8000, 5000, 5660.5))

with m.grup("Pompa Adaları"):
    ada_merkez = [(4000, 5000), (12000, 5000)]
    for i, (ix, iy) in enumerate(ada_merkez, 1):
        m.ekle(f"ADA_{i}", kutu(4000, 1200, 200), f"Beton pompa adası 4000x1200x200", tur="satinalma", yer=Pos(ix, iy, 100))
        for j, dx in enumerate([-750, 750], 1):
            m.ekle(f"POMPA_{i}_{j}", kutu(1000, 500, 1800), f"Pompa 1000x500x1800", tur="satinalma", yer=Pos(ix+dx, iy, 1100))
