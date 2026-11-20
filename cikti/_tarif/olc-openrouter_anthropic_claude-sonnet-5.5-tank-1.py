with m.grup("Ayaklar"):
    ayak_listesi = []
    for i, (x, y) in enumerate([(220, 0), (-110, 190.53), (-110, -190.53)], start=1):
        a = m.ekle("AYAK_" + str(i), kutu_profil("60x60x3", 300), "Ayak 60x60x3 kutu profil, boy 300",
                   tur="profil", boy=300, yer=Pos(x, y, 0))
        ayak_listesi.append(a)

with m.grup("Tank"):
    m.ekle("TABAN", disk(600, 5), "Tank taban sacı Ø600x5, paslanmaz",
           tur="sac", yuzey="paslanmaz", yer=Pos(0, 0, 302.5))
    m.ekle("GOVDE", halka(300, 297, 305, 1095), "Tank gövdesi Ø600, 3 mm sac, boy 790",
           tur="sac", yuzey="paslanmaz")
    m.ekle("KAPAK", disk(600, 5), "Tank üst kapak sacı Ø600x5, paslanmaz",
           tur="sac", yuzey="paslanmaz", yer=Pos(0, 0, 1097.5))
