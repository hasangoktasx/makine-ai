with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("AYAK", "60x60x3", 1200, 800, 900 - 5)
    m.cevre_kusagi("UST_KUSAK", "40x40x2", ayaklar, 900 - 5 - 40)
    m.cevre_kusagi("ALT_KUSAK", "40x40x2", ayaklar, 150)
with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(1200, 800, 5), ayaklar, "Tabla sacı 1200x800x5", tur="sac")
