r = pnomatik_sec(2500)
kati, o = pnomatik_silindir(r["cap"], 200, acik=0.5)
m.ekle("TABAN", plaka(300, 200, 10), "Taban sacı", yer=Pos(0, 0, 5))
m.ekle("SILINDIR", kati, "Pnömatik silindir ISO 15552 Ø%d x 200" % r["cap"], tur="satinalma", yer=Pos(0, 0, 10))
