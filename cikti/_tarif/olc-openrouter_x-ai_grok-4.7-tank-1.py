with m.grup("Ayaklar"):
    m.ekle("AYAK_1", kutu_profil("60x60x3", 300, eksen="z"), "Ayak 60x60x3 L=300", tur="profil", yer=Pos(200, 0, 0), boy=300)
    m.ekle("AYAK_2", kutu_profil("60x60x3", 300, eksen="z"), "Ayak 60x60x3 L=300", tur="profil", yer=Pos(-100, 100 * 3 ** 0.5, 0), boy=300)
    m.ekle("AYAK_3", kutu_profil("60x60x3", 300, eksen="z"), "Ayak 60x60x3 L=300", tur="profil", yer=Pos(-100, -100 * 3 ** 0.5, 0), boy=300)
with m.grup("Tank"):
    m.ekle("TABAN", disk(600, 5), "Tank taban sacı Ø600x5 paslanmaz", tur="sac", yer=Pos(0, 0, 302.5), yuzey="paslanmaz")
    m.ekle("GOVDE", boru(600, 3, 800, eksen="z"), "Tank gövde sacı Ø600x3 L=800 paslanmaz", tur="sac", yer=Pos(0, 0, 705), yuzey="paslanmaz", boy=800)
    m.ekle("KAPAK", disk(600, 5), "Tank üst kapak sacı Ø600x5 paslanmaz", tur="sac", yer=Pos(0, 0, 1107.5), yuzey="paslanmaz")
