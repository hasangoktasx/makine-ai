with m.grup("Platform"):
    noktalar = m.aks([0, 3000], [0, 2000])
    kolonlar = m.kolonlar("KOLON", noktalar, 2500 - 100 - 5, cati=(3000, 2000))
    ayaklar = m.kose_ayaklari("AYAK", "100x100x4", 3000, 2000, 2500)
    d = m.doseme("DOSEME", ayaklar, 2500, alan_yuku=500)
    for k in d["kusaklar"]:
        m.yuk(k, 1500, dagilim="yayili")
    for t in d["talilar"]:
        m.yuk(t, 600, dagilim="yayili")
    for a in ayaklar:
        m.dikme_yuku(a, 700)
with m.grup("Merdiven"):
    kisa_kenar = d["kusaklar"][1]
    mer = m.merdiven("MERDIVEN", kisa_kenar, 2500, genislik=800, yon="+x")
with m.grup("Korkuluk"):
    m.korkuluk("KORKULUK", d["sac"], kenarlar=("+x", "-x", "+y", "-y"), acikliklar=[("+x", 550, 1450)])
