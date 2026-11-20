with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("AYAK", "40x40x2", 800, 500, 450 - 5)
    m.cevre_kusagi("UST_KUSAK", "40x40x2", ayaklar, 450 - 5 - 40)
    m.cevre_kusagi("ALT_KUSAK", "40x40x2", ayaklar, 100)
with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(800, 500, 5), ayaklar, "Tabla sacı 800x500x5", tur="sac")
