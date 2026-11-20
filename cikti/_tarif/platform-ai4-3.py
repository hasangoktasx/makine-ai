with m.grup("Platform"):
    ayaklar = m.kose_ayaklari("AYAK", "100x100x4", 3000, 2000, 1000, taban_plakasi=True)
    d = m.doseme("DOSEME", ayaklar, 2500, alan_yuku=300)

with m.grup("Merdiven"):
    m.merdiven("MERDIVEN", d["kusaklar"][1], 2500, genislik=800, yon="+x")

with m.grup("Korkuluk"):
    m.korkuluk("KORKULUK", d["sac"], kenarlar=("+x", "-x", "+y", "-y"), acikliklar=[("+x", 600, 1400)])
