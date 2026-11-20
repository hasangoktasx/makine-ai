with m.grup("Şase"):
    ayaklar = m.kose_ayaklari("AYAK", "40x40x2", 1500, 500, 1800)
with m.grup("Raflar"):
    m.raf("RAF_ALT", 3, ayaklar, 400, kusak="40x40x2")
    m.raf("RAF_UST", 3, ayaklar, 1200, kusak="40x40x2")
