with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("AYAK", "40x40x2", 1500, 500, 1800)
    m.cevre_kusagi("UST_KUSAK", "40x40x2", ayaklar, 1800 - 40)
with m.grup("Raflar"):
    m.raf("RAF_1", 3, ayaklar, 400, kusak="40x40x2")
    m.raf("RAF_2", 3, ayaklar, 1200, kusak="40x40x2")
