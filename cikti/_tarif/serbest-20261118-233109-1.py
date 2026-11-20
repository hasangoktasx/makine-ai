with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("AYAK", "60x60x3", 1000, 600, 800 - 5)
    m.cevre_kusagi("UST_KUSAK", "40x40x2", ayaklar, 800 - 5 - 40)
    m.raf("ALT_RAF", 3, ayaklar, 300, kusak="40x40x2")
with m.grup("Tabla"):
    m.ustune_koy("TABLA", plaka(1000, 600, 5), ayaklar, "Tabla sacı 1000x600x5", tur="sac")
