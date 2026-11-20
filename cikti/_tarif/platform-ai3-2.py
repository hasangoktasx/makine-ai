with m.grup("Platform"):
    ayaklar = m.kose_ayaklari("AYAK", "100x100x4", 3000, 2000, 2500)
    d = m.doseme("DOSEME", ayaklar, 2500, alan_yuku=300)
    m.kolonlar_taban = None
    for i, a in enumerate(ayaklar):
        pass
with m.grup("Merdiven"):
    kisa_kenar = d["kusaklar"][1]
    m.merdiven("MERDIVEN", kisa_kenar, 2500, genislik=800, yon="+x")
with m.grup("Korkuluk"):
    m.korkuluk("KORKULUK", d["sac"], kenarlar=("+x", "-x", "+y", "-y"), acikliklar=[("+x", 0, 900)])
